"""Milestone 3b: development routes, real experiments, honest history, role separation, seeding."""
import json
import random
from collections import Counter

from forge.demo import fixture_config, new_fixture_dev, prepare, run_demo
from forge.llm.base import LLMResponse
from forge.llm.replay import ReplayProvider
from forge.runner import Run
from forge.workshop import choose_seed


def _transcript(workdir, name, step):
    return json.loads((workdir / "fixtures" / "transcripts" / name / f"{step}.json").read_text())["output"]


def test_single_idea_and_combination_developments(workdir):
    res = run_demo(workdir, workdir / "out", ["dev-combo", "dev-single"], log=lambda s: None)
    combo, single = res["candidates"]["dev-combo"], res["candidates"]["dev-single"]
    assert combo["status"] == single["status"] == "accepted"

    # Combination: two ingredients, both needed, and a named line where they interact.
    assert combo["route"] == "combination" and len(combo["seed"]["card_ids"]) == 2
    abl = combo["artifacts"]["ablation"]["report"]
    assert [t["proof_survives_without_it"] for t in abl["ingredient_tests"]] == [False, False]
    assert "p-q" in abl["interaction_line"] and combo["artifacts"]["develop"]["proposal"]["interaction"]
    # Single idea: one ingredient, no interaction claimed, still eligible.
    assert single["route"] == "single_idea" and len(single["seed"]["card_ids"]) == 1
    assert single["artifacts"]["develop"]["proposal"]["interaction"] == ""

    for cand, n_exp in ((combo, 3), (single, 2)):
        dev = cand["artifacts"]["develop"]
        assert len(dev["experiments"]) == n_exp and all(e["result"]["ok"] for e in dev["experiments"])
        failed = dev["proposal"]["failed_conjectures"]
        assert failed and all(f["evidence_verified"] is True for f in failed)
    # The refuting output is real: the script printed it.
    assert "4 0 (1, 2, 4)" in single["artifacts"]["develop"]["experiments"][0]["result"]["stdout"]


def test_invented_experimental_evidence_is_not_published(workdir):
    final = _transcript(workdir, "dev-combo", "setter-final-2")
    final["failed_conjectures"].append({"claim": "Every such pair has b divisible by 4.", "refuted_by": "experiment",
                                        "experiment_index": 7, "counterexample": "a = 9, b = 16"})

    def script(req, n):
        if req.meta.get("step") == "setter-final-2":
            return LLMResponse(text=json.dumps(final), usage={"input_tokens": 100, "output_tokens": 100})
        return None

    cfg = fixture_config(workdir, workdir / "out")
    run = Run(cfg, kind="test", max_cost_usd=25.0, provider=ReplayProvider(workdir, script=script), log=lambda s: None)
    cand = run.process(new_fixture_dev(run, "dev-combo", prepare(run)))
    run.close("completed")
    flags = [f["evidence_verified"] for f in cand["artifacts"]["develop"]["proposal"]["failed_conjectures"]]
    assert flags == [True, False]
    text = (workdir / "out" / "problems" / "regional" / cand["id"] / "motivation.md").read_text()
    assert "divisible by 4" not in text and "cited an experiment that did not run and are omitted" in text


def test_forbidden_experiment_code_is_refused_and_recorded(workdir):
    plan = _transcript(workdir, "dev-combo", "setter-plan")
    plan["experiments"].append({"purpose": "peek at the machine", "code": "import os\nprint(os.listdir('/'))"})

    def script(req, n):
        if req.meta.get("step") == "setter-plan":
            return LLMResponse(text=json.dumps(plan), usage={"input_tokens": 100, "output_tokens": 100})
        if req.meta.get("step") == "setter-final-1":
            assert "refused: import of 'os' is not allowed" in req.user      # the setter is told the truth
            out = _transcript(workdir, "dev-combo", "setter-final-1")
            out.update({"decision": "abandon", "abandon_reason": "nothing clean emerged", "experiments": []})
            return LLMResponse(text=json.dumps(out), usage={"input_tokens": 100, "output_tokens": 100})
        return None

    cfg = fixture_config(workdir, workdir / "out")
    provider = ReplayProvider(workdir, script=script)
    run = Run(cfg, kind="test", max_cost_usd=25.0, provider=provider, log=lambda s: None)
    cand = run.process(new_fixture_dev(run, "dev-combo", prepare(run)))
    run.close("completed")
    exps = cand["artifacts"]["develop"]["experiments"]
    assert exps[1]["result"]["rejected"] == "import of 'os' is not allowed" and exps[1]["result"]["stdout"] == ""
    # An abandoned direction is a cheap rejection: no reviewer is ever called.
    assert cand["status"] == "rejected" and "abandoned" in cand["decision"]["reasons"][0]
    assert {c.role for c in provider.calls} <= {"miner", "setter"}


def test_roles_run_in_separate_contexts(workdir):
    cfg = fixture_config(workdir, workdir / "out")
    provider = ReplayProvider(workdir)
    run = Run(cfg, kind="test", max_cost_usd=25.0, provider=provider, log=lambda s: None)
    cand = run.process(new_fixture_dev(run, "dev-combo", prepare(run)))
    run.close("completed")
    by_role = {}
    for c in provider.calls:
        by_role.setdefault(c.role, []).append(c)
    prop = cand["artifacts"]["develop"]["proposal"]
    solution_marker = "Since $\\gcd(p^k,q^k)=1$"
    assert solution_marker in prop["solution"]

    for call in by_role["setter"]:
        assert "IMO 19" not in call.user and "IMO 20" not in call.user           # anchors are held out
        assert "Fixture Olympiad" not in call.user and "fixture://" not in call.user
        assert "determine when equality holds" not in call.user                  # no source statement
    solver = by_role["solver"][0]
    assert prop["statement"] in solver.user
    for leak in (solution_marker, "tempting", "Experiment", "idea card", "regional  <- requested", "k-be51b1c1ad"):
        assert leak not in solver.user
    verifier = by_role["verifier"][0]
    assert solution_marker in verifier.user
    for leak in ("Experiment 0", "tempting", "failed", "b\\ge 4a", "IMO 19"):
        assert leak not in verifier.user
    assert any("IMO 1959 Problem 1" in c.user for c in by_role["calibrator"])    # only calibrators see anchors
    assert len({c.system for c in provider.calls if c.role in ("setter", "solver", "verifier")}) >= 3


class _Cards:
    def __init__(self, cards):
        self.cards = cards

    def by_subject(self, subject):
        return [c for c in self.cards if c["subject"] == subject]


class _Coll:
    def __init__(self, entries):
        self.entries = entries

    def overused(self, share):
        return {"idea_families": [], "statement_forms": [], "proof_patterns": []}


class _Store:
    def __init__(self, cands=()):
        self._c = list(cands)

    def candidates(self):
        return self._c


def _card(i, family, problem):
    return {"card_id": f"k-{i}", "subject": "algebra", "idea_family": family, "problem_id": problem, "fixture": False}


def test_seeding_follows_weights_and_favours_underexplored_families(root):
    from forge.config import load_config
    cfg = load_config(root, overrides={"subjects": {"algebra": 1.0, "combinatorics": 0, "geometry": 0, "number_theory": 0}})
    cards = _Cards([_card(1, "crowded family", "p1"), _card(2, "fresh family", "p2")])
    crowded = _Coll([{"idea_family": "Crowded family"}] * 6)
    draws = Counter()
    for i in range(400):
        pick = choose_seed(cfg, cards, crowded, _Store(), random.Random(i), route="single_idea")
        assert pick["subject"] == "algebra"
        draws[pick["seed"]["card_ids"][0]] += 1
    assert draws["k-2"] > 3 * draws["k-1"]                    # the fresh family is sampled far more often

    used = _Store([{"seed": {"card_ids": ["k-2"]}}] * 9)      # ...unless that card has been used a lot
    draws = Counter(choose_seed(cfg, cards, _Coll([]), used, random.Random(i), route="single_idea")["seed"]["card_ids"][0]
                    for i in range(400))
    assert draws["k-1"] > 3 * draws["k-2"]

    combo = choose_seed(cfg, cards, _Coll([]), _Store(), random.Random(1), route="combination")
    assert combo["route"] == "combination" and len(set(combo["seed"]["card_ids"])) == 2

    # With no cards the route falls back to exploring an object; all three routes are reachable.
    alone = choose_seed(cfg, _Cards([]), _Coll([]), _Store(), random.Random(1), route="single_idea")
    assert alone["route"] == "exploration" and alone["seed"]["object"]
    routes = Counter(choose_seed(cfg, cards, _Coll([]), _Store(), random.Random(i))["route"] for i in range(300))
    assert set(routes) == {"single_idea", "combination", "exploration"}
