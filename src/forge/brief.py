"""What the setter is told before it starts, fixed once per candidate.

Three things the first live runs showed the setter needs and did not have:
  * the known problem each idea card was mined from, so it can stay away from it (blind to the
    source, it kept rebuilding the source problem);
  * what was already tried from the same seed, and how that ended;
  * how the calibration committee judged earlier proposals for the same band, because the
    setter's own difficulty ratings ran a full band too high.
The brief is computed when development starts and stored with the candidate, so a resumed
candidate sends exactly the same request again.
"""
from __future__ import annotations

import re

from .ideas import public_view


def _flat(text: str, n: int) -> str:
    text = re.sub(r"\s+", " ", text or "").strip()
    return text if len(text) <= n else text[:n].rsplit(" ", 1)[0] + " ..."


def _source_problem(ctx, card: dict) -> str:
    if card.get("source_gist", "").strip():
        return card["source_gist"].strip()
    rec = ctx.corpus.text(card["problem_id"])
    if rec and rec.get("statement"):
        return "Statement of the source problem: " + _flat(rec["statement"], 900)
    return "(the source problem's text is not available locally)"


def _outcome(cand: dict) -> str:
    decision = cand.get("decision") or {}
    reasons = decision.get("reasons") or []
    if cand["status"] == "pending":
        return "still under review"
    return f"{decision.get('outcome') or cand['status']}" + (f": {_flat(reasons[0], 220)}" if reasons else "")


def build_brief(ctx, cand: dict) -> dict:
    seed = cand["seed"]
    cards = []
    for cid in seed.get("card_ids", []):
        card = ctx.cards.get(cid)
        if card:
            cards.append({**public_view(card), "source_problem": _source_problem(ctx, card)})

    others = [c for c in ctx.store.candidates()
              if c["id"] != cand["id"] and bool(c.get("fixture")) == bool(cand.get("fixture"))]
    card_ids, obj = set(seed.get("card_ids", [])), seed.get("object")
    attempts = []
    for c in others:
        same_seed = bool(card_ids & set(c["seed"].get("card_ids", []))) or (obj and c["seed"].get("object") == obj)
        if not same_seed:
            continue
        prop = c.get("artifacts", {}).get("develop", {}).get("proposal")
        abandoned = c.get("artifacts", {}).get("develop", {}).get("abandoned")
        if prop:
            attempts.append({"statement": _flat(prop["statement"], 420), "outcome": _outcome(c)})
        elif abandoned:
            attempts.append({"statement": "(abandoned before a statement was reached)", "outcome": _flat(abandoned, 220)})

    calibration = []
    for c in others:
        reports = c.get("artifacts", {}).get("difficulty", {}).get("reports") or []
        prop = c.get("artifacts", {}).get("develop", {}).get("proposal")
        if not reports or not prop or c["band_target"] != cand["band_target"]:
            continue
        names = ctx.cfg.band_names
        assessed = min((r["assessed_band"] for r in reports), key=names.index)
        calibration.append({"problem": _flat(prop["statement"], 200), "setter_rated": prop.get("self_assessed_band", ""),
                            "committee_rated": assessed, "easiest_route": reports[0]["easiest_route_kind"],
                            "objection": _flat(reports[0]["strongest_objection"], 260)})
    return {"cards": cards, "earlier_attempts": attempts[-6:], "calibration": calibration[-5:]}
