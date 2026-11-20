"""Milestone 6: the scheduled workflow is wired the way the operations guide says."""
import re
from pathlib import Path

from forge.config import load_config

ROOT = Path(__file__).resolve().parents[1]
WF = (ROOT / ".github" / "workflows" / "forge.yml").read_text()


def test_workflow_has_manual_trigger_single_writer_and_secret():
    assert "workflow_dispatch:" in WF
    assert re.search(r"concurrency:\s*\n\s*group: forge-writer\s*\n\s*cancel-in-progress: false", WF)
    assert "ANTHROPIC_API_KEY: ${{ secrets.ANTHROPIC_API_KEY }}" in WF
    assert "FORGE_PAUSED: ${{ vars.FORGE_PAUSED }}" in WF and "FORGE_GIT_CHECKPOINT: strict" in WF
    assert "contents: write" in WF and "forge scheduled" in WF and "GITHUB_STEP_SUMMARY" in WF
    assert "sk-ant" not in WF                                   # credentials come only from secrets
    run_blocks = "\n".join(re.findall(r"run: \|\n((?:\s{10,}.*\n)+)", WF))
    assert "${{" not in run_blocks


def test_schedule_follows_the_pause_switch():
    """The owner switched the daily runs off; the workflow must then carry no schedule at all."""
    prof = load_config(ROOT).data["scheduled"]
    has_schedule = "  schedule:" in WF
    assert has_schedule == (not prof["paused"])
    if has_schedule:
        assert f"- cron: '{prof['cron']}'" in WF
    try:
        import yaml
    except ImportError:
        return
    doc = yaml.safe_load(WF)
    triggers = doc.get("on") or doc.get(True)
    assert ("schedule" in triggers) == has_schedule
    assert set(triggers["workflow_dispatch"]["inputs"]) == {"command", "difficulty", "count", "max_cost_usd"}
    assert [s.get("if") for s in doc["jobs"]["run"]["steps"][-2:]] == ["always()", "always()"]


def test_schedule_sync_removes_and_restores_the_schedule(workdir):
    import shutil
    from forge import cli
    (workdir / ".github" / "workflows").mkdir(parents=True)
    wf = workdir / ".github" / "workflows" / "forge.yml"
    shutil.copy(ROOT / ".github" / "workflows" / "forge.yml", wf)
    toml = workdir / "forge.toml"
    toml.write_text(toml.read_text().replace("paused = true ", "paused = false").replace('cron = "17 5 * * *"', 'cron = "40 2 * * 1,4"'))
    assert cli.main(["schedule-sync"]) == 0
    on = wf.read_text()
    assert "  schedule:\n    - cron: '40 2 * * 1,4'" in on and "workflow_dispatch:" in on
    toml.write_text(toml.read_text().replace('cron = "40 2 * * 1,4"', 'cron = "0 6 * * *"'))
    assert cli.main(["schedule-sync"]) == 0
    assert wf.read_text().count("- cron:") == 1 and "- cron: '0 6 * * *'" in wf.read_text()
    toml.write_text(toml.read_text().replace("paused = false", "paused = true "))
    assert cli.main(["schedule-sync"]) == 0
    assert wf.read_text() == WF                                 # back to exactly the committed, schedule-free file


def test_pause_switch(workdir, monkeypatch, capsys):
    from forge import cli
    monkeypatch.setenv("FORGE_PAUSED", "1")
    assert cli.main(["scheduled"]) == 0
    assert "paused" in capsys.readouterr().out
    assert not (workdir / "state" / "runs").exists()            # a paused run touches nothing
    assert cli.main(["paused"]) == 0
    monkeypatch.delenv("FORGE_PAUSED")
    assert cli.main(["paused"]) == 0                            # forge.toml itself is paused
    toml = workdir / "forge.toml"
    toml.write_text(toml.read_text().replace("paused = true ", "paused = false"))
    assert cli.main(["paused"]) == 1
    # The workflow checks the pause switch before it insists on credentials.
    assert WF.index("forge paused") < WF.index("ANTHROPIC_API_KEY secret is not set")
