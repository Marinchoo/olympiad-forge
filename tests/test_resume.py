"""Milestone 5b: interruption and restart, single writer, checkpoints that survive a fresh machine."""
import json
import os
import subprocess
import sys

import pytest

from forge.demo import fixture_config, new_fixture_dev, prepare
from forge.llm.replay import ReplayProvider
from forge.runner import Interrupted, Run, execute, resume_body
from forge.store import LockHeld
from forge.util import read_json, read_jsonl


def forge_demo(root, out, fault="", extra_env=None):
    env = {**os.environ, "FORGE_ROOT": str(root), **(extra_env or {})}
    env.pop("FORGE_FAULT", None)
    if fault:
        env["FORGE_FAULT"] = fault
        env["FORGE_FAULT_COUNTER"] = str(root / ".fault-counter")
        (root / ".fault-counter").unlink(missing_ok=True)
    return subprocess.run([sys.executable, "-m", "forge.cli", "demo", "--name", "dev-combo", "--out", str(out), "--keep"],
                          env=env, cwd=root, capture_output=True, text=True)


def published(out):
    return sorted(str(p.parent.relative_to(out / "problems")) for p in (out / "problems").glob("*/*/statement.md"))


def ledger(out):
    return [e for f in sorted((out / "state" / "ledger").glob("*.jsonl")) for e in read_jsonl(f)]


@pytest.mark.parametrize("fault, expect_uncertain", [
    ("after_issue:1", True),                    # killed during the very first paid call (mining)
    ("after_issue:4", True),                    # killed mid-development
    ("after_provider_before_save:7", True),     # provider answered (and billed) but the result was lost
    ("after_save_before_settle:6", False),      # result saved, ledger not settled: reconciled, no doubt
    ("after_publish_before_state:1", False),    # folder written, candidate state not yet updated
])
def test_killed_worker_resumes_without_duplicates(workdir, fault, expect_uncertain):
    out = workdir / "out"
    crash = forge_demo(workdir, out, fault=fault)
    assert crash.returncode == 137, crash.stderr[-400:]
    was_published = published(out)
    resume = forge_demo(workdir, out)
    assert resume.returncode == 0, resume.stderr[-600:]

    assert len(published(out)) == 1                              # never zero, never two
    if fault.startswith("after_publish"):
        assert was_published == published(out)                   # the folder existed and was not rewritten
    index = read_json(out / "state" / "collection.json")
    assert len(index) == 1
    ev = ledger(out)
    done = [e["request_id"] for e in ev if e["event"] == "completed"]
    assert len(done) == len(set(done)) == 13                     # every request settled exactly once
    uncertain = [e for e in ev if e["event"] == "uncertain"]
    assert bool(uncertain) == expect_uncertain
    for u in uncertain:
        assert u["cost_usd"] > 0 and "may have billed" in u["reason"]
    if fault.startswith("after_save_before_settle"):
        assert any(e.get("reconciled_by_run") for e in ev)
    runs = [read_json(p) for p in sorted((out / "state" / "runs").glob("*.json"))]
    assert [r["outcome"] for r in runs] == ["killed", "completed"]
    assert not (out / "state" / ".lock").exists()

    again = forge_demo(workdir, out)                             # a third run has nothing to do
    assert again.returncode == 0 and len(published(out)) == 1
    assert len([e for e in ledger(out) if e["event"] == "issued"]) == len([e for e in ev if e["event"] == "issued"])


def test_interrupt_closes_the_run_cleanly_and_work_resumes(workdir):
    cfg = fixture_config(workdir, workdir / "out")

    def script(req, n):
        if req.role == "solver":
            raise Interrupted("received SIGTERM")
        return None

    run = Run(cfg, kind="test", max_cost_usd=25.0, provider=ReplayProvider(workdir, script=script), log=lambda s: None)
    holder = {}

    def body(r):
        holder["cand"] = new_fixture_dev(r, "dev-combo", prepare(r))
        r.process(holder["cand"])
        return "completed", "", None

    rec = execute(run, body)
    cid = holder["cand"]["id"]
    assert rec["outcome"] == "interrupted" and rec["pending_left"] == [cid]
    assert not (workdir / "out" / "state" / ".lock").exists()
    saved = run.store.load_candidate(cid)
    assert saved["status"] == "pending" and saved["stage"] == "solve"
    assert "verify" in saved["artifacts"]                         # finished stages are kept

    provider = ReplayProvider(workdir)
    rec2 = execute(Run(cfg, kind="test", max_cost_usd=25.0, provider=provider, log=lambda s: None), resume_body())
    assert rec2["outcome"] == "completed" and rec2["accepted"] == [cid]
    assert [c.role for c in provider.calls] == ["solver", "originality", "searcher", "online_judge", "ablation",
                                                 "calibrator", "calibrator"]


def test_single_writer_lock(workdir):
    cfg = fixture_config(workdir, workdir / "out")
    first = Run(cfg, kind="test", max_cost_usd=1.0, provider=ReplayProvider(workdir), log=lambda s: None)
    with pytest.raises(LockHeld):
        Run(cfg, kind="test", max_cost_usd=1.0, provider=ReplayProvider(workdir), log=lambda s: None)
    first.close("nothing_to_do")
    lock = workdir / "out" / "state" / ".lock"
    assert not lock.exists()
    # A lock left by a dead process on this machine is taken over; a live foreign one is respected.
    import socket, time
    lock.write_text(json.dumps({"run_id": "run-dead", "pid": 2 ** 22 + 12345, "host": socket.gethostname(), "expires": time.time() + 999}))
    Run(cfg, kind="test", max_cost_usd=1.0, provider=ReplayProvider(workdir), log=lambda s: None).close("nothing_to_do")
    lock.write_text(json.dumps({"run_id": "run-elsewhere", "pid": 1, "host": "another-runner", "expires": time.time() + 999}))
    with pytest.raises(LockHeld):
        Run(cfg, kind="test", max_cost_usd=1.0, provider=ReplayProvider(workdir), log=lambda s: None)
    lock.write_text(json.dumps({"run_id": "run-elsewhere", "pid": 1, "host": "another-runner", "expires": time.time() - 1}))
    Run(cfg, kind="test", max_cost_usd=1.0, provider=ReplayProvider(workdir), log=lambda s: None).close("nothing_to_do")


def git(cwd, *args):
    return subprocess.run(["git", *args], cwd=cwd, capture_output=True, text=True, check=True).stdout.strip()


def test_checkpoints_let_a_fresh_machine_resume(workdir, tmp_path_factory):
    """State is pushed before each paid call. A runner is killed; a brand-new clone, with no local
    cache and no temporary files from the first runner, finishes the job and publishes once."""
    remote = tmp_path_factory.mktemp("remote") / "forge.git"
    git(workdir.parent, "init", "-q", "--bare", "-b", "main", str(remote))
    (workdir / ".gitignore").write_text(".cache/\n.fault-counter\nstate/.lock\n**/state/.lock\n")
    git(workdir, "init", "-q", "-b", "main")
    git(workdir, "config", "user.name", "forge-test")
    git(workdir, "config", "user.email", "forge-test@example.invalid")
    git(workdir, "add", "-A")
    git(workdir, "commit", "-q", "-m", "project")
    git(workdir, "remote", "add", "origin", str(remote))
    git(workdir, "push", "-q", "-u", "origin", "main")

    env = {"FORGE_GIT_CHECKPOINT": "strict"}
    crash = forge_demo(workdir, workdir / "sample_output", fault="after_provider_before_save:8", extra_env=env)
    assert crash.returncode == 137, crash.stderr[-400:]

    fresh = tmp_path_factory.mktemp("runner2") / "checkout"
    git(fresh.parent, "clone", "-q", str(remote), str(fresh))
    git(fresh, "config", "user.name", "forge-test")
    git(fresh, "config", "user.email", "forge-test@example.invalid")
    out = fresh / "sample_output"
    assert not (out / ".cache").exists()                          # no source text travelled through git
    pushed = [e for e in ledger(out)]
    issued = [e for e in pushed if e["event"] == "issued"]
    completed = [e for e in pushed if e["event"] == "completed"]
    assert len(issued) == 8 and len(completed) == 7               # the in-flight request was durable before it was sent
    log_before = git(fresh, "log", "--format=%s").splitlines()
    assert sum("state checkpoint" in line for line in log_before) == 1     # one commit per run, amended in place

    resume = forge_demo(fresh, out, extra_env=env)
    assert resume.returncode == 0, resume.stderr[-600:]
    assert len(published(out)) == 1
    ev = ledger(out)
    done = [e["request_id"] for e in ev if e["event"] == "completed"]
    assert len(done) == len(set(done)) == 13
    assert [e["event"] for e in ev].count("uncertain") == 1

    # The remote now holds the finished work, in two checkpoint commits (one per run).
    files = git(remote, "ls-tree", "-r", "--name-only", "main").splitlines()
    statements = [f for f in files if f.endswith("statement.md")]
    assert len(statements) == 1 and statements[0].startswith("sample_output/problems/regional/")
    assert "sample_output/state/collection.json" in files and "sample_output/problems/INDEX.md" in files
    assert not any(".cache" in f or f.endswith(".lock") for f in files)
    subjects = git(remote, "log", "--format=%s", "main").splitlines()
    assert sum("state checkpoint" in line for line in subjects) == 2
    assert git(fresh, "status", "--porcelain") == ""


def test_checkpointer_survives_a_remote_that_refuses_rewrites_and_one_that_moved(workdir, tmp_path_factory):
    from forge.gitsync import GitCheckpointer
    remote = tmp_path_factory.mktemp("remote2") / "r.git"
    git(workdir.parent, "init", "-q", "--bare", "-b", "main", str(remote))
    git(remote, "config", "receive.denyNonFastForwards", "true")          # like a protected branch
    (workdir / ".gitignore").write_text(".cache/\n")
    git(workdir, "init", "-q", "-b", "main")
    git(workdir, "config", "user.name", "forge-test")
    git(workdir, "config", "user.email", "forge-test@example.invalid")
    git(workdir, "add", "-A")
    git(workdir, "commit", "-q", "-m", "project")
    git(workdir, "remote", "add", "origin", str(remote))
    git(workdir, "push", "-q", "-u", "origin", "main")

    cp = GitCheckpointer(workdir, ["state", "problems"], "run-x")
    (workdir / "state").mkdir()
    for i in range(3):
        (workdir / "state" / f"f{i}.json").write_text(str(i))
        cp(f"step {i}")
    cp("nothing changed")                                                  # no empty commits
    files = git(remote, "ls-tree", "-r", "--name-only", "main").splitlines()
    assert {"state/f0.json", "state/f1.json", "state/f2.json"} <= set(files)
    assert git(workdir, "status", "--porcelain") == ""
    assert git(remote, "log", "--format=%s", "main").splitlines().count("forge run-x: state checkpoint") == 3

    # Someone else pushes an unrelated commit; the next checkpoint rebases onto it and still lands.
    other = tmp_path_factory.mktemp("human") / "clone"
    git(other.parent, "clone", "-q", str(remote), str(other))
    git(other, "config", "user.name", "human")
    git(other, "config", "user.email", "human@example.invalid")
    (other / "NOTES.md").write_text("a note")
    git(other, "add", "-A")
    git(other, "commit", "-q", "-m", "human edit")
    git(other, "push", "-q", "origin", "main")
    (workdir / "state" / "f3.json").write_text("3")
    cp("after human push")
    files = git(remote, "ls-tree", "-r", "--name-only", "main").splitlines()
    assert "NOTES.md" in files and "state/f3.json" in files
