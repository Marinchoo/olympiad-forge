"""Bounded, resumable runs.

A run: take the writer lock, open a ledger with the run's spending limit, resume every pending
candidate, then (for generate/scheduled) open new candidates until the batch is full, the budget
is exhausted, or the candidate limit is reached. Whatever happens, the run record says why it
ended, so a quiet run can be told apart from a failed one.
"""
from __future__ import annotations

import os
import random
import signal
import traceback
from collections import Counter
from pathlib import Path
from typing import Callable

from .budget import BudgetExhausted, Ledger
from .collection import Collection
from .corpus import Corpus
from .ideas import CardStore, mine_solution
from .llm import ModelClient, ProviderUnavailable, RequestFailed, RequestUnresolved, make_provider
from .pipeline import Context, advance
from .store import TERMINAL, Store
from .util import now_iso, read_json, short_hash
from .workshop import NoSeeds, choose_seed, load_anchors


class Interrupted(BaseException):
    """SIGTERM. A BaseException, like KeyboardInterrupt, so that no stage or provider error
    handler can swallow it: the run must stop and close its record."""


def _saved_cost(responses_dir: Path) -> Callable[[str], float | None]:
    def resolver(request_id: str) -> float | None:
        rec = read_json(Path(responses_dir) / f"{request_id}.json")
        return rec.get("cost_usd", 0.0) if rec and rec.get("status") == "completed" else None
    return resolver


class Run:
    def __init__(self, cfg, *, kind: str, max_cost_usd: float | None = None, provider=None,
                 state_dir: Path | None = None, problems_dir: Path | None = None,
                 checkpoint: Callable[[str], None] | None = None, strict_checkpoint: bool = False,
                 log: Callable[[str], None] = print, args: dict | None = None):
        self.cfg = cfg
        self.log = log
        self.store = Store(cfg, state_dir=state_dir, collection_dir=problems_dir)
        self.run_id = self.store.new_run_id()
        self.store.acquire_lock(self.run_id)
        limit = float(max_cost_usd if max_cost_usd is not None else cfg.data["budget"]["default_run_usd"])
        self.checkpoint = checkpoint or (lambda label: None)
        self.ledger = Ledger(self.store.ledger_dir, self.run_id, limit, cfg.data["budget"]["monthly_ceiling_usd"],
                             on_issue=(lambda: self.checkpoint("issue")) if strict_checkpoint else None,
                             resolver=_saved_cost(self.store.responses_dir))
        try:
            self.provider = provider or make_provider(cfg)
        except Exception:
            self.store.release_lock()
            raise
        self.client = ModelClient(cfg, self.ledger, self.provider, self.store.responses_dir)
        state = self.store.state
        self.record = {
            "id": self.run_id, "kind": kind, "args": args or {}, "started": now_iso(), "status": "open",
            "limit_usd": limit, "provider": self.provider.name, "outcome": None, "detail": "",
            "accepted": [], "accepted_other_band": [], "closed_candidates": {}, "errors": [],
            "uncertain_requests_found": len(self.ledger.uncertain()),
        }
        self.ctx = Context(
            cfg=cfg, store=self.store, client=self.client,
            corpus=Corpus(cfg, index_path=state / "corpus" / "index.jsonl"),
            cards=CardStore(state / "ideas" / "cards.jsonl"),
            collection=Collection(state / "collection.json", self.store.collection),
            run=self.record, checkpoint=self.checkpoint, log=log, anchors=load_anchors(cfg),
        )
        if cfg.data.get("oeis", {}).get("enabled", True):
            from .oeis import OEIS
            self.ctx.oeis = OEIS(cfg.cache_dir)
        self.skip: set[str] = set()
        self.consecutive_failures = 0
        for old in self.store.runs():
            if old and old.get("status") == "open" and old["id"] != self.run_id:
                old.update({"status": "closed", "outcome": "killed", "ended": now_iso(),
                            "detail": f"no close record: the worker died or was killed (noticed by {self.run_id})"})
                self.store.save_run(old)
        self.store.save_run(self.record)
        self._old_term = None
        try:
            self._old_term = signal.signal(signal.SIGTERM, self._on_term)
        except ValueError:          # not in the main thread
            pass

    def _on_term(self, signum, frame):
        raise Interrupted("received SIGTERM")

    # --- one candidate -----------------------------------------------------------------------
    def process(self, cand: dict) -> dict:
        """Advance one candidate; convert request-level failures into candidate outcomes."""
        try:
            advance(self.ctx, cand)
            self.consecutive_failures = 0
        except (BudgetExhausted, Interrupted, KeyboardInterrupt, ProviderUnavailable):
            self.store.save_candidate(cand)
            raise
        except RequestUnresolved as e:
            self._quarantine(cand, f"request outcome unknown after bounded retries: {e}")
        except RequestFailed as e:
            self._stage_failure(cand, str(e))
            self.consecutive_failures += 1
            if self.consecutive_failures >= 3:
                # Three different attempts in a row failed at the request level: the cause is the
                # setup (schema, model name, provider), not the candidates. Stop before wasting more.
                raise RepeatedFailures(str(e))
        except Exception as e:  # a bug in a stage must not take the whole run down unrecorded
            self.record["errors"].append({"candidate": cand["id"], "stage": cand.get("stage"),
                                          "error": f"{type(e).__name__}: {e}",
                                          "trace": traceback.format_exc()[-1500:]})
            self._stage_failure(cand, f"{type(e).__name__}: {e}")
        if cand["status"] in TERMINAL:
            self._account(cand)
        return cand

    def _quarantine(self, cand: dict, reason: str) -> None:
        cand["status"] = "quarantined"
        cand["decision"] = {"outcome": "quarantined", "reasons": [reason], "gates": {}}
        cand["closed"] = now_iso()
        self.store.save_candidate(cand)

    def _stage_failure(self, cand: dict, reason: str) -> None:
        fails = cand.setdefault("stage_failures", [])
        fails.append({"stage": cand.get("stage"), "reason": reason[:400], "at": now_iso(), "run_id": self.run_id})
        same = [f for f in fails if f["stage"] == cand.get("stage")]
        if len(same) >= 2:
            self._quarantine(cand, f"stage {cand.get('stage')} failed twice: {reason[:300]}")
        else:
            self.skip.add(cand["id"])        # retried by a later run
            self.store.save_candidate(cand)

    def _account(self, cand: dict) -> None:
        decision = cand.get("decision") or {}
        self.record["closed_candidates"][cand["id"]] = {
            "status": cand["status"], "outcome": decision.get("outcome"),
            "reasons": (decision.get("reasons") or [])[:3]}
        if cand["status"] != "accepted":
            return
        batch = next((b for b in self.store.batches() if b["id"] == cand.get("batch_id")), None)
        fills = decision.get("fills_requested_slot")
        if fills and cand["id"] not in self.record["accepted"]:
            self.record["accepted"].append(cand["id"])
        if not fills and cand["id"] not in self.record["accepted_other_band"]:
            self.record["accepted_other_band"].append(cand["id"])
        if batch:
            key = "accepted" if fills else "accepted_other_band"
            if cand["id"] not in batch[key]:
                batch[key].append(cand["id"])
            if len(batch["accepted"]) >= batch["count"]:
                batch["status"] = "filled"
            self.store.save_batch(batch)

    # --- phases ------------------------------------------------------------------------------
    def ensure_oeis(self) -> None:
        """Download the OEIS sequence files once (about 42 MB, cached locally) if they are missing."""
        o = self.ctx.oeis
        if o is None or o.available() or not self.cfg.data.get("oeis", {}).get("auto_download", True):
            return
        self.log("downloading the OEIS sequence files once (about 42 MB) for answer lookups")
        try:
            o.download()
        except Exception as e:      # the lookup is a safeguard; a failed download is reported, not fatal
            self.record["errors"].append({"error": f"OEIS download failed: {e}"})

    def resume_pending(self) -> int:
        """Finish work left by earlier runs before anything new is started."""
        self.ensure_oeis()
        n = 0
        for session in self.store.sessions.open_sessions():
            self.log(f"resuming ideation session {session['id']} at {session['status']}")
            self._run_session(session)
        while True:
            todo = [c for c in self.store.pending() if c["id"] not in self.skip]
            if not todo:
                return n
            cand = todo[0]
            self.log(f"resuming {cand['id']} at stage {cand['stage']}")
            self.process(cand)
            n += 1

    def mine(self, limit: int) -> dict:
        """Mine idea cards from corpus solutions that have text locally and no cards yet."""
        ctx = self.ctx
        done = ctx.cards.mined_solutions()
        mined = {"solutions": 0, "cards": 0, "refused": 0, "skipped": 0}
        for row in sorted(ctx.corpus.rows.values(), key=lambda r: r["problem_id"]):
            if mined["solutions"] >= limit:
                break
            if row.get("fixture"):
                continue
            rec = ctx.corpus.text(row["problem_id"])
            if not rec:
                continue
            for sol in rec.get("solutions", []):
                if mined["solutions"] >= limit:
                    break
                if sol["solution_id"] in done or sol.get("kind") == "forum-unverified":
                    continue
                try:
                    out = mine_solution(self.client, {**row, **rec}, sol)
                except RequestFailed as e:
                    ctx.cards.mark_skipped(sol["solution_id"], f"request failed: {e}"[:200])
                    mined["skipped"] += 1
                    continue
                mined["solutions"] += 1
                for card in out["cards"]:
                    ctx.cards.add(card)
                mined["cards"] += len(out["cards"])
                mined["refused"] += len(out["refused"])
                if out["skipped"] or not out["cards"]:
                    ctx.cards.mark_skipped(sol["solution_id"], out["skipped"] or "no card passed validation")
                    mined["skipped"] += 1
                ctx.cards.save()
                self.checkpoint(f"mined {sol['solution_id']}")
        return mined

    def new_batch(self, band: str, count: int) -> dict:
        self.cfg.band_rank(band)     # validates the name
        batch = {"id": "b-" + short_hash(self.run_id, band, count, n=8), "band": band, "count": int(count),
                 "accepted": [], "accepted_other_band": [], "status": "open", "created": now_iso(),
                 "candidates_started": 0}
        self.store.save_batch(batch)
        return batch

    def fill_batch(self, batch: dict, subject: str | None = None, route: str | None = None,
                   include_fixture_cards: bool = False) -> None:
        per_slot = int(self.cfg.get("budget", "max_candidates_per_slot", default=6))
        started = 0
        while True:
            batch = next(b for b in self.store.batches() if b["id"] == batch["id"])
            if len(batch["accepted"]) >= batch["count"]:
                return
            pending = [c for c in self.store.pending() if c["id"] not in self.skip]
            if pending:                       # e.g. a revised child of a candidate just processed
                self.process(pending[0])
                continue
            if self.cfg.data["workshop"].get("mode", "sessions") == "sessions":
                self.run_new_session(batch, subject, route, include_fixture_cards)
                continue
            if started >= per_slot * batch["count"]:
                raise CandidateLimit(f"{started} candidates started for {batch['count']} slots")
            rng = random.Random(short_hash(batch["id"], batch["candidates_started"]))
            pick = choose_seed(self.cfg, self.ctx.cards, self.ctx.collection, self.store, rng,
                               subject=subject, route=route, include_fixture_cards=include_fixture_cards,
                               batch_id=batch["id"])
            cand = self.store.new_candidate(band=batch["band"], subject=pick["subject"], route=pick["route"],
                                            seed=pick["seed"], run_id=self.run_id, batch_id=batch["id"],
                                            salt=f"{batch['id']}:{batch['candidates_started']}")
            batch["candidates_started"] += 1
            self.store.save_batch(batch)
            self.store.save_candidate(cand)
            started += 1
            self.log(f"new candidate {cand['id']}: {pick['subject']} / {pick['route']}")
            self.process(cand)

    def run_new_session(self, batch: dict, subject: str | None, route: str | None,
                        include_fixture_cards: bool = False) -> list[str]:
        """Start an ideation session for this batch; its selected sketches become pending candidates."""
        from .ideation import new_session
        limit = int(self.cfg.data["ideation"]["max_sessions_per_slot"]) * batch["count"]
        done = batch.get("sessions_started", 0)
        if done >= limit:
            raise CandidateLimit(f"{done} ideation sessions started for {batch['count']} slots")
        rng = random.Random(short_hash(batch["id"], "session", done))
        pick = choose_seed(self.cfg, self.ctx.cards, self.ctx.collection, self.store, rng, subject=subject,
                           route=route, include_fixture_cards=include_fixture_cards, batch_id=batch["id"])
        session = new_session(batch, pick, self.run_id, salt=f"{batch['id']}:{done}")
        batch["sessions_started"] = done + 1
        self.store.save_batch(batch)
        self.store.save_session(session)
        self.log(f"new ideation session {session['id']}: {pick['subject']} / {pick['route']}")
        return self._run_session(session)

    def _run_session(self, session: dict) -> list[str]:
        from .ideation import run_session
        try:
            created = run_session(self.ctx, session, log=self.log)
        except (BudgetExhausted, Interrupted, KeyboardInterrupt, ProviderUnavailable):
            self.store.save_session(session)
            raise
        except (RequestFailed, RequestUnresolved) as e:
            session.setdefault("failures", []).append({"step": session["status"], "reason": str(e)[:400], "at": now_iso()})
            if len(session["failures"]) >= 2:
                session["status"] = "failed"
            self.store.save_session(session)
            self.record["errors"].append({"session": session["id"], "error": str(e)[:400]})
            # Stop rather than open another session: a failure here is usually a setup problem (in the
            # first live pilot a too-small output limit), and a fresh session would hit it again and pay
            # again. The session stays open (until its second failure) and the next run resumes it.
            raise SessionFailed(f"ideation session {session['id']} failed at {session['failures'][-1]['step']}: {e}")
        self.consecutive_failures = 0
        self.record.setdefault("sessions", []).append(
            {"id": session["id"], "sketches": len(session["sketches"]), "dropped": len(session["dropped"]),
             "selected": session["selected"], "candidates": created})
        for d in session["dropped"]:
            self.record.setdefault("sketches_dropped_by", {}).setdefault(d["step"], 0)
            self.record["sketches_dropped_by"][d["step"]] += 1
        batch = next((b for b in self.store.batches() if b["id"] == session["batch_id"]), None)
        if batch is not None:
            batch["candidates_started"] = batch.get("candidates_started", 0) + len(created)
            self.store.save_batch(batch)
        return created

    # --- closing -----------------------------------------------------------------------------
    def close(self, outcome: str, detail: str = "", batch: dict | None = None) -> dict:
        rec = self.record
        rec.update({"status": "closed", "ended": now_iso(), "outcome": outcome, "detail": detail,
                    "spent_usd": round(self.ledger.run_spent(), 4),
                    "month_spent_usd": round(self.ledger.month_spent(), 4),
                    "pending_left": [c["id"] for c in self.store.pending()]})
        if batch is not None:
            batch = next((b for b in self.store.batches() if b["id"] == batch["id"]), batch)
            rec["batch"] = {"id": batch["id"], "band": batch["band"], "requested": batch["count"],
                            "accepted": len(batch["accepted"]),
                            "shortfall": max(0, batch["count"] - len(batch["accepted"]))}
        reasons = Counter()
        for info in rec["closed_candidates"].values():
            if info["status"] != "accepted":
                first = (info["reasons"] or ["unspecified"])[0]
                reasons[first.split(":")[0]] += 1
        rec["rejection_summary"] = dict(reasons)
        try:
            from .failures import sync
            rec["failed_attempts"] = sync(self.cfg, self.store, self.ctx.cards)
        except Exception as e:      # a reporting problem must never lose the run record
            rec["errors"].append({"error": f"failed_attempts not rebuilt: {type(e).__name__}: {e}"})
        self.store.save_run(rec)
        try:
            self.checkpoint("run closed")
        finally:
            self.store.release_lock()
            if self._old_term is not None:
                signal.signal(signal.SIGTERM, self._old_term)
        return rec


class CandidateLimit(Exception):
    pass


class RepeatedFailures(Exception):
    pass


class SessionFailed(Exception):
    pass


def execute(run: Run, body: Callable[[Run], tuple[str, str, dict | None]]) -> dict:
    """Run `body` and always close the run with a truthful outcome."""
    batch = None
    try:
        outcome, detail, batch = body(run)
    except BudgetExhausted as e:
        outcome = "monthly_ceiling_reached" if e.scope == "monthly" else "budget_exhausted"
        detail = str(e)
        batch = getattr(run, "current_batch", None)
    except CandidateLimit as e:
        outcome, detail, batch = "shortfall", f"candidate limit reached without filling the batch: {e}", getattr(run, "current_batch", None)
    except ProviderUnavailable as e:
        outcome, detail, batch = "provider_unavailable", str(e), getattr(run, "current_batch", None)
    except SessionFailed as e:
        outcome, detail, batch = "session_failed", str(e), getattr(run, "current_batch", None)
    except RepeatedFailures as e:
        outcome, detail, batch = "error", f"three consecutive request failures, last: {e}", getattr(run, "current_batch", None)
    except NoSeeds as e:
        outcome, detail, batch = "no_seeds", str(e), getattr(run, "current_batch", None)
    except (Interrupted, KeyboardInterrupt) as e:
        outcome, detail, batch = "interrupted", str(e) or "interrupted", getattr(run, "current_batch", None)
    except Exception as e:
        run.record["errors"].append({"error": f"{type(e).__name__}: {e}", "trace": traceback.format_exc()[-2000:]})
        outcome, detail, batch = "error", f"{type(e).__name__}: {e}", getattr(run, "current_batch", None)
    return run.close(outcome, detail, batch)


def generate_body(difficulty: str, count: int, subject: str | None = None, route: str | None = None,
                  include_fixture_cards: bool = False):
    def body(run: Run):
        run.resume_pending()
        batch = run.new_batch(difficulty, count)
        run.current_batch = batch
        run.fill_batch(batch, subject=subject, route=route, include_fixture_cards=include_fixture_cards)
        return "completed", f"batch of {count} filled", batch
    return body


def resume_body():
    def body(run: Run):
        n = run.resume_pending()
        batch = run.store.open_batch()
        if batch is not None:
            run.current_batch = batch
            run.fill_batch(batch)
            return "completed", f"resumed {n} candidate(s); open batch filled", batch
        return ("completed" if n else "nothing_to_do"), f"resumed {n} candidate(s); no open batch", None
    return body


def scheduled_body():
    def body(run: Run):
        prof = run.cfg.data["scheduled"]
        goal = prof.get("collection_goal")
        n = run.resume_pending()
        if prof.get("mine_cards", 0):
            from .sources.registry import restore_missing_text
            run.record["text_restored"] = restore_missing_text(run.cfg, run.ctx.corpus)
            mined = run.mine(int(prof["mine_cards"]))
            run.record["mined"] = mined
        if goal and len([e for e in run.ctx.collection.entries if not e.get("fixture")]) >= int(goal):
            return "goal_reached", f"collection goal of {goal} reached; resumed {n}", None
        batch = run.store.open_batch() or run.new_batch(prof["difficulty"], int(prof["count"]))
        run.current_batch = batch
        run.fill_batch(batch)
        return "completed", "batch filled", batch
    return body


def is_paused(cfg) -> bool:
    return bool(cfg.data["scheduled"].get("paused")) or os.environ.get("FORGE_PAUSED", "") in ("1", "true", "yes")
