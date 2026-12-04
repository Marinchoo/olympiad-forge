"""failed_attempts/: a readable record of every candidate that was not accepted.

    failed_attempts/INDEX.md                   counts by reason, then one row per attempt
    failed_attempts/<outcome>/<id>/statement.md  the problem as proposed
                                   solution.md   the proof as proposed (not an accepted proof)
                                   review.md     why it was not accepted, gate by gate, with what
                                                 each reviewer said and links to anything it matched
                                   attempt.json  the same facts for scripts

<outcome> is rejected, quarantined (unresolved; can be reopened) or abandoned (the setter gave up
before a statement). The directory is rebuilt from state/candidates every time, so it always
matches the state: a candidate that is reopened or later accepted disappears from it. Text quoted
from other sites is left out; matches are given by link.
"""
from __future__ import annotations

import json
import re
import shutil
from collections import Counter, defaultdict
from pathlib import Path

from .reopen import infer_stage
from .util import atomic_write_text, read_json

# Ordered: the first rule that matches any deciding reason names the category.
RULES = [
    ("shelved by the owner", ("shelved by the owner",)),
    ("repeat of an earlier attempt", ("duplicate of earlier candidate",)),
    ("copy of a problem in the local corpus", ("could translate its proof", "disguised copy", "after normalisation (p-",
                                               "matches a source problem after normalisation",
                                               "matches an earlier output after normalisation")),
    ("already public online", ("already public at", "public page contains this problem", "the statement quoted from")),
    ("sibling of a problem in the collection", ("sibling of",)),
    ("close variant of a known problem", ("close variant", "close match with a known problem", "recalls a known problem",
                                          "solver recognised the problem")),
    ("false claim", ("counterexample", "claim or proof to be wrong")),
    ("too easy for the requested band", ("routine shortcut", "below the requested")),
    ("outside the olympiad syllabus", ("outside the olympiad syllabus",)),
    ("routine after standard facts", ("routine once standard facts",)),
    ("not interesting enough", ("pooled interest", "rated it unremarkable", "recommended not selecting")),
    ("statement problem (contrived, forced or leaking)", ("contrived", "forced combination", "leaks a hint",
                                                          "simpler, more natural statement",
                                                          "no line where one idea changes")),
    ("proof not established", ("verifier found a gap", "proof step marked", " issue:", "proof has not been verified",
                               "suspects an error", "answers disagree", "check script reports")),
    ("reviews inconsistent or incomplete", ("ablation calls the statement clean but", "is not specific",
                                            "was not compared explicitly")),
    ("online search incomplete", ("online search", "could not be confirmed among the retrieved pages", "online judge")),
    ("technical failure", ("failed twice", "request outcome unknown")),
    ("shelved by the owner", ("shelved by the owner",)),
]


def categorize(cand: dict) -> str:
    if cand.get("artifacts", {}).get("develop", {}).get("abandoned"):
        return "abandoned by the setter"
    reasons = [r.lower() for r in (cand.get("decision") or {}).get("reasons") or []]
    for name, keys in RULES:
        if any(k in r for r in reasons for k in keys):
            return name
    return "other"


def is_failed_attempt(cand: dict) -> bool:
    if cand.get("status") not in ("rejected", "quarantined"):
        return False
    return (cand.get("decision") or {}).get("outcome") != "retired"       # retired problems live in problems/_retired


def outcome_dir(cand: dict) -> str:
    if cand.get("artifacts", {}).get("develop", {}).get("abandoned"):
        return "abandoned"
    return cand["status"]


def _flat(text: str, n: int) -> str:
    text = re.sub(r"\s+", " ", text or "").strip()
    return text if len(text) <= n else text[:n].rsplit(" ", 1)[0] + " ..."


def _stopped_at(cand: dict) -> str:
    stages = [h["stage"] for h in cand.get("history", []) if h["stage"] not in ("decide", "reopen")]
    return stages[-1] if stages else "develop"


def _committee_band(cand: dict, band_names: list[str]) -> str:
    reports = cand.get("artifacts", {}).get("difficulty", {}).get("reports") or []
    return min((r["assessed_band"] for r in reports), key=band_names.index) if reports else ""


def summary(cand: dict, cfg, cards, costs: dict[str, float]) -> dict:
    art = cand.get("artifacts", {})
    prop = art.get("develop", {}).get("proposal") or {}
    seed = cand.get("seed", {})
    seed_cards = [c for c in (cards.get(cid) for cid in seed.get("card_ids", [])) if c]
    return {
        "id": cand["id"], "outcome": outcome_dir(cand), "category": categorize(cand),
        "created": cand.get("created", ""), "closed": cand.get("closed", ""),
        "subject": cand.get("subject", ""), "route": cand.get("route", ""),
        "band_requested": cand.get("band_target", ""), "band_setter": prop.get("self_assessed_band", ""),
        "band_committee": _committee_band(cand, cfg.band_names),
        "stopped_at": _stopped_at(cand),
        "stages_run": [h["stage"] for h in cand.get("history", []) if h["stage"] not in ("decide", "reopen")],
        "reasons": (cand.get("decision") or {}).get("reasons") or [],
        "seed": {"object": seed.get("object", ""),
                 "cards": [{"card_id": c["card_id"], "idea_family": c.get("idea_family", ""),
                            "source": c.get("source_name", ""), "links": c.get("source_urls", [])} for c in seed_cards]},
        "idea_family": prop.get("idea_family", ""), "statement_form": prop.get("statement_form", ""),
        "opening": _flat(prop.get("statement", ""), 140),
        "cost_usd": round(costs.get(cand["id"], 0.0), 4),
        "reopen_stage": infer_stage(cand) if cand["status"] == "quarantined" else None,
        "parent": cand.get("parent", ""), "batch_id": cand.get("batch_id", ""), "fixture": bool(cand.get("fixture")),
    }


def _gate_lines(decision: dict) -> list[str]:
    out = []
    for name in ("correctness", "originality", "difficulty", "editorial", "interest"):
        gate = (decision.get("gates") or {}).get(name)
        if not gate:
            continue
        extra = f", assessed band {gate['assessed_band']}" if name == "difficulty" and gate.get("assessed_band") else ""
        out.append(f"- **{name}**: {gate['status']}{extra}")
        out += [f"  - {r}" for r in gate.get("reasons", [])]
        out += [f"  - note: {n}" for n in gate.get("notes", [])]
    return out or ["- No gate was evaluated (the attempt ended before review)."]


def _reviewer_sections(cand: dict) -> list[str]:
    art = cand.get("artifacts", {})
    out: list[str] = []
    static = art.get("static")
    names = {n["neighbor_id"]: n.get("name") or n["neighbor_id"] for n in (static or {}).get("neighbors", [])}
    links = {n["neighbor_id"]: n.get("urls", []) for n in (static or {}).get("neighbors", [])}
    if static:
        a = static.get("assessment", {})
        lines = []
        for c in a.get("counterexamples", []):
            lines.append(f"- Counterexample from {c['origin']}: `{c['detail']}`")
        for c in a.get("difficulty_caps", []):
            lines.append(f"- Shortcut found by computation: {c['reason']} (caps the problem at {c['band']})")
        for d in static.get("earlier_duplicates", []):
            lines.append(f"- Repeats earlier attempt `{d['candidate_id']}` ({d['status']}), similarity {d['score']}")
        for leak in static.get("statement_leaks", []):
            lines.append(f"- The statement contains {leak}")
        close = [n for n in static.get("neighbors", []) if n["score"] >= 0.5]
        for n in close:
            lines.append(f"- Normalised statement similarity {n['score']} with {n.get('name') or n['neighbor_id']}"
                         + (f" ({', '.join(n['urls'])})" if n.get("urls") else ""))
        if lines:
            out += ["### Free deterministic checks", "", *lines, ""]
    orig = art.get("originality", {}).get("report")
    if orig:
        out += ["### Originality against the local corpus", "", f"Verdict: **{orig['verdict']}**. {orig.get('summary', '')}", ""]
        for c in orig.get("comparisons", []):
            if c["relation"] == "unrelated":
                continue
            where = names.get(c["neighbor_id"], c["neighbor_id"])
            url = f" ({', '.join(links[c['neighbor_id']])})" if links.get(c["neighbor_id"]) else ""
            out.append(f"- {where}{url}: **{c['relation']}**" + (", a proof would translate" if c["translatable"] else "")
                       + f". {c['what_differs']}")
        for r in orig.get("recalled_relatives", []):
            out.append(f"- Recalled from memory, unverified (confidence {r['confidence']}): {r['name']}. {r['relation']}")
        out.append("")
    verify = art.get("verify")
    if verify:
        rep = verify["report"]
        out += ["### Proof verification", "", f"Verdict: **{rep['verdict']}** (confidence {rep.get('confidence')}). {rep.get('summary', '')}", ""]
        for lc in rep.get("line_checks", []):
            if lc["status"] != "ok":
                out.append(f"- [{lc['status']}] {lc['step']}: {lc['comment']}")
        for issue in rep.get("issues", []):
            out.append(f"- [{issue['severity']} issue] {issue['description']}")
        repair = verify.get("repair")
        if repair:
            out.append(f"- A repair pass was run ({'proof rewritten' if repair['repaired'] else 'the setter could not repair it: ' + repair.get('reason', '')}). "
                       + (repair.get("what_changed") or ""))
        script = verify.get("script_result") or {}
        if script.get("ran"):
            out.append(f"- Verifier's check script: {script.get('cases_checked')} cases, "
                       + (f"counterexample `{script['counterexample']}`" if script.get("counterexample") else "no counterexample"))
        out.append("")
    solve = art.get("solve", {}).get("report")
    if solve:
        out += ["### Independent solver (statement only)", "",
                f"- Solved: {solve['solved']}; route: {solve['route']}; its band estimate: {solve['band_estimate']}",
                f"- {solve.get('route_description', '')}"]
        if solve.get("recognized_source", "").strip():
            out.append(f"- Recognised: {solve['recognized_source']}")
        if solve.get("suspected_error_in_statement", "").strip():
            out.append(f"- Suspected error in the statement: {solve['suspected_error_in_statement']}")
        out.append("")
    pa = art.get("prior_art")
    if pa and pa.get("enabled"):
        a, j = pa["assessment"], pa["judgment"]
        out += ["### Online prior-art search", "",
                f"Verdict: **{j['verdict']}**; {a['searches_executed']} distinct searches, {a['pages_read']} pages read; "
                f"search judged {'adequate' if j['searched_adequately'] else 'inadequate'}. {j.get('summary', '')}", ""]
        if j.get("search_gaps"):
            out += [f"Gaps: {j['search_gaps']}", ""]
        for m in a.get("matches", []):
            if m["relation"] == "unrelated":
                continue
            flags = (", a proof would translate" if m["translatable"] else "") \
                + ("" if m["url_retrieved"] else ", source not among the retrieved pages")
            out.append(f"- [{m.get('title') or m['url']}]({m['url']}): **{m['relation']}**{flags}. {m['what_differs']}")
        for p in a.get("page_similarity", [])[:3]:
            if p["similarity"] >= 0.5:
                out.append(f"- Fetched page text similarity {p['similarity']}: {p['url']}")
        if a.get("queries"):
            out += ["", "Queries run:", *[f"- `{q}`" for q in a["queries"]]]
        out.append("")
    abl = art.get("ablation", {}).get("report")
    if abl:
        out += ["### Ablation (ingredients and hypotheses)", "", f"Verdict: **{abl['verdict']}**. {abl.get('summary', '')}", ""]
        for t in abl.get("ingredient_tests", []):
            if t["proof_survives_without_it"]:
                out.append(f"- Ingredient not needed: {t['ingredient']}. {t['explanation']}")
        for h in abl.get("hypothesis_tests", []):
            if not h["needed"]:
                out.append(f"- Not needed ({h['kind']}): {h['item']}. {h['what_happens_if_removed']}")
        for x in abl.get("artificial_difficulty", []):
            out.append(f"- Artificial difficulty: {x}")
        if abl.get("simplified_statement", "").strip():
            out += ["", "Simpler statement proposed by the editor:", "", abl["simplified_statement"].strip()]
        out.append("")
    reports = art.get("difficulty", {}).get("reports") or []
    if reports:
        out += ["### Difficulty calibration", ""]
        for i, r in enumerate(reports, 1):
            out += [f"- Calibrator {i}: **{r['assessed_band']}** (confidence {r['confidence']}), easiest route "
                    f"{r['easiest_route_kind']}, recommendation: {r['select_recommendation']}.",
                    f"  - Decisive observation: {r['decisive_observation']}",
                    f"  - Strongest objection: {r['strongest_objection']}"]
        out.append("")
    return out


def render_review(cand: dict, info: dict) -> str:
    decision = cand.get("decision") or {}
    dev = cand.get("artifacts", {}).get("develop", {})
    lines = [f"# Why {cand['id']} was not accepted", "",
             f"- **Outcome:** {info['outcome']}" + (" (unresolved, not a final rejection)" if info["outcome"] == "quarantined" else ""),
             f"- **Reason category:** {info['category']}",
             f"- **Stopped at stage:** {info['stopped_at']} (stages run: {', '.join(info['stages_run']) or 'none'})",
             f"- **Type:** {info['subject']}, route {info['route']}"
             + (f"; idea family: {info['idea_family']}" if info["idea_family"] else "")
             + (f"; form: {info['statement_form']}" if info["statement_form"] else ""),
             f"- **Difficulty:** requested {info['band_requested']}"
             + (f", setter's own rating {info['band_setter']}" if info["band_setter"] else "")
             + (f", committee rating {info['band_committee']}" if info["band_committee"] else ", not calibrated"),
             f"- **Cost of this attempt:** ${info['cost_usd']:.2f}"]
    seed = info["seed"]
    if seed["object"]:
        lines.append(f"- **Seed:** exploration of \"{seed['object']}\"")
    for c in seed["cards"]:
        lines.append(f"- **Seed card** `{c['card_id']}` ({c['idea_family']}), mined from {c['source'] or 'a source solution'}"
                     + (f": {', '.join(c['links'])}" if c["links"] else ""))
    if info["parent"]:
        lines.append(f"- Simplified from `{info['parent']}` after editorial review")
    lines += ["", "## Deciding reasons", ""]
    if dev.get("abandoned"):
        lines.append(f"- The setter abandoned the direction before proposing a statement: {dev['abandoned']}")
    lines += [f"- {r}" for r in info["reasons"]] or ([] if dev.get("abandoned") else ["- (none recorded)"])
    lines += ["", "## Gate by gate", "", *_gate_lines(decision), "", "## What the reviewers found", ""]
    sections = _reviewer_sections(cand)
    lines += sections or ["No review stage was reached.", ""]
    if info["outcome"] == "quarantined":
        stage = info["reopen_stage"]
        lines += ["## Reopening", "",
                  (f"This attempt is unresolved. `forge reopen {cand['id']}` restarts it at stage `{stage}`."
                   if stage else
                   f"This attempt is unresolved. `forge reopen {cand['id']} --stage <stage>` restarts it at a stage you choose."),
                  ""]
    plan = dev.get("plan")
    if plan:
        lines += ["## What the setter was trying", "", f"Question: {plan['question']}", "",
                  f"Tempting claim: {plan['tempting_claim']}", ""]
    return "\n".join(lines).rstrip() + "\n"


def _statement_md(cand: dict, prop: dict, info: dict) -> str:
    return (f"# Attempt {cand['id']} (not accepted: {info['category']})\n\n" + prop["statement"].strip() + "\n")


def _solution_md(cand: dict, prop: dict, info: dict) -> str:
    out = [f"# Proposed solution of {cand['id']}", "",
           f"_This attempt was not accepted ({info['outcome']}: {info['category']}). The proof below is the setter's "
           "write-up as it stood; see review.md for what the reviewers made of it._", ""]
    if prop.get("answer", "").strip():
        out += [f"**Answer.** {prop['answer'].strip()}", ""]
    out += [prop.get("solution", "").strip(), ""]
    if prop.get("alternative_solution", "").strip():
        out += ["## A second solution", "", prop["alternative_solution"].strip(), ""]
    return "\n".join(out)


def _costs(responses_dir: Path) -> dict[str, float]:
    costs: dict[str, float] = defaultdict(float)
    if Path(responses_dir).exists():
        for path in Path(responses_dir).glob("rq-*.json"):
            rec = read_json(path) or {}
            costs[rec.get("candidate_id", "")] += float(rec.get("cost_usd", 0.0))
    return costs


def render_index(infos: list[dict]) -> str:
    lines = ["# Failed attempts", "",
             f"{len(infos)} candidate(s) that did not enter the collection. Rebuilt from `state/candidates` after every run "
             "(`forge failures` rebuilds it by hand). Each row links to the review that explains the outcome.", "",
             "- **rejected**: a gate failed; final.",
             "- **quarantined**: unresolved (a review was incomplete or inconsistent); can be reopened with `forge reopen`.",
             "- **abandoned**: the setter gave up before proposing a statement.",
             "", "Sketches that ideation sessions dropped before full review are listed in [SKETCHES.md](SKETCHES.md).", ""]
    if not infos:
        return "\n".join(lines + ["Nothing here yet.", ""])
    by_cat = Counter(i["category"] for i in infos)
    lines += ["## By reason", "", "| Reason | Attempts | Cost | Which |", "|---|---|---|---|"]
    for cat, n in by_cat.most_common():
        group = [i for i in infos if i["category"] == cat]
        lines.append(f"| {cat} | {n} | ${sum(i['cost_usd'] for i in group):.2f} | "
                     + ", ".join(f"[{i['id']}]({i['outcome']}/{i['id']}/review.md)" for i in group) + " |")
    by_type = Counter((i["subject"], i["route"]) for i in infos)
    lines += ["", "## By type", "", "| Subject | Route | Attempts | Reasons |", "|---|---|---|---|"]
    for (subject, route), n in sorted(by_type.items()):
        cats = Counter(i["category"] for i in infos if (i["subject"], i["route"]) == (subject, route))
        lines.append(f"| {subject} | {route} | {n} | " + "; ".join(f"{c} x{k}" for c, k in cats.most_common()) + " |")
    lines += ["", "## All attempts", "",
              "| Attempt | Date | Type | Outcome | Reason | Stopped at | Bands (asked / setter / committee) | Cost | Problem |",
              "|---|---|---|---|---|---|---|---|---|"]
    for i in sorted(infos, key=lambda x: (x["created"], x["id"])):
        bands = " / ".join(x or "-" for x in (i["band_requested"], i["band_setter"], i["band_committee"]))
        opening = i["opening"].replace("|", "\\|") or "(no statement)"
        lines.append(f"| [{i['id']}]({i['outcome']}/{i['id']}/review.md) | {i['created'][:10]} | {i['subject']}, {i['route']} | "
                     f"{i['outcome']} | {i['category']} | {i['stopped_at']} | {bands} | ${i['cost_usd']:.2f} | {opening} |")
    return "\n".join(lines) + "\n"


def render_sketches(sessions: list[dict]) -> str:
    """Every sketch an ideation session proposed and did not send to full review, with the reason."""
    lines = ["# Sketches from ideation sessions", "",
             "Each session proposes many rough sketches; triage keeps a few for full review. This page lists every "
             "session and what happened to each sketch. Interest is the judges' pooled 1-10 score.", ""]
    if not sessions:
        return "\n".join(lines + ["No sessions yet.", ""])
    counts = Counter(d["step"] for s in sessions for d in s.get("dropped", []))
    lines += ["Dropped at: " + ", ".join(f"{k} x{v}" for k, v in counts.most_common()), ""] if counts else []
    for sess in sorted(sessions, key=lambda x: x.get("created", ""), reverse=True):
        seed = sess.get("seed", {})
        lines += [f"## Session {sess['id']} ({sess.get('created', '')[:10]})", "",
                  f"{sess['subject']}, {sess['route']}, band {sess['band']}, status {sess['status']}"
                  + (f"; seed object: {seed['object']}" if seed.get("object") else "")
                  + f"; {len(sess.get('sketches', []))} sketches, sent to review: {', '.join(sess.get('selected', [])) or 'none'}"
                  + (f" -> {', '.join(sess.get('candidates', []))}" if sess.get("candidates") else ""), "",
                  "| Sketch | Interest | Band | Outcome | Statement |", "|---|---|---|---|---|"]
        dropped = {d["sketch_id"]: d for d in sess.get("dropped", [])}
        for sk in sess.get("sketches", []):
            tri = sk.get("triage") or {}
            d = dropped.get(sk["sketch_id"])
            outcome = (f"dropped at {d['step']}: {d['reason']}" if d else
                       "sent to full review" if sk["sketch_id"] in sess.get("selected", []) else "pending")
            text = _flat(sk.get("statement", ""), 220).replace("|", "\\|")
            lines.append(f"| {sk['sketch_id']} | {tri.get('interest', '-')} | {tri.get('band', '-')} | "
                         f"{_flat(outcome, 200).replace('|', '/')} | {text} |")
        lines.append("")
    return "\n".join(lines)


def sync(cfg, store, cards, out_dir: Path | None = None) -> dict:
    """Rebuild failed_attempts/ from state. Returns {"attempts": n, "by_category": {...}}."""
    root = Path(out_dir) if out_dir else cfg.root / cfg.data["paths"].get("failed", "failed_attempts")
    costs = _costs(store.responses_dir)
    wanted: dict[Path, dict[str, str]] = {}
    infos = []
    for cand in store.candidates():
        if not is_failed_attempt(cand):
            continue
        info = summary(cand, cfg, cards, costs)
        infos.append(info)
        prop = cand.get("artifacts", {}).get("develop", {}).get("proposal")
        files = {"review.md": render_review(cand, info),
                 "attempt.json": json.dumps(info, indent=2, ensure_ascii=False, sort_keys=True) + "\n"}
        if prop and prop.get("statement", "").strip():
            files["statement.md"] = _statement_md(cand, prop, info)
            files["solution.md"] = _solution_md(cand, prop, info)
        wanted[root / info["outcome"] / cand["id"]] = files
    # Remove folders that no longer correspond to a failed attempt (reopened, accepted, moved).
    for group in ("rejected", "quarantined", "abandoned"):
        gdir = root / group
        if gdir.exists():
            for child in gdir.iterdir():
                if child.is_dir() and child not in wanted:
                    shutil.rmtree(child)
            if not any(gdir.iterdir()):
                gdir.rmdir()
    for folder, files in wanted.items():
        folder.mkdir(parents=True, exist_ok=True)
        for name, text in files.items():
            path = folder / name
            if not path.exists() or path.read_text(encoding="utf-8") != text:
                atomic_write_text(path, text)
        for stale in folder.iterdir():
            if stale.name not in files:
                stale.unlink()
    sessions = store.sessions.all()
    if sessions:
        root.mkdir(parents=True, exist_ok=True)
        text = render_sketches(sessions)
        if not (root / "SKETCHES.md").exists() or (root / "SKETCHES.md").read_text(encoding="utf-8") != text:
            atomic_write_text(root / "SKETCHES.md", text)
    if infos or root.exists():
        index = render_index(infos)
        if not (root / "INDEX.md").exists() or (root / "INDEX.md").read_text(encoding="utf-8") != index:
            atomic_write_text(root / "INDEX.md", index)
    return {"attempts": len(infos), "by_category": dict(Counter(i["category"] for i in infos)), "path": str(root)}
