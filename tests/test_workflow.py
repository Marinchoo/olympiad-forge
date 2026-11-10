"""Milestone 6: the scheduled workflow is wired the way the operations guide says."""
import re
from pathlib import Path

from forge.config import load_config

ROOT = Path(__file__).resolve().parents[1]
WF = (ROOT / ".github" / "workflows" / "forge.yml").read_text()


def test_workflow_has_schedule_manual_trigger_single_writer_and_secret():
    assert "schedule:" in WF and "workflow_dispatch:" in WF
    assert re.search(r"concurrency:\s*\n\s*group: forge-writer\s*\n\s*cancel-in-progress: false", WF)
    assert "ANTHROPIC_API_KEY: ${{ secrets.ANTHROPIC_API_KEY }}" in WF
    assert "FORGE_PAUSED: ${{ vars.FORGE_PAUSED }}" in WF and "FORGE_GIT_CHECKPOINT: strict" in WF
    assert "contents: write" in WF and "forge scheduled" in WF and "GITHUB_STEP_SUMMARY" in WF
    assert "sk-ant" not in WF                                   # credentials come only from secrets
    # Dispatch inputs reach the shell through environment variables, never by interpolation.
    run_blocks = "\n".join(re.findall(r"run: \|\n((?:\s{10,}.*\n)+)", WF))
    assert "${{" not in run_blocks


def test_workflow_parses_and_matches_the_profile():
    try:
        import yaml
    except ImportError:                                         # optional: PyYAML is not a dependency
        yaml = None
    cron = load_config(ROOT).data["scheduled"]["cron"]
    assert f"- cron: '{cron}'" in WF
    if yaml is not None:
        doc = yaml.safe_load(WF)
        triggers = doc.get("on") or doc.get(True)               # YAML 1.1 reads the key `on` as true
        assert triggers["schedule"][0]["cron"] == cron
        assert set(triggers["workflow_dispatch"]["inputs"]) == {"command", "difficulty", "count", "max_cost_usd"}
        steps = doc["jobs"]["run"]["steps"]
        assert [s.get("if") for s in steps[-2:]] == ["always()", "always()"]


def test_schedule_sync_rewrites_only_the_cron_line(workdir, monkeypatch):
    import shutil
    from forge import cli
    (workdir / ".github" / "workflows").mkdir(parents=True)
    shutil.copy(ROOT / ".github" / "workflows" / "forge.yml", workdir / ".github" / "workflows" / "forge.yml")
    toml = (workdir / "forge.toml").read_text().replace('cron = "17 5 * * *"', 'cron = "40 2 * * 1,4"')
    (workdir / "forge.toml").write_text(toml)
    assert cli.main(["schedule-sync"]) == 0
    new = (workdir / ".github" / "workflows" / "forge.yml").read_text()
    assert "- cron: '40 2 * * 1,4'" in new
    assert new.replace("40 2 * * 1,4", "17 5 * * *") == WF


def test_pause_switch(workdir, monkeypatch, capsys):
    from forge import cli
    monkeypatch.setenv("FORGE_PAUSED", "1")
    assert cli.main(["scheduled"]) == 0
    assert "paused" in capsys.readouterr().out
    assert not (workdir / "state" / "runs").exists()            # a paused run touches nothing
    assert cli.main(["paused"]) == 0
    monkeypatch.delenv("FORGE_PAUSED")
    assert cli.main(["paused"]) == 1
    # The workflow checks the pause switch before it insists on credentials.
    assert WF.index("forge paused") < WF.index("ANTHROPIC_API_KEY secret is not set")
