"""Milestone 1: the offline fixture travels through every stage into a sample output folder."""
import json

from forge.demo import run_demo
from forge.pipeline import STAGES


def test_fixture_travels_through_pipeline(workdir):
    out = workdir / "sample_output"
    res = run_demo(workdir, out, ["dev-combo"], log=lambda s: None)
    cand = res["candidates"]["dev-combo"]
    assert res["run"]["outcome"] == "completed"
    assert cand["status"] == "accepted"
    assert [h["stage"] for h in cand["history"]] == STAGES

    folder = out / "problems" / "regional" / cand["id"]
    for name in ("statement.md", "solution.md", "motivation.md", "metadata.json"):
        assert (folder / name).exists(), name
    meta = json.loads((folder / "metadata.json").read_text())
    assert meta["fixture"] is True
    assert meta["difficulty"]["target"] == "regional" and meta["difficulty"]["assessed"] == "regional"
    assert meta["originality"]["claim"].startswith("no close match found in the searched corpus or in 4 web searches")
    assert meta["originality"]["online_search"]["performed"] and len(meta["originality"]["online_search"]["queries"]) == 4
    assert meta["verification"]["human_review"] == "pending"

    # The contestant-facing statement carries no hints and no trace of where it came from.
    statement = (folder / "statement.md").read_text()
    for word in ("hint", "Fixture Olympiad", "idea card", "experiment"):
        assert word.lower() not in statement.lower()

    # Fixture output is kept apart from the real collection.
    assert not (workdir / "problems").exists()
    assert (out / "problems" / "INDEX.md").exists()


def test_motivation_separates_history_from_retrospect(workdir):
    out = workdir / "sample_output"
    res = run_demo(workdir, out, ["dev-combo"], log=lambda s: None)
    cand = res["candidates"]["dev-combo"]
    text = (out / "problems" / "regional" / cand["id"] / "motivation.md").read_text()
    assert text.index("## Development history") < text.index("## From the statement to the decisive move")
    assert "refuted by experiment 0" in text
    # The quoted experiment output is what the sandbox actually printed.
    exp0 = cand["artifacts"]["develop"]["experiments"][0]
    assert exp0["result"]["ok"] and "4 9 2.25" in exp0["result"]["stdout"] and "4 9 2.25" in text
