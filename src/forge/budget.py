"""Spend ledger: write-ahead request records, reservations, per-run and monthly limits.

Every paid request is recorded as `issued` (with its worst-case cost reserved) before it is sent
and as `completed` (actual cost) once its result has been saved. A request that was issued but has
no terminal record, for instance because the worker was killed, is `uncertain`: the provider may
have billed it, so its reservation stays charged and the number of re-issues is bounded.
"""
from __future__ import annotations

import threading
from collections import defaultdict
from pathlib import Path
from typing import Callable

from .util import append_jsonl, month_key, now_iso, read_jsonl


class BudgetExhausted(Exception):
    def __init__(self, scope: str, needed: float, remaining: float):
        super().__init__(f"{scope} budget exhausted: need ${needed:.4f}, ${remaining:.4f} remaining")
        self.scope, self.needed, self.remaining = scope, needed, remaining


class Ledger:
    TERMINAL = {"completed", "failed", "uncertain"}

    def __init__(self, ledger_dir: Path, run_id: str, run_limit_usd: float, monthly_ceiling_usd: float,
                 on_issue: Callable[[], None] | None = None,
                 resolver: Callable[[str], float | None] | None = None):
        self.dir = Path(ledger_dir)
        self.run_id = run_id
        self.run_limit = float(run_limit_usd)
        self.monthly_ceiling = float(monthly_ceiling_usd)
        self.on_issue = on_issue
        # resolver(request_id) returns the recorded cost if a saved result exists for the request.
        self.resolver = resolver
        self._lock = threading.RLock()
        self._open: dict[str, dict] = {}          # request_id -> issued record still in flight
        self._attempts: dict[str, int] = defaultdict(int)
        self._run_spent: dict[str, float] = defaultdict(float)
        self._month_spent: dict[str, float] = defaultdict(float)
        self._uncertain: list[dict] = []
        self._load()

    # --- loading and reconciliation ----------------------------------------------------------
    def _files(self) -> list[Path]:
        return sorted(self.dir.glob("*.jsonl")) if self.dir.exists() else []

    def _load(self) -> None:
        pending: dict[tuple[str, int], dict] = {}
        for f in self._files():
            for ev in read_jsonl(f):
                kind = ev.get("event")
                key = (ev.get("request_id", ""), ev.get("attempt", 0))
                if kind == "issued":
                    self._attempts[ev["request_id"]] = max(self._attempts[ev["request_id"]], ev["attempt"])
                    pending[key] = ev
                elif kind in self.TERMINAL:
                    issued = pending.pop(key, None)
                    cost = float(ev.get("cost_usd", 0.0))
                    if kind == "uncertain":
                        self._uncertain.append(ev)
                    run = ev.get("run_id") or (issued or {}).get("run_id", "")
                    self._run_spent[run] += cost
                    self._month_spent[month_key(ev.get("at"))] += cost
        # Anything still pending was in flight when a previous worker died.
        for (_rid, _att), ev in sorted(pending.items()):
            known = self.resolver(ev["request_id"]) if self.resolver else None
            if known is not None:
                # The result was saved but the worker died before settling: no uncertainty.
                self._write({"event": "completed", "request_id": ev["request_id"], "attempt": ev["attempt"],
                             "run_id": ev.get("run_id", ""), "cost_usd": round(known, 6),
                             "reconciled_by_run": self.run_id})
                continue
            self._write({
                "event": "uncertain", "request_id": ev["request_id"], "attempt": ev["attempt"],
                "run_id": ev.get("run_id", ""), "cost_usd": ev.get("reserved_usd", 0.0),
                "reason": "issued without a saved result; the provider may have billed it",
                "detected_by_run": self.run_id,
            })

    def _write(self, ev: dict) -> None:
        ev = {"at": now_iso(), **ev}
        append_jsonl(self.dir / f"{month_key(ev['at'])}.jsonl", ev)
        kind = ev["event"]
        if kind in self.TERMINAL:
            cost = float(ev.get("cost_usd", 0.0))
            self._run_spent[ev.get("run_id", "")] += cost
            self._month_spent[month_key(ev["at"])] += cost
            if kind == "uncertain":
                self._uncertain.append(ev)

    # --- queries -----------------------------------------------------------------------------
    def attempts(self, request_id: str) -> int:
        with self._lock:
            return self._attempts[request_id]

    def run_spent(self, run_id: str | None = None) -> float:
        with self._lock:
            rid = run_id or self.run_id
            inflight = sum(e["reserved_usd"] for e in self._open.values()) if rid == self.run_id else 0.0
            return self._run_spent[rid] + inflight

    def month_spent(self, month: str | None = None) -> float:
        with self._lock:
            m = month or month_key()
            inflight = sum(e["reserved_usd"] for e in self._open.values()) if m == month_key() else 0.0
            return self._month_spent[m] + inflight

    def run_remaining(self) -> float:
        return self.run_limit - self.run_spent()

    def month_remaining(self) -> float:
        return self.monthly_ceiling - self.month_spent()

    def uncertain(self) -> list[dict]:
        with self._lock:
            return list(self._uncertain)

    # --- lifecycle of one request ------------------------------------------------------------
    def reserve(self, request_id: str, reserved_usd: float, meta: dict) -> int:
        """Record intent to spend. Raises BudgetExhausted before any money can be spent."""
        with self._lock:
            if reserved_usd > self.run_remaining() + 1e-9:
                raise BudgetExhausted("run", reserved_usd, self.run_remaining())
            if reserved_usd > self.month_remaining() + 1e-9:
                raise BudgetExhausted("monthly", reserved_usd, self.month_remaining())
            attempt = self._attempts[request_id] + 1
            self._attempts[request_id] = attempt
            ev = {"event": "issued", "request_id": request_id, "attempt": attempt, "run_id": self.run_id,
                  "reserved_usd": round(reserved_usd, 6), **meta}
            self._write(ev)
            self._open[request_id] = ev
        if self.on_issue:
            self.on_issue()
        return attempt

    def _close(self, request_id: str, kind: str, cost: float, extra: dict) -> None:
        with self._lock:
            issued = self._open.pop(request_id, None)
            attempt = issued["attempt"] if issued else self._attempts[request_id]
            self._write({"event": kind, "request_id": request_id, "attempt": attempt, "run_id": self.run_id,
                         "cost_usd": round(cost, 6), **extra})

    def settle(self, request_id: str, cost_usd: float, usage: dict) -> None:
        self._close(request_id, "completed", cost_usd, {"usage": usage})

    def fail(self, request_id: str, reason: str, cost_usd: float = 0.0) -> None:
        """The provider answered with an error (not billed) or the result was billed but unusable."""
        self._close(request_id, "failed", cost_usd, {"reason": reason})

    def mark_uncertain(self, request_id: str, reason: str) -> None:
        with self._lock:
            reserved = self._open.get(request_id, {}).get("reserved_usd", 0.0)
        self._close(request_id, "uncertain", reserved, {"reason": reason})

    def record(self, event: str, **fields) -> None:
        with self._lock:
            self._write({"event": event, "run_id": self.run_id, **fields})


def month_totals(ledger_dir: Path) -> dict[str, dict]:
    """Read-only summary per month for `forge status`."""
    out: dict[str, dict] = {}
    ledger_dir = Path(ledger_dir)
    if not ledger_dir.exists():
        return out
    for f in sorted(ledger_dir.glob("*.jsonl")):
        issued: dict[tuple[str, int], dict] = {}
        tot = {"completed_usd": 0.0, "uncertain_usd": 0.0, "failed_usd": 0.0, "requests": 0, "in_flight_usd": 0.0}
        for ev in read_jsonl(f):
            key = (ev.get("request_id", ""), ev.get("attempt", 0))
            if ev.get("event") == "issued":
                issued[key] = ev
            elif ev.get("event") in Ledger.TERMINAL:
                issued.pop(key, None)
                tot[f"{ev['event']}_usd"] += float(ev.get("cost_usd", 0.0))
                tot["requests"] += 1
        tot["in_flight_usd"] = sum(e.get("reserved_usd", 0.0) for e in issued.values())
        tot["total_usd"] = tot["completed_usd"] + tot["uncertain_usd"] + tot["failed_usd"] + tot["in_flight_usd"]
        out[f.stem] = {k: round(v, 4) if isinstance(v, float) else v for k, v in tot.items()}
    return out
