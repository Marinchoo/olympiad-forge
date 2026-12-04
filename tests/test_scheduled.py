"""Milestone 6: a scheduled run resumes, mines, fills a batch, and keeps going on later schedules."""
import json

from forge.config import load_config
from forge.llm.base import LLMResponse
from forge.llm.replay import ReplayProvider
from forge.runner import Run, execute, scheduled_body
from forge.sources.local import import_file


def make(workdir, **scheduled):
    cfg = load_config(workdir, overrides={
        "paths": {"state": "live/state", "collection": "live/problems", "cache": "live/.cache"},
        "model": {"provider": "replay"},
        "subjects": {"algebra": 0, "combinatorics": 0, "geometry": 0, "number_theory": 1.0},
        "routes": {"single_idea": 0, "combination": 1.0, "exploration": 0},
        "budget": {"max_candidates_per_slot": 2},
        "workshop": {"mode": "single"},
        "scheduled": {"difficulty": "regional", "count": 1, "max_cost_usd": 20.0, "mine_cards": 3, **scheduled},
    })
    mine_dir = workdir / "fixtures" / "transcripts" / "mine"
    combo = workdir / "fixtures" / "transcripts" / "dev-combo"

    def script(req, n):
        if req.role == "miner":
            path = mine_dir / req.meta["candidate_id"] / "miner.json"
            out = json.loads(path.read_text())["output"] if path.exists() else {"usable": False, "skip_reason": "routine", "cards": []}
            return LLMResponse(text=json.dumps(out), usage={"input_tokens": 300, "output_tokens": 300})
        from conftest import replay_response
        return replay_response(combo, req)

    provider = ReplayProvider(workdir, script=script)
    run = Run(cfg, kind="scheduled", max_cost_usd=cfg.data["scheduled"]["max_cost_usd"], provider=provider, log=lambda s: None)
    return run, provider


def test_scheduled_runs_mine_generate_and_continue(workdir):
    run, provider = make(workdir)
    # A real (non-fixture) corpus entry point: the same synthetic problems, ingested as ordinary sources.
    import_file(run.ctx.corpus, workdir / "fixtures" / "corpus.json", source="local-import")
    rec = execute(run, scheduled_body())
    assert rec["outcome"] == "completed" and rec["batch"]["accepted"] == 1 and rec["batch"]["shortfall"] == 0
    assert rec["mined"]["solutions"] == 3 and rec["mined"]["cards"] == 2 and rec["mined"]["refused"] == 1
    cand = run.store.load_candidate(rec["accepted"][0])
    assert cand["fixture"] is False and cand["route"] == "combination" and len(cand["seed"]["card_ids"]) == 2
    assert (workdir / "live" / "problems" / "regional" / cand["id"] / "metadata.json").exists()
    meta = json.loads((workdir / "live" / "problems" / "regional" / cand["id"] / "metadata.json").read_text())
    assert {p["links"][0] for p in meta["provenance"]} == {"fixture://olympiad/2001/1", "fixture://olympiad/2001/2"}

    # The next schedule opens a new batch instead of stopping because the previous one is full.
    run2, provider2 = make(workdir)
    rec2 = execute(run2, scheduled_body())
    batches = run2.store.batches()
    assert len(batches) == 2 and sorted(b["status"] for b in batches) == ["filled", "open"]
    assert rec2["outcome"] == "shortfall" and rec2["batch"]["accepted"] == 0      # only repeats were proposed
    assert "originality" in " ".join(rec2["rejection_summary"])
    first_ids = {c.request_id for c in provider.calls}
    assert first_ids.isdisjoint(c.request_id for c in provider2.calls)            # nothing is bought twice;
    assert [c.role for c in provider2.calls].count("miner") == 1                  # only the one solution left over is mined
    assert len(list((workdir / "live" / "problems").glob("*/*/statement.md"))) == 1

    # With a collection goal that is already met, nothing new is started.
    run3, provider3 = make(workdir, collection_goal=1)
    rec3 = execute(run3, scheduled_body())
    assert rec3["outcome"] == "goal_reached" and not [c for c in provider3.calls if c.role != "miner"]


def test_status_explains_quiet_runs(workdir, capsys, monkeypatch):
    from forge import cli
    run, _ = make(workdir)
    import_file(run.ctx.corpus, workdir / "fixtures" / "corpus.json", source="local-import")
    execute(run, scheduled_body())
    run2, _ = make(workdir)
    execute(run2, scheduled_body())
    toml = (workdir / "forge.toml").read_text().replace('state = "state"', 'state = "live/state"') \
        .replace('collection = "problems"', 'collection = "live/problems"')
    (workdir / "forge.toml").write_text(toml)
    assert cli.main(["status"]) == 0
    out = capsys.readouterr().out
    assert "collection: 1 accepted" in out and "scheduled: completed" in out
    assert "scheduled: shortfall" in out and "not accepted: originality x2" in out
    assert "open batch" in out and "0/1 accepted" in out
    assert cli.main(["status", "--json"]) == 0
    data = json.loads(capsys.readouterr().out)
    assert data["recent_runs"][-1]["outcome"] == "shortfall" and data["month"]["total_usd"] > 0
