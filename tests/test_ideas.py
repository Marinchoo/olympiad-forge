"""Milestone 3a: idea cards must state a specific idea and point at a real step of the source."""
import json

import pytest

from forge.demo import fixture_config, prepare
from forge.ideas import card_problems, public_view
from forge.llm.base import LLMResponse
from forge.llm.replay import ReplayProvider
from forge.runner import Run

GOOD = {
    "enabling_feature": "Both quantities are integers and the hypothesis relating them is a strict inequality.",
    "move": r"For integers, $a<b$ upgrades to $b\ge a+1$; substituting $b=a+1$ gives a one-variable bound.",
    "obstacle": "Over the reals the supremum is not attained, so no sharp bound is visible.",
    "failure_condition": "If the variables are real or the inequality is weak, the unit gap disappears.",
    "source_step_quote": r"we have $b\ge a+1$",
}
SOURCE = r"Since $a$ and $b$ are integers with $a<b$, we have $b\ge a+1$. Hence the bound follows."


@pytest.mark.parametrize("move", ["Parity.", "Use an invariant", "inversion", "Apply AM-GM", "Consider parity", "Induction"])
def test_broad_labels_are_not_idea_cards(move):
    problems = card_problems({**GOOD, "move": move}, SOURCE)
    assert any("broad label" in p or "too short" in p for p in problems)


def test_specific_card_is_kept_and_generic_answers_are_refused():
    assert card_problems(GOOD, SOURCE) == []
    assert "failure condition is missing or generic" in card_problems({**GOOD, "failure_condition": "It fails."}, SOURCE)
    assert "obstacle is missing or generic" in card_problems({**GOOD, "obstacle": ""}, SOURCE)


def test_quoted_step_must_occur_in_the_source_solution():
    bad = card_problems({**GOOD, "source_step_quote": "by the well-known lemma of the author"}, SOURCE)
    assert "quoted source step does not occur in the solution" in bad
    spaced = card_problems({**GOOD, "source_step_quote": "we  have\n$b \\ge a+1$"}, SOURCE)   # whitespace is ignored
    assert spaced == []


def _run(workdir):
    cfg = fixture_config(workdir, workdir / "out")
    return Run(cfg, kind="test", max_cost_usd=25.0, provider=ReplayProvider(workdir), log=lambda s: None)


def test_mining_keeps_specific_cards_and_records_refusals(workdir):
    run = _run(workdir)
    cards = prepare(run)
    assert set(cards) == {"gap", "square"} and len(run.ctx.cards) == 2
    mining = {m["solution"]: m for m in run.record["fixture_mining"]}
    refused = [r for m in mining.values() for r in m["refused"]]
    assert len(refused) == 1 and refused[0]["move"] == "Use the gcd."
    card = run.ctx.cards.get(cards["gap"])
    assert card["source_step"]["length_nows"] > 0 and card["source_urls"] == ["fixture://olympiad/2001/1"]
    assert card["solution_kind"] == "official"

    # Committed artefacts carry our wording and a locator, never the verbatim source quote.
    saved = "".join(p.read_text() for p in run.store.responses_dir.glob("*.json"))
    assert "@located:" in saved and "each of them is a perfect square" not in saved
    assert "source_step_quote" not in json.dumps(card)
    view = public_view(card)
    assert "problem_id" not in view and "source_urls" not in view and "source_step" not in view
    run.close("completed")


def test_unverified_forum_claims_are_never_mined(workdir):
    from forge.sources import aops
    calls = []

    def script(req, n):
        calls.append(req.user)
        return LLMResponse(text=json.dumps({"usable": False, "skip_reason": "routine", "cards": []}),
                           usage={"input_tokens": 10, "output_tokens": 10})

    cfg = fixture_config(workdir, workdir / "out")
    run = Run(cfg, kind="test", max_cost_usd=25.0, provider=ReplayProvider(workdir, script=script), log=lambda s: None)
    prepare(run)
    aops.import_saved(run.ctx.corpus, workdir / "fixtures" / "sources" / "aops_thread.html")
    for row in run.ctx.corpus.rows.values():
        row["fixture"] = False                           # let the generic miner see the fixture corpus
    before = len(calls)
    mined = run.mine(limit=50)
    new_calls = calls[before:]
    assert mined["solutions"] >= len(new_calls) > 0      # saved outputs are reused, not re-bought
    assert not any("not sure how to prove it" in c for c in new_calls)        # the unverified claim
    assert any("Chevalley-Warning" in c for c in new_calls)                   # the real alternative proof
    assert run.mine(limit=50)["solutions"] == 0                               # nothing is mined twice
    run.close("completed")
