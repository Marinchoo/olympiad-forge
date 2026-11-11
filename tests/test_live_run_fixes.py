"""Regression tests for the defects the first live run exposed (see BUILD_STATUS.md, 2026-11-10)."""
import copy
import json
import random

import pytest

from conftest import replay_response
from forge.brief import build_brief
from forge.demo import fixture_config, new_fixture_dev, new_review_only, prepare, run_demo
from forge.llm.base import LLMResponse
from forge.llm.replay import ReplayProvider
from forge.pipeline import STAGES
from forge.reopen import REVIEW_STAGES, infer_stage, reopen
from forge.review.normalize import fingerprint, similarity
from forge.runner import Run
from forge.workshop import choose_seed

TWIN_A = r"Let $n$ be a positive integer. Determine the determinant of the $n\times n$ matrix $M$ whose entry in row $i$ and column $j$ ($1\le i,j\le n$) is $$M_{ij}=\left\lfloor \frac{n+1}{\operatorname{lcm}(i,j)}\right\rfloor .$$"
TWIN_B = r"Let $n$ be a positive integer. Determine the determinant of the $n\times n$ matrix whose entry in row $i$ and column $j$ ($1\le i,j\le n$) is $$\left\lfloor \frac{n+1}{\operatorname{lcm}(i,j)} \right\rfloor .$$"


def fresh_run(workdir, script=None, limit=25.0):
    cfg = fixture_config(workdir, workdir / "out")
    provider = ReplayProvider(workdir, script=script)
    return Run(cfg, kind="test", max_cost_usd=limit, provider=provider, log=lambda s: None), provider


# --- duplicates ------------------------------------------------------------------------------
def test_two_candidates_with_the_same_seed_do_not_share_a_saved_plan(workdir):
    run, provider = fresh_run(workdir)
    cards = prepare(run)
    first = new_fixture_dev(run, "dev-combo", cards)
    second = copy.deepcopy(first)
    second["id"] = "c-secondtry00"
    run.store.save_candidate(second)
    run.process(first)
    run.process(second)
    run.close("completed")
    a, b = first["artifacts"]["develop"], run.store.load_candidate("c-secondtry00")["artifacts"]["develop"]
    assert a["plan_request"] != b["plan_request"]                 # each candidate bought its own plan
    assert [c.meta["step"] for c in provider.calls if c.role == "setter"].count("setter-plan") == 2
    # ... and the second one was told what the first had produced from the same seed.
    assert b["brief"]["earlier_attempts"] and "perfect $k$-th power" in b["brief"]["earlier_attempts"][0]["statement"]
    assert a["brief"]["earlier_attempts"] == []


def test_near_identical_statement_is_caught_as_a_repeat_before_any_review(workdir):
    assert 0.8 <= similarity(fingerprint(TWIN_A), fingerprint(TWIN_B))["score"] < 0.95     # the live twins scored 0.85
    run, provider = fresh_run(workdir)
    prepare(run)
    base = json.loads((workdir / "fixtures" / "candidates" / "false-conjecture.json").read_text())
    for name, statement in (("a", TWIN_A), ("b", TWIN_B)):
        base["proposal"]["statement"] = statement
        base["proposal"]["formal"] = {**base["proposal"]["formal"], "claim_type": "none"}
        (workdir / f"{name}.json").write_text(json.dumps(base))
    first = new_review_only(run, workdir / "a.json")
    first.update({"status": "rejected", "stage": "done",
                  "artifacts": {"static": {"statement_fp": fingerprint(TWIN_A)}},
                  "decision": {"outcome": "rejected", "reasons": ["originality: disguised copy"], "gates": {}}})
    run.store.save_candidate(first)
    second = run.process(new_review_only(run, workdir / "b.json"))
    run.close("completed")
    assert second["status"] == "rejected"
    assert "duplicate of earlier candidate" in " ".join(second["decision"]["reasons"])
    assert not [c for c in provider.calls if c.role != "miner"]


class _Cards:
    def __init__(self, cards):
        self.cards = cards

    def by_subject(self, subject):
        return [c for c in self.cards if c["subject"] == subject]


class _Coll:
    entries = []

    def overused(self, share):
        return {"idea_families": [], "statement_forms": [], "proof_patterns": []}


class _Store:
    def __init__(self, cands=()):
        self._c = list(cands)

    def candidates(self):
        return self._c


def test_a_batch_never_reuses_a_card_and_spreads_over_source_problems(root):
    from forge.config import load_config
    cfg = load_config(root, overrides={"subjects": {"algebra": 1.0, "combinatorics": 0, "geometry": 0, "number_theory": 0}})
    card = lambda i, problem: {"card_id": f"k-{i}", "subject": "algebra", "idea_family": f"family {i}",
                               "problem_id": problem, "fixture": False}
    cards = _Cards([card(1, "p-B6"), card(2, "p-B6"), card(3, "p-B6"), card(4, "p-A1"), card(5, "p-A2")])
    started = []
    for i in range(5):
        pick = choose_seed(cfg, cards, _Coll(), _Store(started), random.Random(i), route="single_idea", batch_id="b-1")
        assert pick["route"] == "single_idea"
        started.append({"batch_id": "b-1", "seed": pick["seed"]})
    drawn = [c["seed"]["card_ids"][0] for c in started]
    assert sorted(drawn) == ["k-1", "k-2", "k-3", "k-4", "k-5"]                 # five candidates, five different cards
    # Once every card of the subject has been used in the batch, the next candidate explores instead.
    sixth = choose_seed(cfg, cards, _Coll(), _Store(started), random.Random(9), route="single_idea", batch_id="b-1")
    assert sixth["route"] == "exploration" and sixth["seed"]["card_ids"] == [] and sixth["seed"]["object"]
    # After one card from the three-card problem, its siblings are disfavoured for the next draw.
    after_b6 = [{"batch_id": "b-2", "seed": {"card_ids": ["k-1"]}}]
    second = [choose_seed(cfg, cards, _Coll(), _Store(after_b6), random.Random(i), route="single_idea", batch_id="b-2")
              ["seed"]["card_ids"][0] for i in range(300)]
    assert "k-1" not in second
    assert sum(c in ("k-2", "k-3") for c in second) < 0.25 * len(second)


# --- source awareness -------------------------------------------------------------------------
def test_setter_is_told_the_source_problem_and_reviewer_must_compare_it(workdir):
    run, provider = fresh_run(workdir)
    cand = run.process(new_fixture_dev(run, "dev-combo", prepare(run)))
    run.close("completed")
    plan = next(c for c in provider.calls if c.meta["step"] == "setter-plan")
    assert "source_problem" in plan.user and "whose product is a perfect square" in plan.user
    assert "must not be that problem or a variant of it" in plan.user
    assert "fixture://" not in plan.user and "Fixture Olympiad" not in plan.user        # a description, not the source text
    sources = [n for n in cand["artifacts"]["static"]["neighbors"] if n.get("seed_source")]
    assert len(sources) == 2
    review = next(c for c in provider.calls if c.role == "originality")
    assert review.user.count("This is the problem the candidate's idea card was mined from") == 2
    # Corpus comparison now comes before the proof is refereed.
    order = [c.role for c in provider.calls if c.role in ("originality", "verifier", "solver")]
    assert order == ["originality", "verifier", "solver"] and STAGES.index("originality") < STAGES.index("verify")

    from forge.review import gates
    missing = copy.deepcopy(cand)
    rep = missing["artifacts"]["originality"]["report"]
    rep["comparisons"] = [c for c in rep["comparisons"] if c["neighbor_id"] != sources[0]["neighbor_id"]]
    d = gates.evaluate(missing, run.cfg)
    assert d["outcome"] == "quarantined" and "the source problem of its idea card" in " ".join(d["reasons"])


def test_source_statement_is_the_fallback_when_a_card_has_no_gist(workdir):
    run, _ = fresh_run(workdir)
    cards = prepare(run)
    for card in run.ctx.cards.cards.values():
        card["source_gist"] = ""                                   # cards mined before gists existed
    cand = new_fixture_dev(run, "dev-single", cards)
    brief = build_brief(run.ctx, cand)
    run.close("completed")
    assert brief["cards"][0]["source_problem"].startswith("Statement of the source problem: Let $M$ be a positive integer")


def test_brief_carries_committee_feedback_for_the_same_band(workdir):
    run, provider = fresh_run(workdir)
    cards = prepare(run)
    run.process(new_fixture_dev(run, "dev-combo", cards))          # rated regional by both calibrators
    second = run.process(new_fixture_dev(run, "dev-single", cards))
    run.close("completed")
    feedback = second["artifacts"]["develop"]["brief"]["calibration"]
    assert len(feedback) == 1 and feedback[0]["committee_rated"] == "regional" and feedback[0]["setter_rated"] == "regional"
    assert "strong contestants finish in minutes" in feedback[0]["objection"]
    plan = [c for c in provider.calls if c.meta["step"] == "setter-plan"][-1]
    assert "How the selection committee rated earlier proposals for this band" in plan.user
    # dev-single shares the unit-gap card with dev-combo, so it also sees that attempt.
    assert second["artifacts"]["develop"]["brief"]["earlier_attempts"][0]["outcome"].startswith("accepted")


# --- proof repair -----------------------------------------------------------------------------
def repair_script(workdir, first_report, repair_out=None):
    tdir = workdir / "fixtures" / "transcripts" / "dev-combo"
    clean = json.loads((tdir / "verifier.json").read_text())["output"]
    final = json.loads((tdir / "setter-final-2.json").read_text())["output"]

    def script(req, n):
        step = req.meta.get("step")
        if step == "verifier":
            return replay_response(tdir, req, override={**clean, **first_report})
        if step == "setter-repair":
            assert "Referee's findings" in req.user and "Statement (fixed)" in req.user
            out = repair_out or {"cannot_repair": False, "reason": "", "alternative_solution": "",
                                 "solution": final["solution"] + "\n\n(The example for $k=2$ now reads $(a,b)=(4,9)$.)",
                                 "what_changed": "Corrected the misstated example."}
            return LLMResponse(text=json.dumps(out), usage={"input_tokens": 300, "output_tokens": 300})
        if step == "verifier-2":
            assert "now reads" in req.user
            return LLMResponse(text=json.dumps(clean), usage={"input_tokens": 300, "output_tokens": 300})
        return None
    return script


COSMETIC = {"verdict": "verified",
            "issues": [{"severity": "minor", "description": "The illustrative example is misstated; the argument does not depend on it."}],
            "line_checks": [{"step": "Sanity check", "status": "error", "comment": "The example pair is wrong; cosmetic."}]}


def test_cosmetic_defect_is_repaired_and_refereed_again(workdir):
    run, provider = fresh_run(workdir, repair_script(workdir, COSMETIC))
    cand = run.process(new_fixture_dev(run, "dev-combo", prepare(run)))
    run.close("completed")
    assert cand["status"] == "accepted" and cand["repairs"] == 1
    v = cand["artifacts"]["verify"]
    assert v["repair"]["repaired"] and v["repair"]["first_report"]["line_checks"][0]["status"] == "error"
    assert v["report"]["issues"] == [] and [h["outcome"] for h in cand["history"] if h["stage"] == "verify"] == ["verified (after repair)"]
    steps = [c.meta["step"] for c in provider.calls if c.meta.get("stage") == "verify"]
    assert steps == ["verifier", "setter-repair", "verifier-2"]
    folder = workdir / "out" / "problems" / "regional" / cand["id"]
    assert "now reads" in (folder / "solution.md").read_text()                       # the corrected proof is published
    assert "Proof corrected after refereeing: Corrected the misstated example." in (folder / "motivation.md").read_text()
    # Later reviewers saw the corrected proof, not the original.
    assert all("now reads" in c.user for c in provider.calls if c.role in ("ablation", "calibrator", "searcher"))


def test_without_repair_the_same_defect_is_still_held_back(workdir):
    script = repair_script(workdir, COSMETIC)
    cfg = fixture_config(workdir, workdir / "out")
    cfg.data["workshop"]["max_repairs"] = 0
    run = Run(cfg, kind="test", max_cost_usd=25.0, provider=ReplayProvider(workdir, script=script), log=lambda s: None)
    cand = run.process(new_fixture_dev(run, "dev-combo", prepare(run)))
    run.close("completed")
    assert cand["status"] == "quarantined" and "proof step marked as error" in " ".join(cand["decision"]["reasons"])


def test_unrepairable_or_false_claims_are_not_papered_over(workdir):
    giving_up = {"cannot_repair": True, "reason": "The gap cannot be closed: the claim fails for k = 2.",
                 "solution": "", "alternative_solution": "", "what_changed": ""}
    gap = {"verdict": "gap", "summary": "Step 3 does not follow.",
           "line_checks": [{"step": "Step 3", "status": "gap", "comment": "Why does q^k divide a?"}]}
    run, provider = fresh_run(workdir, repair_script(workdir, gap, giving_up))
    cand = run.process(new_fixture_dev(run, "dev-combo", prepare(run)))
    run.close("completed")
    assert cand["status"] == "quarantined" and cand["artifacts"]["verify"]["repair"]["repaired"] is False
    assert "verifier-2" not in [c.meta["step"] for c in provider.calls]

    wrong = {"verdict": "false", "summary": "Counterexample a = 2, b = 8.",
             "issues": [{"severity": "fatal", "description": "The claim is false."}]}
    (workdir / "out2").mkdir()
    cfg = fixture_config(workdir, workdir / "out2")
    provider2 = ReplayProvider(workdir, script=repair_script(workdir, wrong))
    run2 = Run(cfg, kind="test", max_cost_usd=25.0, provider=provider2, log=lambda s: None)
    cand2 = run2.process(new_fixture_dev(run2, "dev-combo", prepare(run2)))
    run2.close("completed")
    assert cand2["status"] == "rejected" and "setter-repair" not in [c.meta["step"] for c in provider2.calls]


# --- reopening and reload stability ------------------------------------------------------------
def test_quarantined_candidate_can_be_reopened_and_only_missing_work_is_paid_for(workdir):
    tdir = workdir / "fixtures" / "transcripts" / "dev-combo"
    thin = {"n": 0}

    def script(req, n):
        if req.meta.get("step") == "prior-art-search" and thin["n"] == 0:
            thin["n"] += 1
            data = json.loads((tdir / "prior-art-search.json").read_text())
            ev = {**data["evidence"], "queries": data["evidence"]["queries"][:1] * 3, "searches_billed": 3}
            return LLMResponse(text="I could not finish: the tool limit was hit.", usage={"input_tokens": 300, "output_tokens": 100}, evidence=ev)
        return None

    run, provider = fresh_run(workdir, script)
    cand = run.process(new_fixture_dev(run, "dev-combo", prepare(run)))
    assert cand["status"] == "quarantined"
    assert "online search incomplete: 1 search(es) ran" in " ".join(cand["decision"]["reasons"])     # 3 billed, 1 distinct
    assert infer_stage(cand) == "prior_art"
    with pytest.raises(ValueError):
        reopen(run.store, {**cand, "status": "rejected"})
    paid_before = len(provider.calls)
    assert reopen(run.store, cand, note="search limits raised") == "prior_art"
    assert cand["status"] == "pending" and "prior_art" not in cand["artifacts"] and "verify" in cand["artifacts"]
    # The searcher's request depends on the tool allowance; raising it makes a new request.
    run.cfg.data["review"]["online"]["max_searches"] = 14
    assert run.resume_pending() == 1
    cand = run.store.load_candidate(cand["id"])
    run.close("completed")
    assert cand["status"] == "accepted" and cand["history"][-1]["stage"] == "publish"
    assert any(h["stage"] == "reopen" and "search limits raised" in h["outcome"] for h in cand["history"])
    # Ablation and calibration had already been done and saved before the quarantine: not bought again.
    assert [c.role for c in provider.calls[paid_before:]] == ["searcher", "online_judge"]

    flagged = {"status": "quarantined", "artifacts": {"static": {}}, "decision": {"reasons": ["correctness: proof step marked as error: Sanity check"]}}
    assert infer_stage(flagged) == "originality"                   # never reviewed for originality: start there
    assert infer_stage({**flagged, "artifacts": {"static": {}, "originality": {}}}) == "verify"
    assert infer_stage({"status": "quarantined", "artifacts": {}, "decision": {"reasons": ["editorial: something else"]}}) is None
    assert REVIEW_STAGES == ["static", "originality", "verify", "solve", "prior_art", "ablation", "difficulty"]


@pytest.mark.parametrize("stage", ["develop", "originality", "verify", "solve", "prior_art", "ablation", "difficulty"])
def test_every_request_is_reproduced_exactly_after_a_reload(workdir, stage):
    """A stage redone from state read back from disk must make byte-identical requests, or a resumed
    run would pay twice. (Found live: key order changed across a save and reload.)"""
    run, provider = fresh_run(workdir)
    cand = run.process(new_fixture_dev(run, "dev-combo", prepare(run)))
    assert cand["status"] == "accepted"
    run.close("completed")

    again, provider2 = fresh_run(workdir)
    prepare(again)
    loaded = again.store.load_candidate(cand["id"])
    for later in STAGES[STAGES.index(stage):]:
        if not (stage == "develop" and later == "develop"):
            loaded["artifacts"].pop(later, None)
    if stage == "develop":
        loaded["artifacts"]["develop"] = {"brief": loaded["artifacts"]["develop"]["brief"]}
    loaded.update({"status": "pending", "stage": stage, "decision": None})
    redone = again.process(loaded)
    again.close("completed")
    assert redone["status"] == "accepted"
    bought = [c.meta.get("step") for c in provider2.calls if c.role != "miner"]
    if stage == "develop":
        # Redoing development also redoes the free checks, in a collection that now contains this very
        # problem, so the search scope shown to the originality reviewer legitimately differs.
        assert [b for b in bought if b.startswith("setter")] == []
    else:
        assert bought == []                                         # everything came from saved results


def test_redecide_applies_changed_gates_to_saved_reviews_for_free(workdir, capsys, monkeypatch):
    """Second live run: a problem that passed every review was held by an over-broad editorial rule.
    After the rule is narrowed, the saved reviews are judged again without buying anything."""
    from forge import cli
    tdir = workdir / "fixtures" / "transcripts" / "dev-combo"

    def script(req, n):
        if req.meta.get("step") == "ablation":
            out = json.loads((tdir / "ablation.json").read_text())["output"]
            out["hypothesis_tests"].append({"item": "restatement 'in other words ...'", "kind": "definition", "needed": False,
                                            "what_happens_if_removed": "Nothing changes mathematically; it only helps the reader."})
            return LLMResponse(text=json.dumps(out), usage={"input_tokens": 200, "output_tokens": 200})
        return None

    run, provider = fresh_run(workdir, script)
    cand = run.process(new_fixture_dev(run, "dev-combo", prepare(run)))
    assert cand["status"] == "accepted"                      # the narrowed rule lets a clarification through
    # Recreate the state the live candidate was left in by the old rule.
    stored = run.store.load_candidate(cand["id"])
    stored.update({"status": "quarantined", "stage": "done", "published": None,
                   "decision": {"outcome": "quarantined", "gates": {},
                                "reasons": ["editorial: ablation calls the statement clean but lists unneeded elements: restatement"]}})
    run.store.save_candidate(stored)
    import shutil
    shutil.rmtree(workdir / "out" / "problems")
    (workdir / "out" / "state" / "collection.json").write_text("[]")
    run.close("completed")
    assert (workdir / "out" / "failed_attempts" / "quarantined" / cand["id"] / "review.md").exists()

    toml = (workdir / "forge.toml").read_text().replace('provider = "anthropic"', 'provider = "replay"') \
        .replace('state = "state"', 'state = "out/state"').replace('collection = "problems"', 'collection = "out/problems"') \
        .replace('failed = "failed_attempts"', 'failed = "out/failed_attempts"').replace('cache = ".cache"', 'cache = "out/.cache"')
    (workdir / "forge.toml").write_text(toml)
    assert cli.main(["redecide", cand["id"], "--note", "editorial rule narrowed"]) == 0
    out = capsys.readouterr().out
    assert f"{cand['id']}: accepted" in out and "spent $0.0000 of $0.00" in out
    assert (workdir / "out" / "problems" / "regional" / cand["id"] / "statement.md").exists()
    assert not (workdir / "out" / "failed_attempts" / "quarantined").exists()          # it left the failure record
    final = json.loads((workdir / "out" / "state" / "candidates" / f"{cand['id']}.json").read_text())
    assert final["status"] == "accepted"
    assert any(h["stage"] == "reopen" and "editorial rule narrowed" in h["outcome"] for h in final["history"])
    meta = json.loads((workdir / "out" / "problems" / "regional" / cand["id"] / "metadata.json").read_text())
    assert any("kept as clarification" in n for n in meta["editorial"]["notes"])
