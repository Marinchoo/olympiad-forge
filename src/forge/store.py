"""Durable state on disk: candidates, runs, batches, and the single-writer lock.

Layout under state/ (all committed):
  candidates/<id>.json   one file per candidate with every stage artifact and the next stage
  responses/<rq>.json    saved model outputs keyed by request id
  ledger/<YYYY-MM>.jsonl spend ledger
  runs/<run-id>.json     one record per run: why it ended, what it spent, shortfall
  batches/<id>.json      a requested (difficulty, count) and the problems accepted for it
  corpus/, ideas/        source index (no source text) and idea cards
"""
from __future__ import annotations

import os
import socket
import time
from pathlib import Path

from .util import now_iso, read_json, short_hash, write_json

TERMINAL = {"accepted", "rejected", "quarantined", "superseded"}


class LockHeld(Exception):
    pass


class Store:
    def __init__(self, cfg, state_dir: Path | None = None, collection_dir: Path | None = None):
        self.cfg = cfg
        self.state = Path(state_dir) if state_dir else cfg.state_dir
        self.collection = Path(collection_dir) if collection_dir else cfg.collection_dir
        self.candidates_dir = self.state / "candidates"
        self.responses_dir = self.state / "responses"
        self.ledger_dir = self.state / "ledger"
        self.runs_dir = self.state / "runs"
        self.batches_dir = self.state / "batches"
        self._lock_path = self.state / ".lock"
        self._held = False
        from .ideation import SessionStore
        self.sessions = SessionStore(self.state)

    def save_session(self, session: dict) -> None:
        self.sessions.save(session)

    # --- candidates --------------------------------------------------------------------------
    def new_candidate(self, *, band: str, subject: str, route: str, seed: dict, run_id: str,
                      batch_id: str = "", fixture: bool = False, transcript: str = "",
                      parent: str = "", salt: str = "") -> dict:
        cid = "c-" + short_hash(band, subject, route, seed, parent, salt, n=10)
        cand = {
            "id": cid, "created": now_iso(), "run_id": run_id, "batch_id": batch_id,
            "band_target": band, "subject": subject, "route": route, "seed": seed,
            "fixture": fixture, "transcript": transcript, "parent": parent,
            "status": "pending", "stage": "develop", "artifacts": {}, "history": [],
            "decision": None,
        }
        return cand

    def candidate_path(self, cid: str) -> Path:
        return self.candidates_dir / f"{cid}.json"

    def load_candidate(self, cid: str) -> dict | None:
        return read_json(self.candidate_path(cid))

    def save_candidate(self, cand: dict) -> None:
        cand["updated"] = now_iso()
        write_json(self.candidate_path(cand["id"]), cand)

    def candidates(self, status: str | None = None) -> list[dict]:
        out = []
        if self.candidates_dir.exists():
            for p in sorted(self.candidates_dir.glob("c-*.json")):
                c = read_json(p)
                if c and (status is None or c.get("status") == status):
                    out.append(c)
        # Candidates spawned together by one ideation session are taken best-ranked first.
        out.sort(key=lambda c: (c.get("created", ""), c.get("seed", {}).get("rank", 0), c["id"]))
        return out

    def pending(self) -> list[dict]:
        return self.candidates("pending")

    # --- runs and batches --------------------------------------------------------------------
    def new_run_id(self) -> str:
        import datetime as dt
        stamp = dt.datetime.now(dt.timezone.utc).strftime("%Y%m%dT%H%M%S%f")      # sortable to the microsecond
        return f"run-{stamp}Z-" + short_hash(os.getpid(), time.time(), n=4)

    def save_run(self, run: dict) -> None:
        write_json(self.runs_dir / f"{run['id']}.json", run)

    def runs(self) -> list[dict]:
        if not self.runs_dir.exists():
            return []
        return [read_json(p) for p in sorted(self.runs_dir.glob("run-*.json"))]

    def save_batch(self, batch: dict) -> None:
        write_json(self.batches_dir / f"{batch['id']}.json", batch)

    def batches(self) -> list[dict]:
        if not self.batches_dir.exists():
            return []
        return [read_json(p) for p in sorted(self.batches_dir.glob("b-*.json"))]

    def open_batch(self) -> dict | None:
        for b in self.batches():
            if b.get("status") == "open":
                return b
        return None

    # --- single writer -----------------------------------------------------------------------
    def acquire_lock(self, run_id: str, ttl_s: int = 6 * 3600) -> None:
        """Refuse to start if another live writer holds the lock. In CI the workflow's
        concurrency group is the primary guard; this protects local runs and misconfiguration."""
        cur = read_json(self._lock_path)
        if cur and cur.get("run_id") != run_id:
            same_host = cur.get("host") == socket.gethostname()
            alive = same_host and _pid_alive(cur.get("pid", -1))
            expired = time.time() > cur.get("expires", 0)
            if alive or (not same_host and not expired):
                raise LockHeld(f"state is locked by {cur.get('run_id')} (pid {cur.get('pid')} on {cur.get('host')})")
        write_json(self._lock_path, {"run_id": run_id, "pid": os.getpid(), "host": socket.gethostname(),
                                     "acquired": now_iso(), "expires": time.time() + ttl_s})
        self._held = True

    def release_lock(self) -> None:
        if self._held and self._lock_path.exists():
            self._lock_path.unlink()
        self._held = False


def _pid_alive(pid: int) -> bool:
    if pid <= 0:
        return False
    try:
        os.kill(pid, 0)
    except ProcessLookupError:
        return False
    except PermissionError:
        return True
    return True
