"""Checkpoint durable state to the git remote so a fresh runner can resume.

One commit per run: the first checkpoint creates it, later checkpoints amend it and push with a
lease on the commit this process pushed last. If the remote moved (another writer, or a human
push) the lease fails; we then rebase once and fall back to a normal commit, and if that also
fails the run stops rather than risk overlapping writers.
"""
from __future__ import annotations

import subprocess
import threading
from pathlib import Path


class CheckpointFailed(Exception):
    pass


class GitCheckpointer:
    def __init__(self, root: Path, paths: list[str], run_id: str, push: bool = True, remote: str = "origin"):
        self.root = Path(root)
        self.paths = paths
        self.run_id = run_id
        self.push = push
        self.remote = remote
        self.last_pushed: str | None = None
        self.message = f"forge {run_id}: state checkpoint"
        self._lock = threading.Lock()

    def _git(self, *args: str, check: bool = True) -> subprocess.CompletedProcess:
        return subprocess.run(["git", *args], cwd=self.root, capture_output=True, text=True, check=check)

    def _branch(self) -> str:
        return self._git("rev-parse", "--abbrev-ref", "HEAD").stdout.strip()

    def __call__(self, label: str = "") -> None:
        with self._lock:
            self._checkpoint()

    def _checkpoint(self) -> None:
        existing = [p for p in self.paths if (self.root / p).exists()]
        if not existing:
            return
        self._git("add", "-A", "--", *existing)
        if self._git("diff", "--cached", "--quiet", check=False).returncode == 0:
            return
        head = self._git("rev-parse", "HEAD", check=False).stdout.strip()
        head_msg = self._git("log", "-1", "--format=%s", check=False).stdout.strip()
        amend = self.last_pushed is not None and head == self.last_pushed and head_msg == self.message
        commit = ["commit", "-q", "-m", self.message, "-m", "Co-Authored-By: Claude Fable 5.2 <noreply@anthropic.com>"]
        self._git(*(commit[:1] + ["--amend"] + commit[1:] if amend else commit))
        if not self.push:
            self.last_pushed = self._git("rev-parse", "HEAD").stdout.strip()
            return
        branch = self._branch()
        if amend:
            r = self._git("push", "-q", f"--force-with-lease={branch}:{self.last_pushed}", self.remote, branch, check=False)
            if r.returncode != 0:
                # Rewriting is not possible (branch protection, or the remote moved): keep what was
                # pushed and put the new changes in an ordinary commit on top of it.
                self._git("reset", "-q", "--soft", self.last_pushed)
                self._git(*commit)
                r = self._git("push", "-q", self.remote, branch, check=False)
        else:
            r = self._git("push", "-q", self.remote, branch, check=False)
        if r.returncode != 0:
            # The remote has commits we do not have. Rebase our checkpoint onto them and try once more.
            pull = self._git("pull", "-q", "--rebase", self.remote, branch, check=False)
            if pull.returncode != 0:
                self._git("rebase", "--abort", check=False)
                raise CheckpointFailed(f"cannot checkpoint: remote changed and rebase failed: {pull.stderr.strip()[:300]}")
            r = self._git("push", "-q", self.remote, branch, check=False)
            if r.returncode != 0:
                raise CheckpointFailed(f"cannot push checkpoint: {r.stderr.strip()[:300]}")
        self.last_pushed = self._git("rev-parse", "HEAD").stdout.strip()
