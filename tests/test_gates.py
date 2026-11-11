"""Milestone 4b: one rejection fixture per editorial failure mode, applied to the real gates.

Each test starts from the artefacts of a candidate that passes every gate (the fixture
combination problem) and changes exactly the part of the review that should sink it. The gate
code never sees fixture names or candidate ids.
"""
import copy
import json

import pytest

from forge.collection import Collection
from forge.config import load_config
from forge.demo import fixture_config, new_fixture_dev, prepare, run_demo
from forge.llm.base import LLMResponse
from forge.llm.replay import ReplayProvider
from forge.review import gates
from forge.runner import Run


@pytest.fixture(scope="module")
def passing(tmp_path_factory, request):
    import shutil
    from pathlib import Path
    root = Path(__file__).resolve().parents[1]
    work = tmp_path_factory.mktemp("gates")
    shutil.copy(root / "forge.toml", work / "forge.toml")
    for name in ("config", "fixtures"):
        shutil.copytree(root / name, work / name)
    res = run_demo(work, work / "out", ["dev-combo"], log=lambda s: None)
    cand = res["candidates"]["dev-combo"]
    assert cand["status"] == "accepted"
    return {"cand": cand, "cfg": load_config(work)}


@pytest.fixture
def cand(passing):
    return copy.deepcopy(passing["cand"])


@pytest.fixture
def cfg(passing):
    return passing["cfg"]


def outcome(cand, cfg):
    d = gates.evaluate(cand, cfg)
    return d["outcome"], {k: v["status"] for k, v in d["gates"].items()}, " | ".join(d["reasons"])


def test_baseline_passes_every_gate(cand, cfg):
    out, status, _ = outcome(cand, cfg)
    assert out == "accepted" and set(status.values()) == {"pass"}


# --- disguised copies ----------------------------------------------------------------------
def test_translatable_neighbour_is_a_disguised_copy(cand, cfg):
    cmp0 = cand["artifacts"]["originality"]["report"]["comparisons"][0]
    cmp0.update({"relation": "close_variant", "translatable": True, "what_differs": "only the letters"})
    out, status, why = outcome(cand, cfg)
    assert out == "rejected" and status["originality"] == "reject" and "could translate its proof" in why


def test_close_variant_needs_a_named_independent_step(cand, cfg):
    cmp0 = cand["artifacts"]["originality"]["report"]["comparisons"][0]
    cmp0.update({"relation": "close_variant", "independent_step": ""})
    assert outcome(cand, cfg)[0] == "rejected"
    cmp0["independent_step"] = "apply the gap to the hidden parameters p and q"
    out, _, why = outcome(cand, cfg)
    assert out == "rejected" and "originals only" in why  # default policy: a close variant is not original
    relaxed = load_config(cfg.root, overrides={"review": {"strict_originality": False}})
    assert gates.evaluate(cand, relaxed)["outcome"] == "accepted"      # opt-in: a familiar lemma plus a real step
    cmp0["relation"] = "shares_technique"
    assert outcome(cand, cfg)[0] == "accepted"            # a shared technique is always fine


def test_close_neighbours_must_be_compared_explicitly(cand, cfg):
    n = cand["artifacts"]["static"]["neighbors"][0]
    n.update({"score": 0.62, "text_available": True})
    cand["artifacts"]["originality"]["report"]["comparisons"] = [
        c for c in cand["artifacts"]["originality"]["report"]["comparisons"] if c["neighbor_id"] != n["neighbor_id"]]
    out, status, why = outcome(cand, cfg)
    assert out == "quarantined" and "was not compared explicitly" in why


def test_recalled_known_problem_and_solver_recognition(cand, cfg):
    rep = cand["artifacts"]["originality"]["report"]
    rep["recalled_relatives"] = [{"name": "Some Olympiad 1999/2", "relation": "same up to notation", "translatable": True, "confidence": 0.8}]
    assert outcome(cand, cfg)[0] == "rejected"
    rep["recalled_relatives"][0]["confidence"] = 0.3      # a vague memory is recorded, not decisive
    d = gates.evaluate(cand, cfg)
    assert d["outcome"] == "accepted" and any("unverified" in n for n in d["gates"]["originality"]["notes"])
    cand["artifacts"]["solve"]["report"]["recognized_source"] = "This is a known lemma from a 2004 national olympiad"
    assert outcome(cand, cfg)[0] == "quarantined"


def test_normalised_match_rejects_even_if_the_reviewer_approves(cand, cfg):
    cand["artifacts"]["static"]["neighbors"][0]["score"] = 0.93
    assert cand["artifacts"]["originality"]["report"]["verdict"] == "no_close_match"
    out, status, why = outcome(cand, cfg)
    assert out == "rejected" and "after normalisation" in why


# --- forced combinations -------------------------------------------------------------------
def test_independent_exercises_joined_are_rejected(cand, cfg):
    cand["artifacts"]["ablation"]["report"]["independent_exercises_joined"] = True
    out, status, why = outcome(cand, cfg)
    assert out == "rejected" and status["editorial"] == "reject" and "forced combination" in why


def test_unneeded_ingredient_claim_is_dropped_and_problem_re_evaluated(cand, cfg):
    abl = cand["artifacts"]["ablation"]["report"]
    abl["ingredient_tests"][0]["proof_survives_without_it"] = True
    d = gates.evaluate(cand, cfg)
    ed = d["gates"]["editorial"]
    assert ed["dropped_ingredient_claims"] == ["k-th power structure of the pair"]
    assert d["outcome"] == "accepted"                     # judged as the simpler single-idea problem
    abl["interaction_line"] = ""
    abl["ingredient_tests"][0]["proof_survives_without_it"] = False
    out, _, why = outcome(cand, cfg)
    assert out == "rejected" and "no line where one idea changes" in why


# --- artificial difficulty ------------------------------------------------------------------
def test_easiest_credible_route_sets_the_band(cand, cfg):
    cand["band_target"] = "national-hard"
    for rep in cand["artifacts"]["difficulty"]["reports"]:
        rep["assessed_band"] = "national-hard"            # the committee was impressed by the intended proof
    # ...but the statement-only solver found a short standard route that the committee accepts as sound.
    d = gates.evaluate(cand, cfg)
    diff = d["gates"]["difficulty"]
    assert diff["assessed_band"] == "regional" and not diff["meets_target"]
    assert d["outcome"] == "accepted_lower_band" and d["band_published"] == "regional"
    assert d["fills_requested_slot"] is False             # it cannot fill the harder slot

    strict = load_config(cfg.root, overrides={"review": {"allow_lower_band_accept": False}})
    assert gates.evaluate(cand, strict)["outcome"] == "rejected"

    cand["artifacts"]["solve"]["report"].update({"solved": False, "route": "unsolved"})
    d = gates.evaluate(cand, cfg)                         # a solver's failure is not evidence of difficulty:
    assert d["gates"]["difficulty"]["assessed_band"] == "national-hard"      # only the calibrators' bands count
    assert [e["source"] for e in d["gates"]["difficulty"]["evidence"]] == ["calibrator 1", "calibrator 2"]


def test_computational_shortcut_caps_difficulty(cand, cfg):
    cand["band_target"] = "imo-medium"
    for rep in cand["artifacts"]["difficulty"]["reports"]:
        rep["assessed_band"] = "imo-medium"
    cand["artifacts"]["static"]["assessment"]["difficulty_caps"] = [
        {"band": "regional", "route": "direct_computation", "reason": "the claimed relation reduces to 0 = 0 by direct expansion"}]
    out, status, why = outcome(cand, cfg)
    assert out == "rejected" and status["difficulty"] == "reject" and "routine shortcut defeats the imo-medium label" in why


def test_calibrator_disagreement_and_confidence_are_recorded(cand, cfg):
    cand["band_target"] = "regional"
    reps = cand["artifacts"]["difficulty"]["reports"]
    reps[0]["assessed_band"], reps[1]["assessed_band"] = "national-hard", "regional"
    reps[0]["no_credit_factors"] = ["large constant 2027"]
    diff = gates.evaluate(cand, cfg)["gates"]["difficulty"]
    assert diff["disagreement_bands"] == 2 and diff["assessed_band"] == "regional"
    assert diff["confidence"] == min(r["confidence"] for r in reps) and diff["no_credit_factors"] == ["large constant 2027"]


# --- contrived statements -------------------------------------------------------------------
def test_contrived_statement_is_rejected_and_simplifiable_one_is_held(cand, cfg):
    abl = cand["artifacts"]["ablation"]["report"]
    abl.update({"verdict": "contrived", "summary": "the bound 2027 is arbitrary"})
    assert outcome(cand, cfg)[0] == "rejected"
    abl.update({"verdict": "simplify", "simplification_available": True})
    out, _, why = outcome(cand, cfg)
    assert out == "quarantined" and "simpler, more natural statement" in why
    abl.update({"verdict": "clean", "simplification_available": False})
    abl["hypothesis_tests"][0]["needed"] = False          # "clean" contradicts its own ablation table
    assert outcome(cand, cfg)[0] == "quarantined"
    # ...but a clarifying definition or restatement that changes nothing mathematically is only noted.
    abl["hypothesis_tests"][0]["kind"] = "definition"
    d = gates.evaluate(cand, cfg)
    assert d["outcome"] == "accepted"
    assert any("kept as clarification" in n for n in d["gates"]["editorial"]["notes"])
    for kind in ("constant", "story"):
        abl["hypothesis_tests"][0]["kind"] = kind
        assert outcome(cand, cfg)[0] == "quarantined"


def test_statement_leaks_are_rejected(cand, cfg):
    from forge.pipeline import statement_leaks
    assert statement_leaks("Prove the claim. Hint: use the gcd.") == ["the word 'hint'"]
    assert statement_leaks("(IMO 2011) Show that ...") == ["a contest or source name"]
    assert statement_leaks(cand["artifacts"]["develop"]["proposal"]["statement"]) == []
    cand["artifacts"]["static"]["statement_leaks"] = ["a contest or source name"]
    assert outcome(cand, cfg)[0] == "rejected"


# --- false or unproved claims ---------------------------------------------------------------
@pytest.mark.parametrize("change, expected", [
    (lambda a: a["verify"]["report"].update({"verdict": "gap", "summary": "step 3 is not justified"}), "quarantined"),
    (lambda a: a["verify"]["report"].update({"verdict": "false", "summary": "fails for a = 2"}), "rejected"),
    (lambda a: a["verify"]["report"]["line_checks"][2].update({"status": "gap"}), "quarantined"),
    (lambda a: a["verify"]["report"]["issues"].append({"severity": "major", "description": "converse missing"}), "quarantined"),
    (lambda a: a["verify"]["report"]["issues"].append({"severity": "minor", "description": "typo"}), "accepted"),
    (lambda a: a["verify"]["script_result"].update({"counterexample": "k=2, a=8, b=9"}), "quarantined"),
    (lambda a: a["static"]["assessment"]["counterexamples"].append({"origin": "setter check script", "detail": "a=8,b=9"}), "rejected"),
    (lambda a: a["solve"]["report"].update({"suspected_error_in_statement": "k = 1 breaks the claim"}), "quarantined"),
    (lambda a: a["difficulty"]["reports"][1].update({"answers_agree": "no"}), "quarantined"),
    (lambda a: a.pop("verify"), "quarantined"),
])
def test_correctness_gate(cand, cfg, change, expected):
    change(cand["artifacts"])
    assert outcome(cand, cfg)[0] == expected


def test_agreement_and_searches_do_not_replace_a_proof(cand, cfg):
    art = cand["artifacts"]
    art["verify"]["report"].update({"verdict": "gap", "confidence": 0.99})
    art["solve"]["report"]["confidence"] = 1.0             # everyone is confident, searches found nothing,
    for rep in art["difficulty"]["reports"]:               # the committee loves it
        rep.update({"elegance": 5, "select_recommendation": "select", "confidence": 1.0})
    d = gates.evaluate(cand, cfg)
    assert d["outcome"] == "quarantined" and d["elegance_recorded_not_used"] == [5, 5]


# --- empty praise ---------------------------------------------------------------------------
def test_vague_selection_reports_are_not_accepted(cand, cfg):
    rep = cand["artifacts"]["difficulty"]["reports"][0]
    rep.update({"decisive_observation": "Beautiful idea.", "how_a_contestant_finds_it": "By being clever.",
                "strongest_objection": "None.", "elegance": 5})
    out, status, why = outcome(cand, cfg)
    assert out == "quarantined" and "is not specific" in why
    assert "decisive observation not named" in why and "no strongest objection" in why
    assert gates.review_is_specific(cand["artifacts"]["difficulty"]["reports"][1]) == []


# --- one favourite trick in many costumes -----------------------------------------------------
def test_same_discovery_in_a_new_costume_is_rejected(cand, cfg):
    cand["artifacts"]["originality"]["report"].update({"same_discovery": True, "sibling_of_output": "c-earlier"})
    out, status, why = outcome(cand, cfg)
    assert out == "rejected" and "sibling of c-earlier" in why


def test_collection_flags_sibling_suspects_and_overused_families(tmp_path, cand):
    prop = cand["artifacts"]["develop"]["proposal"]
    coll = Collection(tmp_path / "collection.json", tmp_path / "problems")
    base = {"band": "regional", "subject": "number_theory", "statement_fp": cand["artifacts"]["static"]["statement_fp"],
            "proof_fp": cand["artifacts"]["static"]["proof_fp"]}
    coll.add({**base, "id": "c-old1", "idea_family": prop["idea_family"], "proof_pattern": prop["proof_pattern"],
              "extremal_example": "something else", "decisive_observation": "An unrelated remark about colourings of a grid."})
    coll.add({**base, "id": "c-old2", "idea_family": "invariants on a cycle", "proof_pattern": "monovariant",
              "extremal_example": "", "decisive_observation": prop["decisive_observation"]})
    coll.add({**base, "id": "c-old3", "idea_family": "invariants on a cycle", "proof_pattern": "monovariant",
              "extremal_example": "", "decisive_observation": "Count the tokens on odd positions modulo two."})
    suspects = {s["neighbor_id"]: s for s in coll.sibling_suspects(prop, 0.75)}
    assert set(suspects) == {"c-old1", "c-old2"}          # same family+pattern, or the same decisive observation
    assert suspects["c-old1"]["same_family"] and suspects["c-old2"]["observation_overlap"] == 1.0
    assert coll.overused(0.25)["idea_families"] == ["invariants on a cycle"]
    assert coll.patterns()["proof_patterns"]["monovariant"] == 2


def test_repeat_of_an_earlier_rejected_candidate_is_caught_for_free(workdir):
    cfg = fixture_config(workdir, workdir / "out")
    provider = ReplayProvider(workdir)
    run = Run(cfg, kind="test", max_cost_usd=25.0, provider=provider, log=lambda s: None)
    prepare(run)
    from forge.demo import new_review_only
    first = run.process(new_review_only(run, workdir / "fixtures" / "candidates" / "false-conjecture.json"))
    data = json.loads((workdir / "fixtures" / "candidates" / "false-conjecture.json").read_text())
    data["proposal"]["formal"] = {**data["proposal"]["formal"], "claim_type": "none"}      # hide the formal claim this time
    (workdir / "again.json").write_text(json.dumps(data))
    second = run.process(new_review_only(run, workdir / "again.json"))
    run.close("completed")
    assert first["status"] == second["status"] == "rejected" and first["id"] != second["id"]
    assert "duplicate of earlier candidate" in " ".join(second["decision"]["reasons"])
    assert [c.role for c in provider.calls if c.role != "miner"] == []


# --- the simplification path -----------------------------------------------------------------
def test_simplification_creates_a_child_that_is_reviewed_from_scratch(workdir):
    tdir = workdir / "fixtures" / "transcripts" / "dev-combo"
    load = lambda step: json.loads((tdir / f"{step}.json").read_text())["output"]
    final = load("setter-final-2")
    padded = final["statement"].replace("Let $k\\ge 2$ be an integer", "Let $k\\ge 2$ be an integer with $k\\le 2027$")
    assert padded != final["statement"]

    def reply(obj):
        return LLMResponse(text=json.dumps(obj), usage={"input_tokens": 200, "output_tokens": 200})

    def script(req, n):
        step, revised = req.meta.get("step"), req.meta.get("transcript", "").endswith("/revised")
        if step == "setter-final-2":
            return reply({**final, "statement": padded})
        if step == "ablation" and not revised:
            out = load("ablation")
            out.update({"verdict": "simplify", "simplification_available": True, "simplified_statement": final["statement"],
                        "decorative_elements": ["k <= 2027"], "summary": "The bound on k plays no role."})
            out["hypothesis_tests"].append({"item": "k <= 2027", "kind": "constant", "needed": False,
                                            "what_happens_if_removed": "Nothing changes; the proof never uses it."})
            return reply(out)
        if step == "setter-revise":
            assert "k\\le 2027" in req.user and "plays no role" in req.user
            return reply({"statement": final["statement"], "answer": final["answer"], "solution": final["solution"],
                          "what_changed": "Removed the unused bound k <= 2027.", "formal": final["formal"]})
        if revised:                                       # the child is reviewed with the ordinary transcripts
            from conftest import replay_response
            return replay_response(tdir, req)
        return None

    cfg = fixture_config(workdir, workdir / "out")
    provider = ReplayProvider(workdir, script=script)
    run = Run(cfg, kind="test", max_cost_usd=25.0, provider=provider, log=lambda s: None)
    parent = run.process(new_fixture_dev(run, "dev-combo", prepare(run)))
    assert parent["status"] == "superseded"
    child_id = parent["artifacts"]["revise"]["child"]
    assert run.resume_pending() == 1
    child = run.store.load_candidate(child_id)
    run.close("completed")
    assert child["status"] == "accepted" and child["parent"] == parent["id"] and child["revision"] == 1
    statement = (workdir / "out" / "problems" / "regional" / child_id / "statement.md").read_text()
    assert "2027" not in statement
    # The child went through every review stage again; nothing was inherited from the parent's review.
    assert [h["stage"] for h in child["history"]] == ["static", "originality", "verify", "solve", "prior_art",
                                                      "ablation", "difficulty", "decide", "publish"]
    motivation = (workdir / "out" / "problems" / "regional" / child_id / "motivation.md").read_text()
    assert "Statement simplified after editorial review" in motivation
    assert not (workdir / "out" / "problems" / "regional" / parent["id"]).exists()
