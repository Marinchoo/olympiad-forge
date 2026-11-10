"""failed_attempts/: every candidate that was not accepted, with the reason, rebuilt from state."""
import json

from forge.demo import fixture_config, new_fixture_dev, new_review_only, prepare
from forge.failures import categorize, sync
from forge.llm.base import LLMResponse
from forge.llm.replay import ReplayProvider
from forge.reopen import reopen
from forge.runner import Run


def run_mixed(workdir):
    """Four attempts that fail for different reasons, one that is abandoned, one that is accepted."""
    tdir = workdir / "fixtures" / "transcripts" / "dev-single"

    def script(req, n):
        if req.meta.get("step") == "setter-final-1" and "c-abandon" in req.meta.get("candidate_id", ""):
            out = json.loads((tdir / "setter-final-1.json").read_text())["output"]
            out.update({"decision": "abandon", "abandon_reason": "every variant was a relative of the source problem", "experiments": []})
            return LLMResponse(text=json.dumps(out), usage={"input_tokens": 200, "output_tokens": 200})
        return None

    cfg = fixture_config(workdir, workdir / "out")
    run = Run(cfg, kind="test", max_cost_usd=40.0, provider=ReplayProvider(workdir, script=script), log=lambda s: None)
    cards = prepare(run)
    done = {}
    for name in ("disguised-copy", "false-conjecture", "inflated-identity", "online-known"):
        done[name] = run.process(new_review_only(run, workdir / "fixtures" / "candidates" / f"{name}.json"))
    quitter = new_fixture_dev(run, "dev-single", cards)
    quitter["id"] = "c-abandon0001"
    run.store.save_candidate(quitter)
    done["abandoned"] = run.process(quitter)
    done["accepted"] = run.process(new_fixture_dev(run, "dev-combo", cards))
    record = run.close("completed")
    return cfg, run, done, record


def test_failed_attempts_are_written_with_reasons_and_types(workdir):
    cfg, run, done, record = run_mixed(workdir)
    root = workdir / "out" / "failed_attempts"
    assert record["failed_attempts"]["attempts"] == 5          # written when the run closed, without being asked
    by_id = {c["id"]: name for name, c in done.items()}
    folders = {p.parent.name: p.parent.parent.name for p in root.glob("*/*/review.md")}
    assert {by_id[i]: group for i, group in folders.items()} == {
        "disguised-copy": "rejected", "false-conjecture": "rejected", "inflated-identity": "rejected",
        "online-known": "rejected", "abandoned": "abandoned"}
    assert done["accepted"]["id"] not in folders              # accepted problems are not failures

    cats = {name: categorize(c) for name, c in done.items() if name != "accepted"}
    assert cats == {"disguised-copy": "copy of a problem in the local corpus", "false-conjecture": "false claim",
                    "inflated-identity": "too easy for the requested band", "online-known": "already public online",
                    "abandoned": "abandoned by the setter"}

    copy_dir = root / "rejected" / done["disguised-copy"]["id"]
    assert sorted(p.name for p in copy_dir.iterdir()) == ["attempt.json", "review.md", "solution.md", "statement.md"]
    assert "Xenia and Yuri collect stamps" in (copy_dir / "statement.md").read_text()
    assert "This attempt was not accepted" in (copy_dir / "solution.md").read_text()
    review = (copy_dir / "review.md").read_text()
    assert "**Reason category:** copy of a problem in the local corpus" in review
    assert "Normalised statement similarity 1.0 with Fixture Olympiad 2001 Problem 1 (fixture://olympiad/2001/1)" in review
    assert "**Stopped at stage:** static" in review and "- **originality**: reject" in review
    info = json.loads((copy_dir / "attempt.json").read_text())
    assert info["subject"] == "number_theory" and info["band_requested"] == "regional" and info["cost_usd"] == 0.0

    false = (root / "rejected" / done["false-conjecture"]["id"] / "review.md").read_text()
    assert "Counterexample from system symbolic search" in false and "- **correctness**: reject" in false
    easy = (root / "rejected" / done["inflated-identity"]["id"] / "review.md").read_text()
    assert "Shortcut found by computation" in easy and "requested national-hard" in easy

    public = (root / "rejected" / done["online-known"]["id"] / "review.md").read_text()
    assert "### Online prior-art search" in public and "fixture://forum/weekly-archive-14" in public
    assert "Queries run:" in public and "### Proof verification" in public
    assert "Find all primes" not in public and "Among all integers" not in public       # links, not text from other sites
    assert json.loads((root / "rejected" / done["online-known"]["id"] / "attempt.json").read_text())["cost_usd"] > 0

    gone = root / "abandoned" / "c-abandon0001"
    assert sorted(p.name for p in gone.iterdir()) == ["attempt.json", "review.md"]       # no statement was reached
    assert "every variant was a relative of the source problem" in (gone / "review.md").read_text()

    index = (root / "INDEX.md").read_text()
    assert "5 candidate(s) that did not enter the collection" in index
    for heading in ("## By reason", "## By type", "## All attempts"):
        assert heading in index
    assert "| already public online | 1 |" in index and "| number_theory | single_idea |" in index
    assert f"[{done['false-conjecture']['id']}](rejected/{done['false-conjecture']['id']}/review.md)" in index
    assert not (workdir / "failed_attempts").exists()         # fixture runs keep their record with their own output


def test_record_follows_the_state(workdir):
    cfg, run, done, _ = run_mixed(workdir)
    root = workdir / "out" / "failed_attempts"
    before = {p: (p.read_text(), p.stat().st_mtime_ns) for p in root.rglob("*") if p.is_file()}
    assert sync(cfg, run.store, run.ctx.cards)["attempts"] == 5
    assert before == {p: (p.read_text(), p.stat().st_mtime_ns) for p in root.rglob("*") if p.is_file()}   # rebuild is a no-op

    # A quarantined attempt that is reopened leaves the record; one that turns quarantined enters it.
    cand = run.store.load_candidate(done["accepted"]["id"])
    cand.update({"status": "quarantined", "decision": {"outcome": "quarantined", "gates": {},
                                                        "reasons": ["originality: online search incomplete: 1 search(es) ran, at least 5 are required"]}})
    run.store.save_candidate(cand)
    assert sync(cfg, run.store, run.ctx.cards)["by_category"]["online search incomplete"] == 1
    review = (root / "quarantined" / cand["id"] / "review.md").read_text()
    assert f"`forge reopen {cand['id']}` restarts it at stage `prior_art`" in review and "(unresolved, not a final rejection)" in review
    reopen(run.store, cand)
    res = sync(cfg, run.store, run.ctx.cards)
    assert res["attempts"] == 5 and not (root / "quarantined").exists()
    assert cand["id"] not in (root / "INDEX.md").read_text()


def test_failures_command_rebuilds_the_record(workdir, capsys):
    from forge import cli
    cfg, run, done, _ = run_mixed(workdir)
    import shutil
    shutil.rmtree(workdir / "out" / "failed_attempts")
    toml = (workdir / "forge.toml").read_text().replace('state = "state"', 'state = "out/state"') \
        .replace('failed = "failed_attempts"', 'failed = "out/failed_attempts"')
    (workdir / "forge.toml").write_text(toml)
    assert cli.main(["failures"]) == 0
    out = capsys.readouterr().out
    assert "5 failed attempt(s) written to out/failed_attempts/" in out and "1 x false claim" in out
    assert (workdir / "out" / "failed_attempts" / "INDEX.md").exists()
