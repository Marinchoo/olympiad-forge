"""Milestone 5c: problem folders and index are complete and idempotent."""
import copy
import json

from forge.demo import fixture_config, new_fixture_dev, prepare
from forge.llm.replay import ReplayProvider
from forge.publish import publish
from forge.runner import Run


def accepted_run(workdir):
    cfg = fixture_config(workdir, workdir / "out")
    run = Run(cfg, kind="test", max_cost_usd=25.0, provider=ReplayProvider(workdir), log=lambda s: None)
    cand = run.process(new_fixture_dev(run, "dev-combo", prepare(run)))
    return run, cand


def test_folder_contents_and_metadata(workdir):
    run, cand = accepted_run(workdir)
    run.close("completed")
    folder = workdir / "out" / "problems" / "regional" / cand["id"]
    assert sorted(p.name for p in folder.iterdir()) == ["metadata.json", "motivation.md", "solution.md", "statement.md"]
    meta = json.loads((folder / "metadata.json").read_text())
    for key in ("subject", "difficulty", "provenance", "nearest_relatives", "originality", "verification"):
        assert meta[key], key
    assert meta["difficulty"]["target"] == "regional" and meta["difficulty"]["assessed"] == "regional"
    assert {p["links"][0] for p in meta["provenance"]} == {"fixture://olympiad/2001/1", "fixture://olympiad/2001/2"}
    assert meta["nearest_relatives"][0]["statement_similarity"] < 0.8
    assert meta["originality"]["search_scope"]["corpus"]["problems"] == 3
    assert meta["verification"]["verifier_verdict"] == "verified" and meta["verification"]["human_review"] == "pending"
    solution = (folder / "solution.md").read_text()
    assert "**Answer.**" in solution and "Conversely" in solution
    # No copied source text in the published folder: the fixture source statement and proof are absent.
    everything = "".join(p.read_text() for p in folder.iterdir())
    assert "determine when equality holds" not in everything and "each of them is a perfect square" not in everything


def test_publishing_twice_is_a_no_op(workdir):
    run, cand = accepted_run(workdir)
    folder = workdir / "out" / "problems" / "regional" / cand["id"]
    before = {p.name: (p.read_text(), p.stat().st_mtime_ns) for p in folder.iterdir()}
    index_before = (workdir / "out" / "state" / "collection.json").read_text()
    info = publish(run.ctx, cand)
    assert info["created"] is False and info["index_entry_added"] is False
    assert before == {p.name: (p.read_text(), p.stat().st_mtime_ns) for p in folder.iterdir()}
    assert index_before == (workdir / "out" / "state" / "collection.json").read_text()

    # A half-written folder and a stray temporary directory from a crash are repaired, not duplicated.
    (folder / "solution.md").unlink()
    stray = folder.parent / f".tmp-{cand['id']}"
    stray.mkdir()
    (stray / "statement.md").write_text("partial")
    info = publish(run.ctx, cand)
    assert info["created"] is True and not stray.exists()
    assert sorted(p.name for p in folder.iterdir()) == ["metadata.json", "motivation.md", "solution.md", "statement.md"]
    assert len(json.loads((workdir / "out" / "state" / "collection.json").read_text())) == 1
    assert len(list((workdir / "out" / "problems").glob("*/*/statement.md"))) == 1
    run.close("completed")


def test_easier_than_requested_goes_to_its_own_band_and_does_not_fill_the_batch(workdir):
    cfg = fixture_config(workdir, workdir / "out")
    run = Run(cfg, kind="test", max_cost_usd=25.0, provider=ReplayProvider(workdir), log=lambda s: None)
    cards = prepare(run)
    batch = run.new_batch("national-easy", 1)
    cand = new_fixture_dev(run, "dev-combo", cards)
    cand.update({"band_target": "national-easy", "batch_id": batch["id"]})
    run.store.save_candidate(cand)
    cand = run.process(cand)
    rec = run.close("shortfall", batch=batch)
    assert cand["status"] == "accepted" and cand["decision"]["outcome"] == "accepted_lower_band"
    assert (workdir / "out" / "problems" / "regional" / cand["id"] / "statement.md").exists()
    assert not (workdir / "out" / "problems" / "national-easy").exists()
    batch = run.store.batches()[0]
    assert batch["accepted"] == [] and batch["accepted_other_band"] == [cand["id"]] and batch["status"] == "open"
    assert rec["batch"]["shortfall"] == 1 and rec["accepted"] == [] and rec["accepted_other_band"] == [cand["id"]]
    meta = json.loads((workdir / "out" / "problems" / "regional" / cand["id"] / "metadata.json").read_text())
    assert meta["difficulty"] | {} and meta["difficulty"]["fills_requested_slot"] is False
    assert meta["difficulty"]["target"] == "national-easy" and meta["difficulty"]["assessed"] == "regional"


def test_index_is_browsable_and_rebuilt_from_state(workdir):
    run, cand = accepted_run(workdir)
    run.close("completed")
    index = workdir / "out" / "problems" / "INDEX.md"
    text = index.read_text()
    assert f"[{cand['id']}](regional/{cand['id']}/statement.md) (fixture)" in text and "## regional" in text
    assert "human review" in text
    index.unlink()
    from forge.collection import Collection
    Collection(workdir / "out" / "state" / "collection.json", workdir / "out" / "problems").write_browsable()
    assert index.read_text() == text
    listing = json.loads((workdir / "out" / "problems" / "index.json").read_text())
    assert listing == [{"id": cand["id"], "band": "regional", "band_target": "regional", "subject": "number_theory",
                        "idea_family": "rational k-th power ratio forces a common cofactor",
                        "statement_form": "sharp inequality with equality classification",
                        "accepted": listing[0]["accepted"], "path": f"regional/{cand['id']}", "fixture": True}]


def test_retire_withdraws_a_problem_but_still_blocks_repeats(workdir, monkeypatch):
    from forge import cli
    from forge.demo import run_demo
    # Work on the default paths of the scratch project so the CLI sees the collection.
    cfg_text = (workdir / "forge.toml").read_text().replace('provider = "anthropic"', 'provider = "replay"')
    (workdir / "forge.toml").write_text(cfg_text)
    run, cand = accepted_run(workdir)
    run.close("completed")
    import shutil
    shutil.copytree(workdir / "out" / "state", workdir / "state")
    shutil.copytree(workdir / "out" / "problems", workdir / "problems")
    assert cli.main(["retire", cand["id"], "--reason", "weaker sibling of a later problem"]) == 0
    assert not (workdir / "problems" / "regional" / cand["id"]).exists()
    assert (workdir / "problems" / "_retired" / "regional" / cand["id"] / "statement.md").exists()
    assert json.loads((workdir / "state" / "collection.json").read_text()) == []
    assert cand["id"] not in (workdir / "problems" / "INDEX.md").read_text()
    stored = json.loads((workdir / "state" / "candidates" / f"{cand['id']}.json").read_text())
    assert stored["status"] == "rejected" and stored["decision"]["outcome"] == "retired"
    assert "statement_fp" in stored["artifacts"]["static"]      # earlier-candidate check still sees it
