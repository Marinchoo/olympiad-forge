"""The candidate pipeline: one function per stage, each resumable.

Stage order (cheap, decisive checks first):
  develop -> static -> originality -> verify -> solve -> prior_art -> ablation -> difficulty -> decide
  -> publish
(The comparison with the local corpus comes before proof verification: in the first live runs it
was the most frequent reason for rejection, and it is cheaper than verifying and solving.)

A candidate file records the next pending stage and every artifact produced so far. A stage
function reads artifacts, does its work, writes its artifact and names the next stage; the caller
saves the candidate after every stage, so a killed run resumes at the stage that was in progress
and model calls already saved are reused instead of re-bought.
"""
from __future__ import annotations

import json
import re
from dataclasses import dataclass, field
from typing import Callable

from . import roles
from .collection import Collection
from .corpus import Corpus
from .brief import build_brief
from .ideas import CardStore
from .llm.calls import ModelClient
from .review import compute, gates
from .review import online as online_review
from .review.normalize import fingerprint, similarity
from .sandbox import run_script
from .store import Store
from .util import fault_point, now_iso

STAGES = ["develop", "static", "originality", "verify", "solve", "prior_art", "ablation", "difficulty", "decide",
          "publish"]
LEAK_PATTERNS = [
    (r"\bhint\b", "the word 'hint'"),
    (r"https?://", "a URL"),
    (r"\b(IMO|USAMO|USAJMO|Putnam|AoPS|ISL|shortlist|olympiad \d{4}|TSTST?|APMO|EGMO)\b", "a contest or source name"),
    (r"\b(idea card|card k-|well[- ]known problem|as in the classical)\b", "a reference to its origin"),
]


@dataclass
class Context:
    cfg: object
    store: Store
    client: ModelClient
    corpus: Corpus
    cards: CardStore
    collection: Collection
    run: dict
    checkpoint: Callable[[str], None] = lambda label: None
    log: Callable[[str], None] = print
    anchors: dict = field(default_factory=dict)
    oeis: object = None              # forge.oeis.OEIS, or None when not set up


def oeis_check(ctx: Context, terms: str, meaning: str, fetch_entries: int = 2) -> dict:
    from .oeis import check
    if ctx.oeis is None:
        return {"terms": [], "looked_up": False, "hits": [], "known_enumeration": False, "reason": "OEIS not configured"}
    return check(ctx.oeis, terms, meaning, fetch_entries=fetch_entries)


def _dumps(obj, **kw) -> str:
    """JSON for prompts. Keys are always sorted: state files are written with sorted keys, so
    without this the same data would serialise differently before and after a reload, the request
    id would change, and a resumed run would buy the same call a second time."""
    return json.dumps(obj, ensure_ascii=False, sort_keys=True, **kw)


def _meta(cand: dict, stage: str, step: str) -> dict:
    return {"candidate_id": cand["id"], "stage": stage, "step": step, "transcript": cand.get("transcript", "")}


def _record(cand: dict, stage: str, outcome: str, requests: list[str] | None = None) -> None:
    cand["history"].append({"stage": stage, "outcome": outcome, "at": now_iso(), "requests": requests or []})


def _terminal(cand: dict, status: str, reason: str) -> None:
    cand["status"] = status
    cand["stage"] = "done"
    cand["decision"] = cand.get("decision") or {"outcome": status, "reasons": [reason], "gates": {}}
    cand["closed"] = now_iso()


def proposal_of(cand: dict) -> dict:
    return cand["artifacts"]["develop"]["proposal"]


# --- develop -----------------------------------------------------------------------------------
def _band_brief(cfg, band: str) -> str:
    lines = ["Difficulty bands, easiest first:"]
    for b in cfg.data["bands"]:
        marker = "  <- requested" if b["name"] == band else ""
        lines.append(f"- {b['name']}: {b.get('description', '')}{marker}")
    return "\n".join(lines)


def olympiad_scope(cfg) -> str:
    """The owner's standard for an acceptable problem: syllabus, and what must remain after standard facts."""
    o = cfg.data.get("olympiad") or {}
    parts = [x.strip() for x in (o.get("syllabus", ""), o.get("standard", "")) if x and x.strip()]
    return ("What counts as an acceptable problem here:\n" + "\n\n".join(parts)) if parts else ""


def _plan_message(ctx: Context, cand: dict) -> str:
    seed = cand["seed"]
    brief = cand["artifacts"]["develop"]["brief"]
    parts = [_band_brief(ctx.cfg, cand["band_target"]),
             f"Requested band: {cand['band_target']}\nSubject: {cand['subject']}\nRoute: {cand['route']}"]
    scope = olympiad_scope(ctx.cfg)
    if scope:
        parts.append(scope)
    if brief["cards"]:
        parts.append("Idea cards, each with the known problem it was mined from (your problem must not be that "
                     "problem or a variant of it):\n" + _dumps(brief["cards"], indent=2))
    if seed.get("object"):
        parts.append(f"Starting object for exploration: {seed['object']}")
    if brief["earlier_attempts"]:
        parts.append("Earlier attempts from this same seed and how they ended (do not repeat or lightly vary them):\n"
                     + _dumps(brief["earlier_attempts"], indent=2))
    if brief["calibration"]:
        parts.append("How the selection committee rated earlier proposals for this band:\n"
                     + _dumps(brief["calibration"], indent=2))
    avoid = seed.get("avoid") or {}
    if any(avoid.values()):
        parts.append("Already over-represented in the collection (steer away):\n" + _dumps(avoid, indent=2))
    sketch = seed.get("sketch")
    if sketch:
        tri = sketch.get("triage") or {}
        parts.append(
            "This session already explored the material and produced many sketches. A triage committee picked the "
            "one below to be written up. Write up this question: you may sharpen, generalise or simplify it, but do "
            "not switch to a different question. If it does not survive a careful look, abandon it.\n\n"
            "Selected sketch:\n" + sketch["statement"].strip()
            + f"\nClaimed answer: {sketch.get('answer') or '(none stated)'}"
            + f"\nKey idea: {sketch.get('key_idea', '')}"
            + f"\nEvidence: {sketch.get('evidence', '')}"
            + (f"\nWhat the committee liked: " + " | ".join(tri.get("reasons", [])) if tri.get("reasons") else "")
            + (f"\nThe committee's objections (address them if you can): " + " | ".join(tri.get("objections", []))
               if tri.get("objections") else ""))
    return "\n\n".join(parts)


def _experiment_view(experiments: list[dict]) -> str:
    """Experiments exactly as run, with real output. Timing is left out so replays stay stable."""
    blocks = []
    for i, e in enumerate(experiments):
        r = e["result"]
        status = "ok" if r["ok"] else ("refused: " + r["rejected"] if r["rejected"] else
                                       "timed out" if r["timed_out"] else "failed")
        blocks.append(f"Experiment {i} ({e['purpose']}) [{status}]\n--- code ---\n{e['code']}\n--- output ---\n"
                      f"{r['stdout'] or '(no output)'}" + (f"\n--- stderr ---\n{r['stderr']}" if r["stderr"] and not r["ok"] else ""))
    return "\n\n".join(blocks) if blocks else "(no experiments were run)"


def _run_experiments(ctx: Context, specs: list[dict], round_no: int) -> list[dict]:
    timeout = ctx.cfg.data["workshop"]["experiment_timeout_s"]
    out = []
    for spec in specs[:6]:
        res = run_script(spec["code"], timeout_s=timeout)
        out.append({"round": round_no, "purpose": spec["purpose"], "code": spec["code"], "result": res.to_dict(),
                    "ran_at": now_iso()})
    return out


def stage_develop(ctx: Context, cand: dict) -> str:
    art = cand["artifacts"].setdefault("develop", {})
    seed = cand["seed"]
    if seed.get("provided"):
        # A candidate submitted for review (controls, human submissions): no setter call is made.
        art.update({"imported": True, "proposal": seed["proposal"], "plan": None, "experiments": [],
                    "notes": seed.get("notes", [])})
        _record(cand, "develop", "imported")
        return "static"

    requests = []
    if "brief" not in art:
        art["brief"] = build_brief(ctx, cand)
        ctx.store.save_candidate(cand)
    plan_v, plan_sys = roles.prompt("setter-plan")
    plan_user = _plan_message(ctx, cand)
    if "plan" not in art:
        res = ctx.client.call(role="setter", prompt_version=plan_v, system=plan_sys, user=plan_user,
                              schema=roles.SETTER_PLAN, meta=_meta(cand, "develop", "setter-plan"),
                              key_salt=cand["id"])
        art["plan"] = res["output"]
        art["plan_request"] = res["request_id"]
        art["experiments"] = []
        art["round"] = 0
        requests.append(res["request_id"])
        ctx.store.save_candidate(cand)
    if art["round"] == 0:
        art["experiments"] += _run_experiments(ctx, art["plan"]["experiments"], 0)
        art["round"] = 1
        ctx.store.save_candidate(cand)

    final_v, final_sys = roles.prompt("setter-final")
    max_rounds = int(ctx.cfg.data["workshop"]["max_experiment_rounds"])
    while True:
        rounds_left = max_rounds - art["round"]
        user = "\n\n".join([
            plan_user,
            "Your plan from the previous step:\n" + _dumps(art["plan"], indent=2),
            "Experiments run so far, with their real output:\n" + _experiment_view(art["experiments"]),
            f"Experiment rounds remaining: {max(rounds_left, 0)}"
            + ("" if rounds_left > 0 else " (more_experiments is not available now)"),
        ])
        res = ctx.client.call(role="setter", prompt_version=final_v, system=final_sys, user=user,
                              schema=roles.setter_final(ctx.cfg.band_names),
                              meta=_meta(cand, "develop", f"setter-final-{art['round']}"), key_salt=cand["id"])
        requests.append(res["request_id"])
        out = res["output"]
        if out["decision"] == "more_experiments" and rounds_left > 0 and out["experiments"]:
            art.setdefault("round_notes", []).extend(out["notes"])
            art["experiments"] += _run_experiments(ctx, out["experiments"], art["round"])
            art["round"] += 1
            ctx.store.save_candidate(cand)
            continue
        break

    art["final_request"] = res["request_id"]
    if out["decision"] != "propose" or not out["statement"].strip() or not out["solution"].strip():
        art["abandoned"] = out.get("abandon_reason") or "the setter did not reach a provable statement"
        _record(cand, "develop", "abandoned", requests)
        _terminal(cand, "rejected", "setter abandoned the direction: " + art["abandoned"])
        return "done"

    # Keep the development record honest: a failed conjecture said to be refuted by an experiment
    # must point at an experiment that really ran.
    checked = []
    for fc in out["failed_conjectures"]:
        entry = dict(fc)
        if fc["refuted_by"] == "experiment":
            idx = fc["experiment_index"]
            ok = 0 <= idx < len(art["experiments"]) and art["experiments"][idx]["result"]["ok"]
            entry["evidence_verified"] = bool(ok)
        else:
            entry["evidence_verified"] = None
        checked.append(entry)
    out = {**out, "failed_conjectures": checked}
    art["proposal"] = out
    base_notes = art["session_notes"] if "session_notes" in art else art["plan"]["notes"]
    if seed.get("sketch"):
        tri = cand["artifacts"].get("triage", {})
        base_notes = base_notes + [
            f"Chosen from ideation session {seed.get('session_id')} as sketch {tri.get('sketch_id', '')}, "
            f"with pooled interest {tri.get('interest', '?')}/10 from {tri.get('judges', '?')} judges."]
    art["notes"] = base_notes + art.get("round_notes", []) + out["notes"]
    _record(cand, "develop", "proposed", requests)
    return "static"


# --- static: free, deterministic review --------------------------------------------------------
def statement_leaks(statement: str) -> list[str]:
    return [label for pat, label in LEAK_PATTERNS if re.search(pat, statement, flags=re.I)]


def stage_static(ctx: Context, cand: dict) -> str:
    prop = proposal_of(cand)
    review = ctx.cfg.data["review"]
    k = int(review["neighbors"])
    sfp = fingerprint(prop["statement"])
    pfp = fingerprint(prop["solution"])
    neighbors = ctx.corpus.neighbors(sfp, pfp, k) + ctx.collection.neighbors(sfp, pfp, k)
    neighbors = [n for n in neighbors if n["neighbor_id"] != cand["id"]]
    # The problems this candidate's idea cards were mined from are always compared explicitly,
    # however dissimilar the wording: they are where a rebuilt source problem would come from.
    present = {n["neighbor_id"]: n for n in neighbors}
    for cid in cand["seed"].get("card_ids", []):
        card = ctx.cards.get(cid)
        if not card:
            continue
        entry = present.get(card["problem_id"]) or ctx.corpus.entry(card["problem_id"], sfp, pfp)
        if entry is not None:
            entry["seed_source"] = True
            if card["problem_id"] not in present:
                neighbors.append(entry)
                present[card["problem_id"]] = entry
    for n in neighbors:
        n["text_available"] = (ctx.corpus.text(n["neighbor_id"]) is not None) if n["kind"] == "corpus" \
            else ctx.collection.get(n["neighbor_id"]) is not None
    neighbors.sort(key=lambda n: -max(n["score"], n["proof_score"]))

    earlier = []
    session_id = cand["seed"].get("session_id")
    for other in ctx.store.candidates():
        if other["id"] in (cand["id"], cand.get("parent")) or other["status"] == "pending":
            continue
        if session_id and other["seed"].get("session_id") == session_id:
            continue      # picks of one session were already compared by its same-problem check
        ofp = other.get("artifacts", {}).get("static", {}).get("statement_fp")
        if ofp and other["status"] in ("rejected", "quarantined"):
            s = similarity(sfp, ofp)["score"]
            if s >= float(review["hard_similarity"]):
                earlier.append({"candidate_id": other["id"], "status": other["status"], "score": s})

    oeis = oeis_check(ctx, prop.get("answer_terms", ""), prop.get("answer_terms_meaning", ""))
    formal = prop.get("formal") or {}
    symbolic = compute.run_symbolic(formal)
    scripts = [compute.run_check_script(formal.get("check_script", ""), "setter")]
    assessment = compute.assess(symbolic, scripts, ctx.cfg.band_names[0])
    cand["artifacts"]["static"] = {
        "statement_fp": sfp, "proof_fp": pfp, "neighbors": neighbors,
        "earlier_duplicates": earlier,
        "sibling_suspects": ctx.collection.sibling_suspects(prop, review["sibling_similarity"]),
        "statement_leaks": statement_leaks(prop["statement"]),
        "oeis": oeis,
        "symbolic": symbolic, "scripts": scripts, "assessment": assessment,
        "search_scope": {"corpus": ctx.corpus.scope(), "collection_problems": len(ctx.collection.entries),
                         "earlier_candidates": len(ctx.store.candidates())},
    }
    # If a free check already decides the outcome, stop before spending anything on review.
    art = cand["artifacts"]
    target = cand["band_target"]
    decided = (gates.correctness_gate(art)["status"] == gates.REJECT
               or gates.originality_gate(art, review)["status"] == gates.REJECT
               or gates.difficulty_gate(art, ctx.cfg.band_names, target)["status"] == gates.REJECT
               or bool(art["static"]["statement_leaks"]))
    _record(cand, "static", "decided early" if decided else "clear")
    return "decide" if decided else "originality"


# --- verify ------------------------------------------------------------------------------------
def _formal_view(formal: dict) -> str:
    if not formal or formal.get("claim_type") in (None, "none"):
        return ""
    return (f"Formal shadow of the claim supplied by the author: for {formal['variables']} "
            f"({formal['domain']}): {formal['lhs']} {formal['relation']} {formal['rhs']}")


def _referee(ctx: Context, cand: dict, prop: dict, step: str) -> tuple[dict, dict, str]:
    v, system = roles.prompt("verifier")
    user = "\n\n".join(x for x in [
        "Statement\n---------\n" + prop["statement"],
        ("Claimed answer\n--------------\n" + prop["answer"]) if prop.get("answer", "").strip() else "",
        "Proposed solution\n-----------------\n" + prop["solution"],
        ("Second proposed solution\n------------------------\n" + prop["alternative_solution"])
        if prop.get("alternative_solution", "").strip() else "",
        _formal_view(prop.get("formal") or {}),
    ] if x)
    res = ctx.client.call(role="verifier", prompt_version=v, system=system, user=user, schema=roles.VERIFIER,
                          meta=_meta(cand, "verify", step))
    report = res["output"]
    return report, compute.run_check_script(report.get("check_script", ""), "verifier"), res["request_id"]


def _defects(report: dict) -> list[str]:
    """Everything the referee wants changed, as text for the setter."""
    out = [f"[{lc['status']}] {lc['step']}: {lc['comment']}" for lc in report.get("line_checks", []) if lc["status"] != "ok"]
    out += [f"[{i['severity']} issue] {i['description']}" for i in report.get("issues", [])]
    return out


def stage_verify(ctx: Context, cand: dict) -> str:
    """Referee the proof; if it has fixable defects, let the setter repair it once and referee again.

    Without the repair pass a correct proof with one misstated example was quarantined for good
    (first live run). A claim the referee judges false is never sent for repair."""
    prop = proposal_of(cand)
    report, script_result, request = _referee(ctx, cand, prop, "verifier")
    requests = [request]
    art_v: dict = {"report": report, "script_result": script_result, "request": request}
    defects = _defects(report)
    repairable = report["verdict"] != "false" and (defects or report["verdict"] == "gap") \
        and not (script_result.get("ran") and script_result.get("counterexample"))
    if repairable and cand.get("repairs", 0) < int(ctx.cfg.data["workshop"].get("max_repairs", 1)):
        rv, rsystem = roles.prompt("setter-repair")
        ruser = "\n\n".join(x for x in [
            "Statement (fixed)\n-----------------\n" + prop["statement"],
            ("Answer: " + prop["answer"]) if prop.get("answer", "").strip() else "",
            "Your solution\n-------------\n" + prop["solution"],
            ("Your second solution\n--------------------\n" + prop["alternative_solution"])
            if prop.get("alternative_solution", "").strip() else "",
            f"Referee's verdict: {report['verdict']}. {report.get('summary', '')}",
            "Referee's findings:\n" + ("\n".join(f"- {d}" for d in defects) or "- (no itemised findings; see the verdict)"),
        ] if x)
        fix = ctx.client.call(role="setter", prompt_version=rv, system=rsystem, user=ruser, schema=roles.REPAIR,
                              meta=_meta(cand, "verify", "setter-repair"), key_salt=cand["id"])
        out = fix["output"]
        requests.append(fix["request_id"])
        cand["repairs"] = cand.get("repairs", 0) + 1
        art_v["repair"] = {"request": fix["request_id"], "what_changed": out["what_changed"],
                           "repaired": not out["cannot_repair"] and bool(out["solution"].strip()),
                           "reason": out["reason"], "first_report": report, "first_script_result": script_result}
        if art_v["repair"]["repaired"]:
            prop["solution"] = out["solution"]
            prop["alternative_solution"] = out["alternative_solution"]
            cand["artifacts"]["static"]["proof_fp"] = fingerprint(prop["solution"])
            dev = cand["artifacts"]["develop"]
            dev["notes"] = (dev.get("notes") or []) + [f"Proof corrected after refereeing: {out['what_changed']}"]
            report, script_result, request = _referee(ctx, cand, prop, "verifier-2")
            requests.append(request)
            art_v.update({"report": report, "script_result": script_result, "request": request})
    cand["artifacts"]["verify"] = art_v
    _record(cand, "verify", report["verdict"] + (" (after repair)" if art_v.get("repair", {}).get("repaired") else ""), requests)
    if gates.correctness_gate(cand["artifacts"])["status"] != gates.PASS:
        return "decide"
    return "solve"


# --- solve (statement only) --------------------------------------------------------------------
def stage_solve(ctx: Context, cand: dict) -> str:
    prop = proposal_of(cand)
    v, system = roles.prompt("solver")
    user = "Problem\n-------\n" + prop["statement"] + "\n\n" + _band_brief(ctx.cfg, "").replace("  <- requested", "")
    res = ctx.client.call(role="solver", prompt_version=v, system=system, user=user,
                          schema=roles.solver(ctx.cfg.band_names), meta=_meta(cand, "solve", "solver"))
    cand["artifacts"]["solve"] = {"report": res["output"], "request": res["request_id"]}
    _record(cand, "solve", res["output"]["route"], [res["request_id"]])
    return "prior_art"


# --- originality -------------------------------------------------------------------------------
def _neighbor_dossier(ctx: Context, cand: dict) -> tuple[str, list[str]]:
    static = cand["artifacts"]["static"]
    blocks, with_text = [], []
    suspects = {s["neighbor_id"]: s for s in static.get("sibling_suspects", [])}
    ids = [n["neighbor_id"] for n in static["neighbors"]]
    extra = [{"neighbor_id": sid, "kind": "output", "name": f"collection {sid}", "score": 0.0, "proof_score": 0.0,
              "statement": {}} for sid in suspects if sid not in ids]
    for n in static["neighbors"] + extra:
        head = (f"Neighbour {n['neighbor_id']} [{n['kind']}] {n.get('name', '')}: statement similarity "
                f"{n['score']}, proof-structure similarity {n['proof_score']}")
        if n["neighbor_id"] in suspects:
            head += " (flagged as a possible sibling: similar decisive observation or idea family)"
        if n.get("seed_source"):
            head += ("\nThis is the problem the candidate's idea card was mined from. Say explicitly whether the new "
                     "problem is that problem again, a special case, a generalisation, or a re-parametrisation of it.")
        body = ""
        if n["kind"] == "corpus":
            rec = ctx.corpus.text(n["neighbor_id"])
            if rec:
                sols = "\n\n".join(f"[{s.get('kind', 'solution')}] {s['text'][:3500]}" for s in rec.get("solutions", [])[:2])
                body = f"Statement: {rec['statement'][:3000]}\n\nSolutions:\n{sols}"
        else:
            entry = ctx.collection.get(n["neighbor_id"])
            if entry:
                pdir = ctx.collection.problems_dir / entry["band"] / entry["id"]
                st = (pdir / "statement.md").read_text(encoding="utf-8") if (pdir / "statement.md").exists() else ""
                so = (pdir / "solution.md").read_text(encoding="utf-8") if (pdir / "solution.md").exists() else ""
                body = (f"Statement: {st[:3000]}\n\nDecisive observation: {entry.get('decisive_observation', '')}"
                        f"\n\nSolution: {so[:3500]}")
        if body:
            with_text.append(n["neighbor_id"])
        blocks.append(head + ("\n" + body if body else "\n(text not available locally; scores only)"))
    for hit in (static.get("oeis") or {}).get("hits", []):
        e = hit.get("entry") or {}
        blocks.append(f"Neighbour {hit['anum']} [OEIS sequence whose terms match the answer values "
                      f"{static['oeis']['terms']} ({static['oeis'].get('meaning', '')})]\nName: {hit['name']}"
                      + (f"\nFormulas: {' | '.join(e.get('formula', []))[:600]}" if e.get("formula") else "")
                      + (f"\nLinks and references: {' | '.join(e.get('links', []) + e.get('reference', []))[:900]}"
                         if e.get("links") or e.get("reference") else ""))
        with_text.append(hit["anum"])
    return "\n\n---\n\n".join(blocks) if blocks else "(the search returned no neighbours)", with_text


def stage_originality(ctx: Context, cand: dict) -> str:
    prop = proposal_of(cand)
    static = cand["artifacts"]["static"]
    dossier, with_text = _neighbor_dossier(ctx, cand)
    v, system = roles.prompt("originality")
    user = "\n\n".join([
        "New problem\n-----------\n" + prop["statement"],
        "Its solution\n------------\n" + prop["solution"],
        "Decisive observation according to the setter: " + prop.get("decisive_observation", ""),
        "Search scope: " + _dumps(static["search_scope"]),
        "Nearest neighbours\n------------------\n" + dossier,
    ])
    res = ctx.client.call(role="originality", prompt_version=v, system=system, user=user,
                          schema=roles.ORIGINALITY, meta=_meta(cand, "originality", "originality"))
    cand["artifacts"]["originality"] = {"report": res["output"], "request": res["request_id"],
                                        "neighbors_with_text": with_text}
    _record(cand, "originality", res["output"]["verdict"], [res["request_id"]])
    art = cand["artifacts"]
    if gates.originality_gate(art, ctx.cfg.data["review"])["status"] == gates.REJECT \
            or res["output"].get("same_discovery"):
        return "decide"
    return "verify"


# --- prior art online -------------------------------------------------------------------------
def stage_prior_art(ctx: Context, cand: dict) -> str:
    """Search the web for the same or a closely related public problem (see review/online.py)."""
    review = ctx.cfg.data["review"]
    online = review["online"]
    if not online.get("enabled", True):
        cand["artifacts"]["prior_art"] = {"enabled": False}
        _record(cand, "prior_art", "disabled in configuration")
        return "ablation"
    prop = proposal_of(cand)
    art = cand["artifacts"]
    statement_fp = art["static"]["statement_fp"]
    leads = [f"{r['name']} ({r['relation']})" for r in art.get("originality", {}).get("report", {}).get("recalled_relatives", [])]
    recognised = art.get("solve", {}).get("report", {}).get("recognized_source", "").strip()
    if recognised:
        leads.append(recognised)

    v, system = roles.prompt("prior-art-search")
    user = "\n\n".join(x for x in [
        "New problem\n-----------\n" + prop["statement"],
        ("Answer: " + prop["answer"]) if prop.get("answer", "").strip() else "",
        "Decisive observation: " + prop.get("decisive_observation", ""),
        "Solution\n--------\n" + prop["solution"],
        ("Leads to check (problems a reviewer thought this resembled):\n" + "\n".join(f"- {x}" for x in leads)) if leads else "",
        f"Tool allowance: at most {online['max_searches']} searches and {online.get('max_fetches', 0)} page fetches in total. "
        f"A search that repeats an earlier query still uses one up.",
    ] if x)
    search = ctx.client.call(role="searcher", prompt_version=v, system=system, user=user, schema=None,
                             meta=_meta(cand, "prior_art", "prior-art-search"),
                             tools=online_review.tools(online), tool_reserve=online_review.reserve(online),
                             sanitize_evidence=online_review.evidence_sanitizer(statement_fp))
    evidence = online_review.evidence_sanitizer(statement_fp)(search["evidence"])
    report = search["output"]["text"]

    pages = {x["url"]: x.get("title", "") for key in ("results", "fetched", "cited") for x in evidence.get(key, [])}
    jv, jsystem = roles.prompt("prior-art-judge")
    juser = "\n\n".join([
        "New problem\n-----------\n" + prop["statement"],
        "Its solution\n------------\n" + prop["solution"],
        "Searcher's report\n-----------------\n" + (report.strip() or "(the searcher returned no report)"),
        f"Distinct searches executed by the tools: {online_review.searches_executed(evidence)} "
        f"(minimum required: {online.get('min_searches', 5)}; allowance: {online['max_searches']})",
        "Pages actually retrieved by the tools:\n" + ("\n".join(f"- {u} | {t}" for u, t in pages.items()) or "(none)"),
    ] + ([] if getattr(ctx.client.provider, "can_open_pages", True) else [
        "Search capability: the search tool used here returns result titles and short excerpts only; it cannot "
        "open pages. Judge adequacy on the breadth of the searches and on the excerpts. An unopened page is not "
        "a gap unless its title or excerpt suggests the same problem; record any such page as a gap for a "
        "human reviewer."]))
    judge = ctx.client.call(role="online_judge", prompt_version=jv, system=jsystem, user=juser,
                            schema=roles.ONLINE_JUDGE, meta=_meta(cand, "prior_art", "prior-art-judge"))
    assessment = online_review.assess(statement_fp, evidence, judge["output"])
    registered = online_review.register_relatives(ctx.corpus, assessment, review["hard_similarity"])
    art["prior_art"] = {"enabled": True, "report": report, "judgment": judge["output"], "assessment": assessment,
                        "registered_relatives": registered, "requests": [search["request_id"], judge["request_id"]]}
    _record(cand, "prior_art", judge["output"]["verdict"], art["prior_art"]["requests"])
    if gates.originality_gate(art, review)["status"] == gates.REJECT:
        return "decide"
    return "ablation"


# --- ablation ----------------------------------------------------------------------------------
def stage_ablation(ctx: Context, cand: dict) -> str:
    prop = proposal_of(cand)
    v, system = roles.prompt("ablation")
    user = "\n\n".join([
        "Statement\n---------\n" + prop["statement"],
        "Solution\n--------\n" + prop["solution"],
        "Ingredients the setter says the solution depends on:\n"
        + _dumps([{"name": i["name"], "role": i["role"], "used_at": i["enabling_line"]}
                      for i in prop.get("ingredients", [])], indent=2),
        "Interaction claimed by the setter: " + (prop.get("interaction") or "(none: single idea)"),
    ])
    res = ctx.client.call(role="ablation", prompt_version=v, system=system, user=user, schema=roles.ABLATION,
                          meta=_meta(cand, "ablation", "ablation"))
    report = res["output"]
    cand["artifacts"]["ablation"] = {"report": report, "request": res["request_id"]}
    _record(cand, "ablation", report["verdict"], [res["request_id"]])
    if report["verdict"] in ("forced_combination", "contrived") or report["independent_exercises_joined"]:
        return "decide"
    if report["verdict"] == "simplify" or report["simplification_available"]:
        if cand.get("revision", 0) < int(ctx.cfg.data["workshop"]["max_revisions"]) \
                and report["simplified_statement"].strip():
            return "revise"
        return "decide"
    return "difficulty"


def stage_revise(ctx: Context, cand: dict) -> str:
    """Adopt the simpler statement found by ablation as a child candidate that is reviewed afresh."""
    prop = proposal_of(cand)
    abl = cand["artifacts"]["ablation"]["report"]
    v, system = roles.prompt("setter-revise")
    user = "\n\n".join([
        "Current statement\n-----------------\n" + prop["statement"],
        "Current solution\n----------------\n" + prop["solution"],
        "Simpler statement proposed by the editor\n----------------------------------------\n" + abl["simplified_statement"],
        "Editor's notes: " + abl.get("summary", ""),
    ])
    res = ctx.client.call(role="setter", prompt_version=v, system=system, user=user, schema=roles.REVISER,
                          meta=_meta(cand, "revise", "setter-revise"))
    out = res["output"]
    child_prop = {**prop, "statement": out["statement"], "answer": out["answer"], "solution": out["solution"],
                  "formal": out["formal"], "alternative_solution": ""}
    dev = cand["artifacts"]["develop"]
    child = ctx.store.new_candidate(
        band=cand["band_target"], subject=cand["subject"], route=cand["route"],
        seed={**cand["seed"], "provided": True, "proposal": child_prop,
              "notes": dev.get("notes", []) + [f"Statement simplified after editorial review: {out['what_changed']}"]},
        run_id=ctx.run["id"], batch_id=cand.get("batch_id", ""), fixture=cand.get("fixture", False),
        transcript=(cand.get("transcript", "") + "/revised") if cand.get("transcript") else "", parent=cand["id"])
    child["revision"] = cand.get("revision", 0) + 1
    child["artifacts"]["develop"] = {**{k: dev[k] for k in ("plan", "experiments") if k in dev},
                                     "imported": True, "proposal": child_prop, "notes": child["seed"]["notes"]}
    child["stage"] = "static"
    ctx.store.save_candidate(child)
    cand["artifacts"]["revise"] = {"child": child["id"], "request": res["request_id"], "what_changed": out["what_changed"]}
    _record(cand, "revise", f"superseded by {child['id']}", [res["request_id"]])
    cand["decision"] = {"outcome": "superseded", "reasons": [f"simplified into {child['id']}"], "gates": {}}
    _terminal(cand, "superseded", f"simplified into {child['id']}")
    return "done"


# --- difficulty --------------------------------------------------------------------------------
def _anchor_view(ctx: Context, target: str) -> str:
    names = ctx.cfg.band_names
    i = names.index(target)
    wanted = names[max(0, i - 1): i + 2]
    lines = []
    for band in wanted:
        lines.append(f"Band {band}:")
        for a in ctx.anchors.get(band, []):
            lines.append(f"  - {a['name']}: {a['gist']} Crux: {a['crux']}")
        if not ctx.anchors.get(band):
            lines.append("  (no anchors configured)")
    return "\n".join(lines)


def stage_difficulty(ctx: Context, cand: dict) -> str:
    """Independent calibration reports. Seats run as parallel calls; the ledger makes sure their
    combined reservations never exceed the budget, and finished seats are reused on resume."""
    from concurrent.futures import ThreadPoolExecutor

    prop = proposal_of(cand)
    solve = cand["artifacts"]["solve"]["report"]
    v, system = roles.prompt("calibrator")
    seats = list(range(1, int(ctx.cfg.data["review"]["calibrators"]) + 1))

    def seat_call(seat: int) -> dict:
        user = "\n\n".join(x for x in [
            f"Committee seat {seat}. Requested band: {cand['band_target']}",
            _band_brief(ctx.cfg, cand["band_target"]),
            "Anchors (well-known problems, for calibration only)\n" + _anchor_view(ctx, cand["band_target"]),
            "Statement\n---------\n" + prop["statement"],
            ("Setter's answer: " + prop["answer"]) if prop.get("answer", "").strip() else "",
            "Setter's solution\n-----------------\n" + prop["solution"],
            "Independent solver (statement only)\n-----------------------------------\n"
            + _dumps({k: solve[k] for k in ("solved", "answer", "route", "route_description", "key_step",
                                                "effort_note", "band_estimate", "confidence")}, indent=2)
            + "\n\nSolver's solution:\n" + (solve["solution"] or "(none)"),
            "Computational notes: " + "; ".join(cand["artifacts"]["static"]["assessment"]["notes"] or ["none"]),
            olympiad_scope(ctx.cfg),
        ] if x)
        return ctx.client.call(role="calibrator", prompt_version=v, system=system, user=user,
                               schema=roles.calibrator(ctx.cfg.band_names),
                               meta=_meta(cand, "difficulty", f"calibrator-{seat}"))

    workers = max(1, min(len(seats), int(ctx.cfg.data["budget"].get("parallel_calls", 1))))
    results: dict[int, dict] = {}
    errors: list[BaseException] = []
    with ThreadPoolExecutor(max_workers=workers) as pool:
        futures = {seat: pool.submit(seat_call, seat) for seat in seats}
        for seat, fut in futures.items():
            try:
                results[seat] = fut.result()
            except BaseException as e:          # collected so every seat finishes or fails cleanly
                errors.append(e)
    if errors:
        from .budget import BudgetExhausted
        raise next((e for e in errors if isinstance(e, BudgetExhausted)), errors[0])
    reports = [results[s]["output"] for s in seats]
    requests = [results[s]["request_id"] for s in seats]
    cand["artifacts"]["difficulty"] = {"reports": reports, "requests": requests}
    _record(cand, "difficulty", ", ".join(r["assessed_band"] for r in reports), requests)
    return "decide"


# --- decide and publish ------------------------------------------------------------------------
def stage_decide(ctx: Context, cand: dict) -> str:
    decision = gates.evaluate(cand, ctx.cfg)
    cand["decision"] = decision
    _record(cand, "decide", decision["outcome"])
    if decision["outcome"] in ("accepted", "accepted_lower_band"):
        return "publish"
    _terminal(cand, decision["outcome"], "; ".join(decision["reasons"]) or decision["outcome"])
    return "done"


def stage_publish(ctx: Context, cand: dict) -> str:
    from .publish import publish

    info = publish(ctx, cand)
    fault_point("after_publish_before_state")
    cand["published"] = info
    cand["status"] = "accepted"
    cand["stage"] = "done"
    cand["closed"] = now_iso()
    _record(cand, "publish", "already present" if not info["created"] else "written")
    return "done"


STAGE_FUNCS = {
    "develop": stage_develop, "static": stage_static, "verify": stage_verify, "solve": stage_solve,
    "originality": stage_originality, "prior_art": stage_prior_art, "ablation": stage_ablation,
    "revise": stage_revise,
    "difficulty": stage_difficulty, "decide": stage_decide, "publish": stage_publish,
}


def advance(ctx: Context, cand: dict) -> dict:
    """Run stages until the candidate is terminal. Exceptions leave it saved at its current stage."""
    while cand["status"] == "pending":
        stage = cand["stage"]
        ctx.log(f"  [{cand['id']}] {stage}")
        nxt = STAGE_FUNCS[stage](ctx, cand)
        if cand["status"] == "pending":
            cand["stage"] = nxt
        ctx.store.save_candidate(cand)
        ctx.checkpoint(f"{cand['id']} {stage}")
    return cand
