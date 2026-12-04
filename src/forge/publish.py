"""Write an accepted problem to problems/<difficulty>/<stable-id>/ and update the index.

Publishing is idempotent: the folder name is the stable candidate id, files are written to a
temporary sibling directory and moved into place in one rename, and the collection index is keyed
by id. Publishing the same candidate twice (for example after a crash between the write and the
state update) leaves exactly one folder and one index entry.
"""
from __future__ import annotations

import json
import os
import re
import shutil
from pathlib import Path

from .util import now_iso, sha256_text


def _clean_statement(text: str) -> str:
    return text.strip() + "\n"


def _opening(statement: str, n: int = 110) -> str:
    flat = re.sub(r"\s+", " ", statement).strip()
    return flat if len(flat) <= n else flat[:n].rsplit(" ", 1)[0] + " ..."


def _seed_section(ctx, cand: dict) -> list[str]:
    seed = cand["seed"]
    lines = []
    cards = [ctx.cards.get(cid) for cid in seed.get("card_ids", [])]
    cards = [c for c in cards if c]
    if cards:
        for c in cards:
            src = ", ".join(c.get("source_urls", [])) or "no link recorded"
            lines += [f"- Idea card `{c['card_id']}` ({c.get('idea_family', '')}), mined from "
                      f"{c.get('source_name') or 'a source solution'} ({c.get('solution_kind', 'solution')}; {src}).",
                      f"  - Move: {c['move']}",
                      f"  - It works because: {c['enabling_feature']}",
                      f"  - It fails when: {c['failure_condition']}"]
    if seed.get("object"):
        lines.append(f"- Exploration started from the object: {seed['object']}.")
    if not lines:
        lines.append("- The candidate was submitted directly for review; no seed was recorded.")
    return lines


def render_motivation(ctx, cand: dict, decision: dict) -> str:
    dev = cand["artifacts"]["develop"]
    prop = dev["proposal"]
    out = [f"# Motivation for {cand['id']}", "",
           "## Seed", "", *_seed_section(ctx, cand), "",
           "## What was inherited", "", prop.get("inherited", "").strip() or "Nothing recorded.", "",
           "## What changed mathematically", "", prop.get("changed", "").strip() or "Nothing recorded.", ""]
    if prop.get("interaction", "").strip():
        out += ["## How the ideas interact", "", prop["interaction"].strip(), ""]
    dropped = decision["gates"].get("editorial", {}).get("dropped_ingredient_claims") or []
    if dropped:
        out += ["Editorial review found that the proof does not need: " + ", ".join(dropped)
                + ". These are not claimed as ingredients.", ""]

    out += ["## Development history", "",
            "_Recorded during the workshop session, before review. Experiment output is quoted as produced._", ""]
    plan = dev.get("plan")
    if plan:
        out += [f"Question asked: {plan['question']}", "", f"Tempting claim at the outset: {plan['tempting_claim']}", ""]
    notes = dev.get("notes") or []
    if notes:
        out += ["Session notes:", "", *[f"- {n}" for n in notes], ""]
    exps = dev.get("experiments") or []
    if exps:
        out += ["Experiments run:", ""]
        for i, e in enumerate(exps):
            r = e["result"]
            status = "completed" if r["ok"] else "did not complete"
            excerpt = (r["stdout"] or "").strip().splitlines()[:12]
            out += [f"{i}. {e['purpose']} ({status})", "", "   ```", *[f"   {line}" for line in excerpt], "   ```", ""]
    failed = [f for f in prop.get("failed_conjectures", []) if f.get("evidence_verified") is not False]
    unverifiable = [f for f in prop.get("failed_conjectures", []) if f.get("evidence_verified") is False]
    if failed:
        out += ["Conjectures that failed along the way:", ""]
        for f in failed:
            how = (f"refuted by experiment {f['experiment_index']}" if f["refuted_by"] == "experiment"
                   else "refuted by reasoning during the session")
            out.append(f"- {f['claim']} ({how}: {f['counterexample']})")
        out.append("")
    if unverifiable:
        out += [f"{len(unverifiable)} claimed failed conjecture(s) cited an experiment that did not run and are omitted.", ""]
    if not plan and not notes and not exps:
        out += ["No development history was recorded for this candidate.", ""]

    out += ["## From the statement to the decisive move", "",
            "_Retrospective explanation written by reviewers after the problem existed. It is not a record "
            "of how the problem was found._", ""]
    reports = cand["artifacts"].get("difficulty", {}).get("reports", [])
    out += [f"Decisive observation: {prop.get('decisive_observation', '').strip()}", ""]
    for i, r in enumerate(reports, 1):
        out += [f"Reviewer {i} on how a contestant could find it: {r['how_a_contestant_finds_it'].strip()}", "",
                f"Reviewer {i}'s strongest objection to selection: {r['strongest_objection'].strip()}", ""]
    return "\n".join(out).rstrip() + "\n"


def build_metadata(ctx, cand: dict, decision: dict) -> dict:
    art = cand["artifacts"]
    prop = art["develop"]["proposal"]
    static = art["static"]
    gates = decision["gates"]
    cards = [ctx.cards.get(cid) for cid in cand["seed"].get("card_ids", [])]
    orig = art.get("originality", {}).get("report", {})
    return {
        "id": cand["id"],
        "fixture": bool(cand.get("fixture")),
        "subject": cand["subject"],
        "route": cand["route"],
        "difficulty": {
            "target": cand["band_target"],
            "assessed": decision["band_published"],
            "fills_requested_slot": decision["fills_requested_slot"],
            "evidence": gates["difficulty"].get("evidence", []),
            "calibrator_disagreement_bands": gates["difficulty"].get("disagreement_bands"),
            "confidence": gates["difficulty"].get("confidence"),
            "no_credit_factors": gates["difficulty"].get("no_credit_factors", []),
        },
        "provenance": [{"card_id": c["card_id"], "source": c.get("source_name", ""), "links": c.get("source_urls", []),
                        "solution_kind": c.get("solution_kind", ""), "solution_author": c.get("solution_author", "")}
                       for c in cards if c],
        "seed_object": cand["seed"].get("object", ""),
        "nearest_relatives": [{"id": n["neighbor_id"], "kind": n["kind"], "name": n.get("name", ""),
                               "links": n.get("urls", []), "statement_similarity": n["score"],
                               "proof_similarity": n["proof_score"]} for n in static["neighbors"][:6]],
        "originality": {
            "claim": _originality_claim(art),
            "search_scope": static["search_scope"],
            "online_search": _online_summary(art),
            "verdict": orig.get("verdict"),
            "comparisons": orig.get("comparisons", []),
            "recalled_relatives_unverified": orig.get("recalled_relatives", []),
            "notes": gates["originality"].get("notes", []),
        },
        "verification": {
            "status": "proof verified by a separate model verifier; human review pending",
            "verifier_verdict": art.get("verify", {}).get("report", {}).get("verdict"),
            "verifier_confidence": art.get("verify", {}).get("report", {}).get("confidence"),
            "computational_checks": {
                "symbolic": {k: static["symbolic"].get(k) for k in ("ran", "evaluated", "counterexample", "skipped")},
                "scripts": [{k: s.get(k) for k in ("origin", "ran", "cases_checked", "exhaustive", "counterexample")}
                            for s in static["scripts"] + [art.get("verify", {}).get("script_result", {})] if s],
            },
            "independent_solver": {k: art.get("solve", {}).get("report", {}).get(k)
                                   for k in ("solved", "route", "band_estimate")},
            "human_review": "pending",
        },
        "editorial": {"ablation_verdict": art.get("ablation", {}).get("report", {}).get("verdict"),
                      "notes": gates["editorial"].get("notes", [])},
        "patterns": {k: prop.get(k, "") for k in ("idea_family", "proof_pattern", "statement_form", "extremal_example")},
        "elegance_recorded_not_used": decision.get("elegance_recorded_not_used", []),
        "interest": {k: v for k, v in (art.get("triage") or {}).items() if k != "probe"} or None,
        "interest_gate_notes": gates.get("interest", {}).get("notes", []),
        "models": {"provider": ctx.client.provider.name,
                   "roles": {r: ctx.cfg.role_settings(r)["model"] for r in ("setter", "verifier", "solver", "originality", "searcher",
                                                                            "online_judge", "ablation", "calibrator")}},
        "requests": [rid for h in cand["history"] for rid in h.get("requests", [])],
        "parent": cand.get("parent", ""),
        "run_id": cand.get("run_id", ""),
        "batch_id": cand.get("batch_id", ""),
        "accepted": cand.get("accepted_at") or now_iso(),
    }


def _online_summary(art: dict) -> dict:
    pa = art.get("prior_art") or {}
    if not pa.get("enabled"):
        return {"performed": False}
    a = pa["assessment"]
    return {
        "performed": True, "checked_on": a["checked_on"], "searches_executed": a["searches_executed"],
        "queries": a["queries"], "results_seen": a["results_seen"], "pages_read": a["pages_read"],
        "verdict": pa["judgment"]["verdict"],
        # Links and relations only: text quoted from other sites is not published.
        "related_public_problems": [{"url": m["url"], "title": m["title"], "relation": m["relation"],
                                     "what_differs": m["what_differs"], "url_retrieved": m["url_retrieved"]}
                                    for m in a["matches"]],
    }


def _originality_claim(art: dict) -> str:
    pa = art.get("prior_art") or {}
    if pa.get("enabled"):
        a = pa["assessment"]
        return (f"no close match found in the searched corpus or in {a['searches_executed']} web searches "
                f"on {a['checked_on']}")
    return "no close match found in the searched corpus (no online search was run)"


def publish(ctx, cand: dict) -> dict:
    decision = cand["decision"]
    band = decision["band_published"]
    prop = cand["artifacts"]["develop"]["proposal"]
    cand.setdefault("accepted_at", now_iso())
    root: Path = ctx.collection.problems_dir
    final = root / band / cand["id"]
    statement = f"# Problem {cand['id']}\n\n{_clean_statement(prop['statement'])}"
    solution = [f"# Solution to {cand['id']}", ""]
    if prop.get("answer", "").strip():
        solution += [f"**Answer.** {prop['answer'].strip()}", ""]
    solution += [prop["solution"].strip(), ""]
    if prop.get("alternative_solution", "").strip():
        solution += ["## A second solution", "", prop["alternative_solution"].strip(), ""]
    files = {
        "statement.md": statement,
        "solution.md": "\n".join(solution),
        "motivation.md": render_motivation(ctx, cand, decision),
        "metadata.json": json.dumps(build_metadata(ctx, cand, decision), indent=2, ensure_ascii=False, sort_keys=True) + "\n",
    }
    created = False
    if not (final.exists() and all((final / name).exists() for name in files)):
        tmp = root / band / f".tmp-{cand['id']}"
        if tmp.exists():
            shutil.rmtree(tmp)
        tmp.mkdir(parents=True)
        for name, text in files.items():
            (tmp / name).write_text(text, encoding="utf-8")
        if final.exists():                 # partial folder from an interrupted publish
            shutil.rmtree(final)
        os.replace(tmp, final)
        created = True
    static = cand["artifacts"]["static"]
    entry = {
        "id": cand["id"], "band": band, "band_target": cand["band_target"], "subject": cand["subject"],
        "path": f"{band}/{cand['id']}", "accepted": cand["accepted_at"], "fixture": bool(cand.get("fixture")),
        "fills_requested_slot": decision["fills_requested_slot"], "batch_id": cand.get("batch_id", ""),
        "opening": _opening(prop["statement"]),
        "statement_fp": static["statement_fp"], "proof_fp": static["proof_fp"],
        "statement_sha256": sha256_text(prop["statement"]),
        "decisive_observation": prop.get("decisive_observation", ""),
        **{k: prop.get(k, "") for k in ("idea_family", "proof_pattern", "statement_form", "extremal_example")},
    }
    added = ctx.collection.add(entry)
    ctx.collection.write_browsable()
    return {"path": str(final.relative_to(root.parent)) if root.parent in final.parents else str(final),
            "band": band, "created": created, "index_entry_added": added}
