"""Acceptance gates.

Correctness, originality and difficulty are separate gates, with an editorial gate for forced
combinations, contrived statements and siblings. Each gate returns pass, reject, or quarantine
(unresolved or not yet reviewed). One failed gate decides the outcome; nothing, including the
recorded elegance score, can compensate for it. The function is pure: it reads stage artifacts and
configuration and nothing else, and never looks at candidate or fixture identifiers.
"""
from __future__ import annotations

import re
import statistics

PASS, REJECT, QUARANTINE = "pass", "reject", "quarantine"
CHEAP_ROUTES = {"direct_computation", "standard_theorem", "brute_force_or_casework", "known_trick"}
_SEVERITY = {PASS: 0, QUARANTINE: 1, REJECT: 2}


def _gate() -> dict:
    return {"status": PASS, "reasons": [], "notes": []}


def _raise(g: dict, status: str, reason: str) -> None:
    g["reasons"].append(reason)
    if _SEVERITY[status] > _SEVERITY[g["status"]]:
        g["status"] = status


def _nwords(s: str) -> int:
    return len(re.findall(r"[A-Za-z0-9\\$]+", s or ""))


def review_is_specific(report: dict) -> list[str]:
    """A calibration report must name the decisive observation, a route to it, and an objection."""
    missing = []
    if _nwords(report.get("decisive_observation", "")) < 6:
        missing.append("decisive observation not named")
    if _nwords(report.get("how_a_contestant_finds_it", "")) < 10:
        missing.append("no account of how a contestant could find it")
    if _nwords(report.get("strongest_objection", "")) < 6:
        missing.append("no strongest objection")
    if not report.get("anchor_comparisons"):
        missing.append("no comparison with anchors")
    return missing


def correctness_gate(art: dict) -> dict:
    g = _gate()
    static = art.get("static", {})
    for c in static.get("assessment", {}).get("counterexamples", []):
        _raise(g, REJECT, f"counterexample from {c['origin']}: {c['detail']}")
    if g["status"] == REJECT:
        return g
    verify = art.get("verify")
    if not verify:
        _raise(g, QUARANTINE, "proof has not been verified")
        return g
    rep = verify["report"]
    script = verify.get("script_result", {})
    if rep["verdict"] == "false":
        _raise(g, REJECT, "verifier found the claim or proof to be wrong: " + rep.get("summary", ""))
    elif rep["verdict"] == "gap":
        _raise(g, QUARANTINE, "verifier found a gap: " + rep.get("summary", ""))
    for lc in rep.get("line_checks", []):
        if lc["status"] == "error":
            _raise(g, REJECT if rep["verdict"] == "false" else QUARANTINE,
                   f"proof step marked as error: {lc['step'][:120]}")
        elif lc["status"] == "gap":
            _raise(g, QUARANTINE, f"proof step marked as gap: {lc['step'][:120]}")
    for issue in rep.get("issues", []):
        if issue["severity"] in ("fatal", "major"):
            _raise(g, QUARANTINE, f"{issue['severity']} issue: {issue['description'][:200]}")
    if script.get("ran") and script.get("counterexample"):
        # A verifier-written script can itself be wrong, so this is unresolved rather than final,
        # unless the verifier also judged the claim false.
        _raise(g, REJECT if rep["verdict"] == "false" else QUARANTINE,
               f"verifier check script reports a counterexample: {script['counterexample']}")
    if rep.get("formalization_faithful") == "no":
        g["notes"].append("the formal shadow does not match the prose statement; computational checks say nothing about it")
    solve = art.get("solve")
    if solve and solve["report"].get("suspected_error_in_statement", "").strip():
        _raise(g, QUARANTINE, "independent solver suspects an error in the statement: "
               + solve["report"]["suspected_error_in_statement"][:200])
    for rep_c in art.get("difficulty", {}).get("reports", []):
        if rep_c.get("answers_agree") == "no":
            _raise(g, QUARANTINE, "setter's and solver's answers disagree")
    if g["status"] == PASS:
        g["notes"].append("proof verified line by line by a separate verifier; searches found no counterexample "
                          "(a search is not a proof)")
    return g


def originality_gate(art: dict, review_cfg: dict) -> dict:
    g = _gate()
    static = art.get("static", {})
    hard = review_cfg["hard_similarity"]
    close = review_cfg["close_similarity"]
    neighbors = static.get("neighbors", [])
    for n in neighbors:
        if n["score"] >= hard:
            what = "an earlier output" if n["kind"] != "corpus" else "a source problem"
            _raise(g, REJECT, f"statement matches {what} after normalisation "
                              f"({n['neighbor_id']} {n.get('name', '')}, similarity {n['score']})")
    oeis = static.get("oeis") or {}
    if oeis.get("known_enumeration"):
        hit = oeis["hits"][0]
        where = ", ".join(hit.get("entry", {}).get("urls", [])[:2]) or hit["url"]
        _raise(g, REJECT, f"the answer values {oeis['terms'][:8]} are OEIS {hit['anum']} ({hit['name'][:120]}); "
                          f"the question has been asked before: {where}")
    for d in static.get("earlier_duplicates", []):
        _raise(g, REJECT, f"duplicate of earlier candidate {d['candidate_id']} ({d['status']}), similarity {d['score']}")
    if g["status"] == REJECT:
        return g
    orig = art.get("originality")
    if not orig:
        _raise(g, QUARANTINE, "originality has not been reviewed")
        return g
    rep = orig["report"]
    compared = {c["neighbor_id"]: c for c in rep.get("comparisons", [])}
    for hit in oeis.get("hits", []):
        if hit["anum"] not in compared:
            _raise(g, QUARANTINE, f"OEIS {hit['anum']} matches the answer values and was not compared explicitly")
        elif compared[hit["anum"]]["translatable"] or compared[hit["anum"]]["relation"] in ("disguised_copy", "close_variant"):
            _raise(g, REJECT, f"OEIS {hit['anum']} ({hit['name'][:100]}) describes the same quantity: "
                              f"{compared[hit['anum']]['what_differs'][:160]}")
    for n in neighbors:
        must = n["score"] >= close or n.get("seed_source")
        if must and n.get("text_available") and n["neighbor_id"] not in compared:
            what = "the source problem of its idea card" if n.get("seed_source") else "close neighbour"
            _raise(g, QUARANTINE, f"{what} {n['neighbor_id']} was not compared explicitly")
    strict = bool(review_cfg.get("strict_originality", True))
    for c in rep.get("comparisons", []):
        if c["translatable"] or c["relation"] == "disguised_copy":
            _raise(g, REJECT, f"a solver who knows {c['neighbor_id']} could translate its proof: {c['what_differs'][:160]}")
        elif c["relation"] == "close_variant" and strict:
            _raise(g, REJECT, f"close variant of {c['neighbor_id']} (originals only): {c['what_differs'][:160]}")
        elif c["relation"] == "close_variant" and _nwords(c.get("independent_step", "")) < 4:
            _raise(g, REJECT, f"close variant of {c['neighbor_id']} with no independently discoverable step named")
    if rep["verdict"] == "disguised_copy":
        _raise(g, REJECT, "originality reviewer: disguised copy. " + rep.get("summary", "")[:200])
    elif rep["verdict"] == "close_match" and strict:
        _raise(g, REJECT, "originality reviewer: close match with a known problem (originals only). " + rep.get("summary", "")[:200])
    for r in rep.get("recalled_relatives", []):
        if r["translatable"] and r["confidence"] >= 0.6:
            _raise(g, REJECT, f"reviewer recalls a known problem whose proof translates: {r['name']}")
        elif r["translatable"] or r["confidence"] >= 0.6:
            g["notes"].append(f"possible relative recalled by the reviewer (unverified): {r['name']} - {r['relation']}")
    solve = art.get("solve")
    if solve and solve["report"].get("recognized_source", "").strip():
        _raise(g, QUARANTINE, "independent solver recognised the problem: " + solve["report"]["recognized_source"][:160])
    online_gate(art, review_cfg, g, strict)
    if g["status"] == PASS:
        g["notes"].append("no close match found in the searched corpus")
    return g


def online_gate(art: dict, review_cfg: dict, g: dict, strict: bool) -> None:
    """Prior art found on the public web. Adds to the originality gate `g`."""
    cfg = review_cfg.get("online", {})
    if not cfg.get("enabled", True):
        g["notes"].append("online prior-art search is disabled; originality was checked against the local corpus only")
        return
    pa = art.get("prior_art")
    if not pa or not pa.get("enabled", True):
        _raise(g, QUARANTINE, "online prior-art search has not been run")
        return
    a, j = pa["assessment"], pa["judgment"]
    hard = review_cfg["hard_similarity"]
    for page in a["page_similarity"]:
        if page["similarity"] >= hard:
            _raise(g, REJECT, f"a public page contains this problem after normalisation: {page['url']} "
                              f"(similarity {page['similarity']})")
    for m in a["matches"]:
        where = f"{m['url']} ({m['title'][:80]})" if m.get("title") else m["url"]
        close = m["relation"] in ("same_problem", "disguised_copy") or m["translatable"] \
            or (m["relation"] == "close_variant" and strict)
        if m["quote_similarity"] >= hard:
            _raise(g, REJECT, f"the statement quoted from {where} matches after normalisation "
                              f"(similarity {m['quote_similarity']})")
        elif close and m["url_retrieved"]:
            kind = "a close variant is" if m["relation"] == "close_variant" and not m["translatable"] else "the problem is"
            _raise(g, REJECT, f"{kind} already public at {where}: {m['what_differs'][:160]}")
        elif close:
            # The judge names a source the tools never retrieved: possibly real, possibly invented.
            _raise(g, QUARANTINE, f"reported public source could not be confirmed among the retrieved pages: {where}")
        elif m["relation"] == "close_variant":
            g["notes"].append(f"close public variant with an independent step (allowed, not strict): {where}")
    if j["verdict"] == "already_public" and g["status"] != REJECT:
        _raise(g, QUARANTINE, "online judge says the problem is already public but names no confirmed page")
    elif j["verdict"] == "close_variant_exists" and strict and g["status"] == PASS:
        _raise(g, QUARANTINE, "online judge reports a close public variant but names no confirmed page")
    if a["searches_executed"] < int(cfg.get("min_searches", 3)):
        _raise(g, QUARANTINE, f"online search incomplete: {a['searches_executed']} search(es) ran, "
                              f"at least {cfg.get('min_searches', 3)} are required")
    if not j["searched_adequately"]:
        _raise(g, QUARANTINE, "online search judged inadequate: " + (j.get("search_gaps") or "no detail given")[:200])
    if a.get("tool_errors"):
        g["notes"].append("web tool errors during the search: " + ", ".join(sorted(set(a["tool_errors"])))[:200])
    if g["status"] == PASS:
        g["notes"].append(f"no close match found in {a['searches_executed']} web searches on {a['checked_on']} "
                          f"({a['pages_read']} pages read)")


def difficulty_gate(art: dict, band_names: list[str], target: str) -> dict:
    g = _gate()
    rank = {b: i for i, b in enumerate(band_names)}
    evidence = []
    for cap in art.get("static", {}).get("assessment", {}).get("difficulty_caps", []):
        evidence.append({"band": cap["band"], "source": "computational shortcut", "detail": cap["reason"]})
        if rank[cap["band"]] < rank[target]:
            # A deterministic shortcut settles the question for the requested slot at no cost.
            _raise(g, REJECT, f"routine shortcut defeats the {target} label: {cap['reason']}")
    reports = art.get("difficulty", {}).get("reports", [])
    solver = art.get("solve", {}).get("report")
    valid = []
    for i, rep in enumerate(reports):
        missing = review_is_specific(rep)
        if missing:
            _raise(g, QUARANTINE, f"calibration report {i + 1} is not specific: " + "; ".join(missing))
            continue
        valid.append(rep)
        evidence.append({"band": rep["assessed_band"], "source": f"calibrator {i + 1}",
                         "detail": rep["easiest_sound_route"][:200], "confidence": rep["confidence"]})
        if solver and solver.get("solved") and rep.get("solver_solution_sound") == "yes" \
                and solver.get("route") in CHEAP_ROUTES \
                and not any(e["source"].startswith("independent solver") for e in evidence):
            evidence.append({"band": solver["band_estimate"], "source": "independent solver (judged sound)",
                             "detail": f"{solver['route']}: {solver['route_description'][:160]}"})
    if not reports and not evidence:
        _raise(g, QUARANTINE, "difficulty has not been calibrated")
    assessed = None
    if evidence:
        assessed = min((e["band"] for e in evidence), key=lambda b: rank[b])
    g["assessed_band"] = assessed
    g["evidence"] = evidence
    if valid:
        ranks = [rank[r["assessed_band"]] for r in valid]
        g["disagreement_bands"] = max(ranks) - min(ranks)
        g["confidence"] = min(r["confidence"] for r in valid)
        g["no_credit_factors"] = sorted({f for r in valid for f in r.get("no_credit_factors", [])})
    g["meets_target"] = assessed is not None and rank[assessed] >= rank[target]
    if assessed is not None and not g["meets_target"]:
        g["reasons"].append(f"easiest credible route puts the problem at {assessed}, below the requested {target}")
    return g


def editorial_gate(art: dict, route: str) -> dict:
    g = _gate()
    static = art.get("static", {})
    for leak in static.get("statement_leaks", []):
        _raise(g, REJECT, f"statement leaks a hint or source: {leak}")
    orig = art.get("originality", {}).get("report")
    if orig and orig.get("same_discovery"):
        _raise(g, REJECT, f"sibling of {orig.get('sibling_of_output') or 'an earlier output'}: the same discovery solves both")
    abl = art.get("ablation", {}).get("report")
    if not abl:
        if g["status"] == PASS:
            _raise(g, QUARANTINE, "ingredient and hypothesis ablation has not been run")
        return g
    dropped = [t["ingredient"] for t in abl.get("ingredient_tests", []) if t["proof_survives_without_it"]]
    g["dropped_ingredient_claims"] = dropped
    if abl.get("independent_exercises_joined"):
        _raise(g, REJECT, "forced combination: independent exercises joined together")
    advertised = len(abl.get("ingredient_tests", []))
    if route == "combination" and advertised - len(dropped) >= 2 and not abl.get("interaction_line", "").strip():
        _raise(g, REJECT, "combination with no line where one idea changes what the other can do")
    if dropped:
        g["notes"].append("ingredient claims dropped because the proof survives without them: " + ", ".join(dropped))
    if abl["verdict"] == "contrived":
        _raise(g, REJECT, "contrived statement: " + abl.get("summary", "")[:200])
    elif abl["verdict"] == "simplify" or abl.get("simplification_available"):
        _raise(g, QUARANTINE, "a simpler, more natural statement exists and has not been adopted")
    # "Clean" contradicts an unneeded hypothesis, constant or story element. It does not contradict a
    # definition or restatement that changes nothing mathematically but helps the reader: in the
    # second live run a clarifying "in other words" sentence held back an otherwise accepted problem.
    tests = abl.get("hypothesis_tests", [])
    unneeded = [h["item"] for h in tests if not h["needed"] and h["kind"] != "definition"]
    clarifications = [h["item"] for h in tests if not h["needed"] and h["kind"] == "definition"]
    if unneeded and abl["verdict"] == "clean":
        _raise(g, QUARANTINE, "ablation calls the statement clean but lists unneeded elements: " + "; ".join(unneeded)[:200])
    if clarifications:
        g["notes"].append("wording the editor found mathematically redundant but kept as clarification: "
                          + "; ".join(clarifications)[:300])
    if abl.get("artificial_difficulty"):
        g["notes"].append("artificial difficulty noted (no credit given): " + "; ".join(abl["artificial_difficulty"])[:300])
    return g


def interest_gate(art: dict, ideation_cfg: dict) -> dict:
    """Interest is its own gate for problems born in an ideation session: elegance, difficulty and
    correctness are separate questions, and none of them can stand in for another.

    Problems submitted for review directly (controls, human submissions) were not triaged; for
    them the gate only records what the calibrators said."""
    g = _gate()
    tri = art.get("triage")
    reports = art.get("difficulty", {}).get("reports") or []
    elegance = [float(r["elegance"]) for r in reports if r.get("elegance") is not None]
    # The owner's standard: within the high-school syllabus, and not routine after standard facts.
    # Reports written before these questions existed simply lack the fields.
    beyond = [r["out_of_syllabus"] for r in reports if r.get("out_of_syllabus", "").strip()]
    routine = [r.get("after_standard_facts", "") for r in reports if r.get("routine_after_standard_facts")]
    if reports and beyond and len(beyond) * 2 >= len(reports):
        _raise(g, REJECT, "the natural solution needs theory outside the olympiad syllabus: " + "; ".join(beyond)[:240])
    if reports and routine and len(routine) * 2 > len(reports):
        _raise(g, REJECT, "routine once standard facts are applied: " + "; ".join(routine)[:240])
    if not tri:
        g["notes"].append("not triaged (submitted directly); calibrators' elegance "
                          + (f"{statistics.mean(elegance):.1f}/5" if elegance else "not recorded"))
        return g
    g["notes"].append(f"triage: pooled interest {tri.get('interest')}/10 from {tri.get('judges')} judges, "
                      f"spread {tri.get('interest_spread')}, picked by {tri.get('picks')}")
    if tri.get("interest") is not None and float(tri["interest"]) < float(ideation_cfg["min_interest"]):
        _raise(g, REJECT, f"pooled interest {tri['interest']} below {ideation_cfg['min_interest']}")
    if elegance and statistics.mean(elegance) < float(ideation_cfg["min_elegance"]):
        _raise(g, REJECT, f"calibrators rated it unremarkable: mean elegance {statistics.mean(elegance):.1f}/5 "
                          f"below {ideation_cfg['min_elegance']}")
    if reports and all(r.get("select_recommendation") == "do_not_select" for r in reports):
        _raise(g, REJECT, "every calibrator recommended not selecting it: "
                          + " | ".join(r.get("strongest_objection", "")[:160] for r in reports))
    return g


def evaluate(cand: dict, cfg) -> dict:
    art = cand["artifacts"]
    review_cfg = cfg.data["review"]
    target = cand["band_target"]
    gates = {
        "correctness": correctness_gate(art),
        "originality": originality_gate(art, review_cfg),
        "difficulty": difficulty_gate(art, cfg.band_names, target),
        "editorial": editorial_gate(art, cand.get("route", "")),
        "interest": interest_gate(art, cfg.data["ideation"]),
    }
    statuses = [gates[k]["status"] for k in ("correctness", "originality", "editorial", "interest")] \
        + [gates["difficulty"]["status"]]
    diff = gates["difficulty"]
    # Report the reasons that decided the outcome: the rejecting gates if any gate rejected,
    # otherwise the unresolved ones. (A candidate stopped early by a free check has reviews that
    # simply never ran; listing those would bury the real reason.)
    deciding = REJECT if REJECT in statuses else QUARANTINE if QUARANTINE in statuses else PASS
    reasons = [f"{name}: {r}" for name, gate in gates.items() if gate["status"] == deciding for r in gate["reasons"]]
    if deciding == PASS:
        reasons = [f"difficulty: {r}" for r in diff["reasons"]]
    if REJECT in statuses:
        outcome, band = "rejected", None
    elif QUARANTINE in statuses:
        outcome, band = "quarantined", None
    elif diff["meets_target"]:
        outcome, band = "accepted", diff["assessed_band"]
    elif review_cfg.get("allow_lower_band_accept", True) and diff["assessed_band"] is not None:
        outcome, band = "accepted_lower_band", diff["assessed_band"]
    else:
        outcome, band = "rejected", None
    elegance = [r.get("elegance") for r in art.get("difficulty", {}).get("reports", [])]
    return {
        "outcome": outcome,
        "band_published": band,
        "fills_requested_slot": outcome == "accepted",
        "gates": gates,
        "reasons": reasons,
        "elegance_recorded_not_used": elegance,
    }
