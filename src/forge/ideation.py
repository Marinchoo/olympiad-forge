"""Ideation sessions: generate many sketches, keep few.

The first live runs asked the setter for one problem per session and then spent about $2 checking
it; what came back was mostly known or dull. Human setters and the research systems both do the
opposite (write far more than they use, select hard), so a session now runs:

  plan       the setter plans exploratory experiments          (one strong-model call)
  explore    the experiments run in the sandbox                (free)
  sketch     the setter proposes 10-20 rough sketches          (one strong-model call, maybe two)
  filter     free checks: repeats of known problems, of the collection, of earlier sketches,
             of each other; leaks; sketches over-represented families are marked
  triage     several judges score every sketch for interest and difficulty, separately, and say
             whether they recognise it                         (cheap-model calls)
  probe      a short web search on the best few                (cheap-model calls with search)
  select     the top `select` sketches become candidates; each is written up and goes through the
             full review pipeline

Every step is saved in state/sessions/<id>.json before the next starts, and model results are
saved by request id, so a killed session resumes where it stopped without paying twice.
"""
from __future__ import annotations

import re
import statistics
from pathlib import Path

from . import roles
from .brief import build_brief
from .collection import _norm
from .llm.calls import RequestTruncated
from .ratings import load_ratings, rating_examples
from .review import online as online_review
from .review.normalize import fingerprint, similarity
from .util import now_iso, read_json, short_hash, write_json

VERDICT = re.compile(r"^\s*VERDICT:\s*(known|close|none)\s*(?:\|\s*(\S+))?\s*$", re.I | re.M)


class SessionStore:
    def __init__(self, state_dir: Path):
        self.dir = Path(state_dir) / "sessions"

    def path(self, sid: str) -> Path:
        return self.dir / f"{sid}.json"

    def load(self, sid: str) -> dict | None:
        return read_json(self.path(sid))

    def save(self, session: dict) -> None:
        session["updated"] = now_iso()
        write_json(self.path(session["id"]), session)

    def all(self) -> list[dict]:
        if not self.dir.exists():
            return []
        out = [read_json(p) for p in sorted(self.dir.glob("s-*.json"))]
        return sorted([s for s in out if s], key=lambda s: (s.get("created", ""), s["id"]))

    def open_sessions(self) -> list[dict]:
        return [s for s in self.all() if s["status"] not in ("done", "failed")]


def new_session(batch: dict, pick: dict, run_id: str, salt: str) -> dict:
    sid = "s-" + short_hash(batch["id"], pick["subject"], pick["route"], pick["seed"], salt, n=10)
    return {"id": sid, "created": now_iso(), "run_id": run_id, "batch_id": batch["id"], "band": batch["band"],
            "subject": pick["subject"], "route": pick["route"], "seed": pick["seed"], "status": "plan",
            "experiments": [], "round": 0, "notes": [], "sketches": [], "dropped": [], "selected": [],
            "candidates": [], "requests": []}


def _pseudo_candidate(session: dict) -> dict:
    """The shape pipeline helpers expect, for prompts built at session level."""
    return {"id": session["id"], "seed": session["seed"], "band_target": session["band"],
            "subject": session["subject"], "route": session["route"], "fixture": False,
            "artifacts": {"develop": {"brief": session.get("brief") or {"cards": [], "earlier_attempts": [], "calibration": []}}}}


def _meta(session: dict, step: str) -> dict:
    return {"candidate_id": session["id"], "stage": "ideate", "step": step, "transcript": session.get("transcript", "")}


def _owner_section(ctx) -> str:
    examples = rating_examples(load_ratings(ctx.cfg.state_dir), limit=8)
    if not examples:
        return ""
    return ("Problems the owner of the collection has rated (1 = not interesting, 5 = excellent), with notes:\n"
            + "\n".join(f"- [{e['rating']}/5] {e['statement']}" + (f" Owner's note: {e['note']}" if e["note"] else "")
                        for e in examples))


# --- steps ---------------------------------------------------------------------------------------
def step_plan(ctx, session: dict) -> None:
    from .pipeline import _plan_message, _run_experiments
    if "brief" not in session:
        session["brief"] = build_brief(ctx, {**_pseudo_candidate(session), "batch_id": session["batch_id"]})
    v, system = roles.prompt("ideate-plan")
    user = "\n\n".join(x for x in [_plan_message(ctx, _pseudo_candidate(session)), _owner_section(ctx)] if x)
    res = ctx.client.call(role="setter", prompt_version=v, system=system, user=user, schema=roles.SETTER_PLAN,
                          meta=_meta(session, "ideate-plan"), key_salt=session["id"])
    session["plan"] = res["output"]
    session["requests"].append(res["request_id"])
    session["notes"] += res["output"]["notes"]
    session["experiments"] = _run_experiments(ctx, res["output"]["experiments"], 0)
    session["round"] = 1
    session["status"] = "sketch"


def step_sketch(ctx, session: dict) -> None:
    from .pipeline import _dumps, _experiment_view, _plan_message, _run_experiments
    v, system = roles.prompt("ideate-sketches")
    max_rounds = int(ctx.cfg.data["workshop"]["max_experiment_rounds"])
    while True:
        rounds_left = max_rounds - session["round"]
        user = "\n\n".join(x for x in [
            _plan_message(ctx, _pseudo_candidate(session)), _owner_section(ctx),
            "Your plan from the previous step:\n" + _dumps(session["plan"], indent=2),
            "Experiments run so far, with their real output:\n" + _experiment_view(session["experiments"]),
            f"Experiment rounds remaining: {max(rounds_left, 0)}"
            + ("" if rounds_left > 0 else " (asking for more experiments is not possible now; propose sketches)"),
        ] if x)
        res = _sketch_call(ctx, session, v, system, user)
        session["requests"].append(res["request_id"])
        out = res["output"]
        session["notes"] += out["notes"]
        if out["more_experiments"] and rounds_left > 0 and not out["sketches"]:
            session["experiments"] += _run_experiments(ctx, out["more_experiments"], session["round"])
            session["round"] += 1
            ctx.store.save_session(session)
            continue
        break
    n_exp = len(session["experiments"])
    sketches = []
    for i, sk in enumerate(out["sketches"][: int(ctx.cfg.data["ideation"]["max_sketches"])]):
        cited = [j for j in sk.get("evidence_experiments", []) if isinstance(j, int)]
        bad = [j for j in cited if not (0 <= j < n_exp and session["experiments"][j]["result"]["ok"])]
        sketches.append({**sk, "sketch_id": f"K{i + 1:02d}",
                         "evidence_checked": "none cited" if not cited else ("ok" if not bad else f"cites experiments that did not run: {bad}")})
    session["sketches"] = sketches
    session["status"] = "filter"


def _sketch_call(ctx, session: dict, version: str, system: str, user: str) -> dict:
    """The sketch call reasons over every experiment table and writes all sketches in one reply. It
    has its own output limit; if cut off anyway, the client retries once with more room, and here
    the retry also asks for fewer, shorter sketches."""
    conf = ctx.cfg.data["ideation"]
    step = f"ideate-sketches-{session['round']}"
    note = ("\n\nYour previous reply to this request ran out of room before it was complete. "
            f"Propose at most {conf['sketches_after_truncation']} sketches, keep each field to one or two "
            "sentences, and do not ask for more experiments.")
    try:
        return ctx.client.call(role="setter", prompt_version=version, system=system, user=user,
                               schema=roles.IDEATE_SKETCHES, meta=_meta(session, step), key_salt=session["id"],
                               max_tokens=int(conf["sketch_max_tokens"]), truncation_note=note)
    except RequestTruncated as e:
        session.setdefault("truncations", []).append({"step": step, "max_tokens": e.max_tokens, "at": now_iso()})
        raise


def _drop(session: dict, sketch: dict, step: str, reason: str) -> None:
    if any(d["sketch_id"] == sketch["sketch_id"] for d in session["dropped"]):
        return                       # a resumed step must not record the same drop twice
    session["dropped"].append({"sketch_id": sketch["sketch_id"], "step": step, "reason": reason,
                               "statement": sketch["statement"], "idea_family": sketch.get("idea_family", ""),
                               "statement_form": sketch.get("statement_form", "")})


def step_filter(ctx, session: dict) -> None:
    """Free checks, before anything is paid for."""
    from .pipeline import statement_leaks
    hard = float(ctx.cfg.data["review"]["hard_similarity"])
    earlier = []
    for s in ctx.store.sessions.all():
        if s["id"] == session["id"]:
            continue
        for sk in s.get("sketches", []):
            if sk.get("fp"):
                earlier.append((f"sketch {sk['sketch_id']} of session {s['id']}", sk["fp"]))
    for c in ctx.store.candidates():
        fp = c.get("artifacts", {}).get("static", {}).get("statement_fp")
        if fp:
            earlier.append((f"earlier candidate {c['id']} ({c['status']})", fp))
    overused = set(_norm(f) for f in ctx.collection.overused(ctx.cfg.data["review"]["max_family_share"])["idea_families"])
    kept: list[dict] = []
    for sk in session["sketches"]:
        sk["fp"] = fingerprint(sk["statement"])
        if not sk["statement"].strip():
            _drop(session, sk, "filter", "empty statement")
            continue
        leaks = statement_leaks(sk["statement"])
        if leaks:
            _drop(session, sk, "filter", "statement leaks " + ", ".join(leaks))
            continue
        near = ctx.corpus.neighbors(sk["fp"], None, 1) + ctx.collection.neighbors(sk["fp"], None, 1)
        hit = next((n for n in near if n["score"] >= hard), None)
        if hit:
            _drop(session, sk, "filter", f"matches {'a known problem' if hit['kind'] == 'corpus' else 'a collection problem'} "
                                         f"after normalisation: {hit.get('name') or hit['neighbor_id']} (similarity {hit['score']})")
            continue
        old = next(((name, similarity(sk["fp"], fp)["score"]) for name, fp in earlier
                    if similarity(sk["fp"], fp)["score"] >= hard), None)
        if old:
            _drop(session, sk, "filter", f"repeats {old[0]} (similarity {old[1]})")
            continue
        twin = next((k for k in kept if similarity(sk["fp"], k["fp"])["score"] >= hard), None)
        if twin:
            _drop(session, sk, "filter", f"same question as {twin['sketch_id']} in this session")
            continue
        if "did not run" in sk["evidence_checked"]:
            _drop(session, sk, "filter", "cites experiments that did not run")
            continue
        from .pipeline import oeis_check
        sk["oeis"] = oeis_check(ctx, sk.get("answer_terms", ""), sk.get("answer_terms_meaning", ""), fetch_entries=1)
        if sk["oeis"]["known_enumeration"]:
            hit = sk["oeis"]["hits"][0]
            _drop(session, sk, "filter", f"answer values are OEIS {hit['anum']} ({hit['name'][:100]}): asked before")
            continue
        sk["overused_family"] = _norm(sk.get("idea_family")) in overused
        kept.append(sk)
    session["surviving"] = [k["sketch_id"] for k in kept]
    session["status"] = "triage" if kept else "done"


def _sketch_view(sk: dict) -> str:
    return "\n".join([f"Sketch {sk['_alias']}:", sk["statement"].strip(),
                      f"Claimed answer: {sk.get('answer') or '(none stated)'}",
                      f"Setter's key idea: {sk.get('key_idea', '')}",
                      f"Setter on why it is interesting: {sk.get('why_interesting', '')}",
                      f"Setter on surprise: {sk.get('surprise', '')}",
                      f"Setter on cheap routes: {sk.get('cheap_routes', '')}",
                      f"Setter's own resemblance check: {sk.get('known_risk', '')}"]
                     + [f"OEIS: the answer values match {h['anum']} ({h['name'][:120]}); say in 'recognized' if it is the same quantity"
                        for h in (sk.get("oeis") or {}).get("hits", [])])


def step_triage(ctx, session: dict) -> None:
    from .pipeline import _band_brief, olympiad_scope
    import random
    conf = ctx.cfg.data["ideation"]
    by_id = {k["sketch_id"]: k for k in session["sketches"]}
    alive = [by_id[i] for i in session["surviving"]]
    v, system = roles.prompt("triage")
    reports = session.setdefault("triage", {})
    for seat in range(1, int(conf["judges"]) + 1):
        if str(seat) in reports:
            continue
        order = list(alive)
        random.Random(f"{session['id']}:{seat}").shuffle(order)
        aliases = {}
        for n, sk in enumerate(order, 1):
            alias = f"S{n:02d}"
            aliases[alias] = sk["sketch_id"]
            sk["_alias"] = alias
        user = "\n\n".join(x for x in [
            f"Committee seat {seat}. Requested band: {session['band']}",
            _band_brief(ctx.cfg, session["band"]), olympiad_scope(ctx.cfg), _owner_section(ctx),
            "Sketches:\n\n" + "\n\n".join(_sketch_view(sk) for sk in order),
        ] if x)
        for sk in order:
            sk.pop("_alias", None)
        res = ctx.client.call(role="triage", prompt_version=v, system=system, user=user,
                              schema=roles.triage(ctx.cfg.band_names), meta=_meta(session, f"triage-{seat}"),
                              key_salt=session["id"])
        out = res["output"]
        reports[str(seat)] = {"aliases": aliases, "request": res["request_id"],
                              "ratings": [{**r, "sketch_id": aliases.get(r["sketch_id"], r["sketch_id"])} for r in out["ratings"]],
                              "top_picks": [aliases.get(p, p) for p in out["top_picks"]]}
        session["requests"].append(res["request_id"])
        ctx.store.save_session(session)
    _pool(ctx, session, alive)
    session["status"] = "probe"


def _pool(ctx, session: dict, alive: list[dict]) -> None:
    conf = ctx.cfg.data["ideation"]
    names = ctx.cfg.band_names
    target = names.index(session["band"])
    scored = []
    for sk in alive:
        ratings = [r for rep in session["triage"].values() for r in rep["ratings"] if r["sketch_id"] == sk["sketch_id"]]
        if not ratings:
            _drop(session, sk, "triage", "no judge rated it")
            continue
        interest = statistics.mean(float(r["interest"]) for r in ratings)
        bands = sorted(names.index(r["band"]) for r in ratings if r["band"] in names)
        band = names[bands[len(bands) // 2]] if bands else ""
        picks = sum(sk["sketch_id"] in rep["top_picks"] for rep in session["triage"].values())
        recognised = [r for r in ratings if r.get("recognized", "").strip()
                      and float(r.get("recognized_confidence", 0)) >= float(conf["recognized_confidence"])]
        summary = {"interest": round(interest, 2), "interest_spread": round(max(float(r["interest"]) for r in ratings)
                                                                            - min(float(r["interest"]) for r in ratings), 2),
                   "band": band, "picks": picks, "judges": len(ratings),
                   "reasons": [r["reason"] for r in ratings], "objections": [r["objection"] for r in ratings],
                   "recognized": [f"{r['recognized']} ({r['recognized_confidence']})" for r in ratings if r.get("recognized", "").strip()]}
        sk["triage"] = summary
        beyond = [r["out_of_syllabus"] for r in ratings if r.get("out_of_syllabus", "").strip()]
        routine = [r["after_standard_facts"] for r in ratings if r.get("routine_after_standard_facts")]
        summary["out_of_syllabus"] = beyond
        summary["routine_after_standard_facts"] = routine
        if recognised:
            _drop(session, sk, "triage", "a judge recognised it: " + "; ".join(r["recognized"] for r in recognised))
        elif len(beyond) * 2 > len(ratings):
            _drop(session, sk, "triage", "needs theory outside the olympiad syllabus: " + "; ".join(beyond)[:240])
        elif len(routine) * 2 > len(ratings):
            _drop(session, sk, "triage", "routine once standard facts are applied: " + "; ".join(routine)[:240])
        elif interest < float(conf["min_interest"]):
            _drop(session, sk, "triage", f"pooled interest {interest:.1f} below {conf['min_interest']}")
        elif band and names.index(band) < target:
            _drop(session, sk, "triage", f"judged {band}, below the requested {session['band']}")
        else:
            score = interest + 0.5 * picks - (1.0 if sk.get("overused_family") else 0.0)
            scored.append((score, sk["sketch_id"]))
    scored.sort(key=lambda t: (-t[0], t[1]))
    session["ranking"] = [sid for _, sid in scored]


def _parse_probe(text: str) -> tuple[str, str]:
    m = None
    for m in VERDICT.finditer(text or ""):
        pass
    if not m:
        return "unclear", ""
    return m.group(1).lower(), (m.group(2) or "")


def _same_problem_groups(ctx, session: dict) -> list[set[str]]:
    """One cheap call: which of the shortlisted sketches are the same problem in disguise.

    The idea-family check only compares the setter's own labels; in the first OpenRouter pilot it let
    through 'closed walks in a digraph mod 2' and 'traces of matrix powers mod 2' as two picks."""
    if "dupe_groups" in session:
        return [set(g) for g in session["dupe_groups"]]
    conf = ctx.cfg.data["ideation"]
    by_id = {k["sketch_id"]: k for k in session["sketches"]}
    shortlist = session.get("ranking", [])[: int(conf["probe_top"]) + int(conf["select"])]
    if len(shortlist) < 2:
        session["dupe_groups"] = []
        return []
    v, system = roles.prompt("dedupe")
    user = "Shortlisted sketches:\n\n" + "\n\n".join(f"Sketch {sid}:\n{by_id[sid]['statement'].strip()}\n"
                                                    f"Key idea: {by_id[sid].get('key_idea', '')}" for sid in shortlist)
    res = ctx.client.call(role="triage", prompt_version=v, system=system, user=user, schema=roles.DEDUPE,
                          meta=_meta(session, "dedupe"), key_salt=session["id"])
    session["requests"].append(res["request_id"])
    groups = [sorted(set(g["sketch_ids"]) & set(shortlist)) for g in res["output"]["groups"]]
    session["dupe_groups"] = [g for g in groups if len(g) > 1]
    session["dupe_reasons"] = [g["why"] for g in res["output"]["groups"]]
    ctx.store.save_session(session)
    return [set(g) for g in session["dupe_groups"]]


def step_probe(ctx, session: dict) -> None:
    from .llm.evidence import all_urls, norm_url
    conf = ctx.cfg.data["ideation"]
    groups = _same_problem_groups(ctx, session)
    hard = float(ctx.cfg.data["review"]["hard_similarity"])
    by_id = {k["sketch_id"]: k for k in session["sketches"]}
    probes = session.setdefault("probes", {})
    v, system = roles.prompt("probe")
    online = {"max_searches": int(conf["probe_searches"]), "max_fetches": int(conf["probe_fetches"]),
              "tool_version": ctx.cfg.data["review"]["online"].get("tool_version", "20250305"),
              "fetch_tool_version": ctx.cfg.data["review"]["online"].get("fetch_tool_version", "20260209"),
              "fetch_max_tokens": 4000, "blocked_domains": ctx.cfg.data["review"]["online"].get("blocked_domains", [])}
    selected = [s for s in session.get("selected", [])]
    for sid in session.get("ranking", []):
        if len(selected) >= int(conf["select"]):
            break
        if len(probes) >= int(conf["probe_top"]) and sid not in probes:
            break
        sk = by_id[sid]
        if any(sid in g and o in g for o in selected for g in groups):
            _drop(session, sk, "select", "same problem as a sketch already selected")
            continue
        if sid not in probes:
            if not ctx.cfg.data["review"]["online"].get("enabled", True):
                probes[sid] = {"verdict": "skipped", "url": "", "reason": "online search disabled"}
            else:
                user = "\n\n".join([
                    "Sketch\n------\n" + sk["statement"],
                    f"Claimed answer: {sk.get('answer') or '(none)'}", f"Key idea: {sk.get('key_idea', '')}",
                    (f"First values of the answer: {sk.get('answer_terms')} ({sk.get('answer_terms_meaning', '')})"
                     if sk.get("answer_terms") else ""),
                    f"Allowance: at most {online['max_searches']} searches and {online['max_fetches']} page fetches.",
                ])
                res = ctx.client.call(role="prober", prompt_version=v, system=system, user=user, schema=None,
                                      meta=_meta(session, f"probe-{sid}"), tools=online_review.tools(online),
                                      tool_reserve=online_review.reserve(online), key_salt=session["id"],
                                      sanitize_evidence=online_review.evidence_sanitizer(sk["fp"]))
                evidence = online_review.evidence_sanitizer(sk["fp"])(res["evidence"])
                verdict, url = _parse_probe(res["output"]["text"])
                if url and norm_url(url) not in all_urls(evidence):
                    url_note = " (URL not among the pages the tools returned)"
                else:
                    url_note = ""
                page_hit = next((p for p in evidence.get("fetched", []) if (p.get("similarity") or {}).get("score", 0) >= hard), None)
                if page_hit:
                    verdict, url, url_note = "known", page_hit["url"], " (page text matches after normalisation)"
                probes[sid] = {"verdict": verdict, "url": url, "note": url_note, "request": res["request_id"],
                               "searches": online_review.searches_executed(evidence),
                               "report_tail": (res["output"]["text"] or "")[-600:]}
                session["requests"].append(res["request_id"])
            ctx.store.save_session(session)
        p = probes[sid]
        if p["verdict"] in ("known", "close"):
            _drop(session, sk, "probe", f"{'already public' if p['verdict'] == 'known' else 'close public variant'}: "
                                        f"{p['url'] or 'no URL given'}{p.get('note', '')}")
        elif sid not in selected:
            twin = next((o for o in selected for g in groups if sid in g and o in g), None)
            if twin:
                _drop(session, sk, "select", f"same problem as {twin}, already selected")
                continue
            family = _norm(sk.get("idea_family"))
            if any(_norm(by_id[o].get("idea_family")) == family and family for o in selected):
                _drop(session, sk, "select", "same idea family as a sketch already selected in this session")
                continue
            selected.append(sid)
    session["selected"] = selected
    for sid in session.get("ranking", []):
        if sid not in selected and not any(d["sketch_id"] == sid for d in session["dropped"]):
            _drop(session, by_id[sid], "select", "ranked below the selected sketches" if sid not in probes
                  else "not selected")
    session["status"] = "spawn"


def step_spawn(ctx, session: dict) -> list[str]:
    """Turn each selected sketch into a candidate whose development starts from the session."""
    by_id = {k["sketch_id"]: k for k in session["sketches"]}
    max_rounds = int(ctx.cfg.data["workshop"]["max_experiment_rounds"])
    created = []
    for rank, sid in enumerate(session["selected"]):
        sk = by_id[sid]
        seed = {**session["seed"], "sketch": {k: v for k, v in sk.items() if k not in ("fp",)},
                "session_id": session["id"], "rank": rank}
        cand = ctx.store.new_candidate(band=session["band"], subject=session["subject"], route=session["route"],
                                       seed=seed, run_id=ctx.run["id"], batch_id=session["batch_id"],
                                       salt=f"{session['id']}:{sid}")
        existing = ctx.store.load_candidate(cand["id"])
        if existing is None:
            cand["artifacts"]["develop"] = {
                "brief": session["brief"], "plan": session["plan"], "experiments": session["experiments"],
                # The write-up may run one more round of experiments to settle the chosen question.
                "round": min(session["round"], max_rounds - 1), "plan_request": session["requests"][0],
                "session_notes": list(session["notes"]),
            }
            cand["artifacts"]["triage"] = {"session_id": session["id"], "sketch_id": sid, **sk.get("triage", {}),
                                           "probe": session.get("probes", {}).get(sid, {})}
            ctx.store.save_candidate(cand)
        created.append(cand["id"])
    session["candidates"] = created
    session["status"] = "done"
    return created


STEPS = {"plan": step_plan, "sketch": step_sketch, "filter": step_filter, "triage": step_triage,
         "probe": step_probe}


def run_session(ctx, session: dict, log=print) -> list[str]:
    """Advance a session to the end. Returns the ids of the candidates it created."""
    while session["status"] not in ("done", "failed", "spawn"):
        step = session["status"]
        log(f"  [{session['id']}] {step}")
        STEPS[step](ctx, session)
        ctx.store.save_session(session)
        ctx.checkpoint(f"{session['id']} {step}")
    created = []
    if session["status"] == "spawn":
        created = step_spawn(ctx, session)
        ctx.store.save_session(session)
        ctx.checkpoint(f"{session['id']} spawn")
    return created
