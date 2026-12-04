"""Milestone 5a: spending limits hold across retries, parallel calls, crashes and runs."""
import json
import threading

import pytest

from forge.budget import BudgetExhausted, Ledger, month_totals
from forge.config import load_config
from forge.demo import fixture_config, new_fixture_dev, prepare
from forge.llm import ModelClient, RequestFailed, RequestUnresolved
from forge.llm.base import LLMResponse, ProviderError, ProviderUncertain
from forge.llm.replay import ReplayProvider
from forge.runner import Run, _saved_cost, execute, generate_body, resume_body
from forge.util import read_jsonl

SCHEMA = {"type": "object", "properties": {"x": {"type": "integer"}}, "required": ["x"], "additionalProperties": False}


def events(ledger_dir):
    return [e for f in sorted(ledger_dir.glob("*.jsonl")) for e in read_jsonl(f)]


def client_with(tmp_path, script, run_limit=10.0, monthly=100.0, run_id="run-a"):
    cfg = load_config(tmp_path, overrides={"model": {"provider": "replay", "max_output_tokens": 1000}})
    ledger = Ledger(tmp_path / "ledger", run_id, run_limit, monthly, resolver=_saved_cost(tmp_path / "responses"))
    naps = []
    client = ModelClient(cfg, ledger, ReplayProvider(tmp_path, script=script), tmp_path / "responses", sleep=naps.append)
    return client, ledger, naps


def ask(client, text="q"):
    return client.call(role="verifier", prompt_version="t/1", system="s", user=text, schema=SCHEMA)


def good(req, n):
    return LLMResponse(text='{"x": 1}', usage={"input_tokens": 1000, "output_tokens": 500})


def test_reserve_refuses_before_money_is_spent(tmp_path):
    ledger = Ledger(tmp_path, "r1", run_limit_usd=1.0, monthly_ceiling_usd=100.0)
    ledger.reserve("rq-1", 0.6, {})
    with pytest.raises(BudgetExhausted) as e:
        ledger.reserve("rq-2", 0.6, {})                    # 0.6 already in flight
    assert e.value.scope == "run"
    ledger.settle("rq-1", 0.1, {})
    ledger.reserve("rq-2", 0.6, {})                        # actual cost was lower, so there is room again
    assert ledger.run_spent() == pytest.approx(0.7)


def test_monthly_ceiling_spans_runs(tmp_path):
    a = Ledger(tmp_path, "r1", 10.0, monthly_ceiling_usd=1.0)
    a.reserve("rq-1", 0.7, {})
    a.settle("rq-1", 0.7, {})
    b = Ledger(tmp_path, "r2", 10.0, monthly_ceiling_usd=1.0)          # a later run, fresh process
    assert b.run_spent() == 0 and b.month_spent() == pytest.approx(0.7)
    with pytest.raises(BudgetExhausted) as e:
        b.reserve("rq-2", 0.5, {})
    assert e.value.scope == "monthly"


def test_parallel_reservations_cannot_overshoot(tmp_path):
    ledger = Ledger(tmp_path, "r1", run_limit_usd=1.0, monthly_ceiling_usd=100.0)
    granted, refused = [], []
    barrier = threading.Barrier(16)

    def worker(i):
        barrier.wait()
        try:
            ledger.reserve(f"rq-{i}", 0.3, {})
            granted.append(i)
        except BudgetExhausted:
            refused.append(i)

    threads = [threading.Thread(target=worker, args=(i,)) for i in range(16)]
    [t.start() for t in threads]
    [t.join() for t in threads]
    assert len(granted) == 3 and len(refused) == 13 and ledger.run_spent() <= 1.0


def test_completed_results_are_reused_without_cost(tmp_path):
    client, ledger, _ = client_with(tmp_path, good)
    first = ask(client)
    again = ask(client)
    assert not first["reused"] and again["reused"] and again["cost_usd"] == 0.0
    assert len(client.provider.calls) == 1
    assert [e["event"] for e in events(tmp_path / "ledger")] == ["issued", "completed"]
    assert ledger.run_spent() == pytest.approx(first["cost_usd"]) and first["cost_usd"] > 0


def test_retries_are_budgeted_and_bounded(tmp_path):
    def flaky(req, n):
        raise ProviderError("rate limited", retryable=True)

    client, ledger, naps = client_with(tmp_path, flaky)
    with pytest.raises(RequestUnresolved):
        ask(client)
    ev = events(tmp_path / "ledger")
    assert [e["event"] for e in ev] == ["issued", "failed"] * 3          # max_attempts_per_request = 3
    assert len(naps) == 3 and naps[1] > naps[0]                          # exponential backoff between tries
    assert ledger.run_spent() == 0                                       # definite errors are not billed

    def broken(req, n):
        raise ProviderError("invalid request", retryable=False)

    client2, _, _ = client_with(tmp_path / "b", broken)
    with pytest.raises(RequestFailed):
        ask(client2)
    assert len(client2.provider.calls) == 1                              # a permanent error is not retried


def test_possibly_billed_requests_stay_charged(tmp_path):
    state = {"n": 0}

    def timeout_once(req, n):
        state["n"] += 1
        if state["n"] == 1:
            raise ProviderUncertain("read timeout after the request was sent")
        return good(req, n)

    client, ledger, _ = client_with(tmp_path, timeout_once)
    res = ask(client)
    ev = events(tmp_path / "ledger")
    assert [e["event"] for e in ev] == ["issued", "uncertain", "issued", "completed"]
    uncertain = ev[1]
    assert uncertain["cost_usd"] == ev[0]["reserved_usd"] > 0            # the whole reservation is kept
    assert ledger.run_spent() == pytest.approx(uncertain["cost_usd"] + res["cost_usd"])
    assert month_totals(tmp_path / "ledger")[ev[0]["at"][:7]]["uncertain_usd"] == pytest.approx(uncertain["cost_usd"], abs=1e-4)

    def always_timeout(req, n):
        raise ProviderUncertain("timeout")

    client2, ledger2, _ = client_with(tmp_path / "t", always_timeout, run_limit=10.0)
    with pytest.raises(RequestUnresolved):
        ask(client2)
    assert len(client2.provider.calls) == 3 and len(ledger2.uncertain()) == 3


def test_crash_between_issue_and_result_is_reconciled_on_the_next_run(tmp_path):
    client, ledger, _ = client_with(tmp_path, good, run_id="run-a")
    rid = client.request_id("verifier", client.cfg.role_settings("verifier"), "t/1", "s", "q", SCHEMA)
    ledger.reserve(rid, 0.02, {"role": "verifier"})        # worker dies here: issued, nothing saved

    client_b, ledger_b, _ = client_with(tmp_path, good, run_id="run-b")
    ev = events(tmp_path / "ledger")
    assert ev[-1]["event"] == "uncertain" and ev[-1]["request_id"] == rid and ev[-1]["detected_by_run"] == "run-b"
    assert ledger_b.month_spent() == pytest.approx(0.02) and ledger_b.attempts(rid) == 1
    res = ask(client_b)                                    # re-issued once, counted as attempt 2
    assert not res["reused"] and ledger_b.attempts(rid) == 2
    assert ledger_b.month_spent() == pytest.approx(0.02 + res["cost_usd"])

    # If the result had been saved before the crash, there is no uncertainty to charge.
    c1, l1, _ = client_with(tmp_path / "s", good, run_id="run-a")
    out = ask(c1)
    with (tmp_path / "s" / "ledger").joinpath(sorted(p.name for p in (tmp_path / "s" / "ledger").iterdir())[0]).open("a") as fh:
        fh.write(json.dumps({"event": "issued", "request_id": out["request_id"], "attempt": 2, "run_id": "run-a",
                             "reserved_usd": 0.5, "at": "2026-11-10T00:00:00Z"}) + "\n")
    c2, l2, _ = client_with(tmp_path / "s", good, run_id="run-b")
    last = events(tmp_path / "s" / "ledger")[-1]
    assert last["event"] == "completed" and last["reconciled_by_run"] == "run-b" and not l2.uncertain()


def test_truncated_or_malformed_output_is_billed_and_reported(tmp_path):
    def truncated(req, n):
        return LLMResponse(text='{"x": 1', usage={"input_tokens": 1000, "output_tokens": 1000}, stop_reason="max_tokens")

    client, ledger, _ = client_with(tmp_path, truncated)
    with pytest.raises(RequestFailed, match="truncated"):
        ask(client)
    assert ledger.run_spent() > 0 and events(tmp_path / "ledger")[-1]["event"] == "failed"

    def wrong_shape(req, n):
        return LLMResponse(text='{"y": "no"}', usage={"input_tokens": 10, "output_tokens": 10})

    client2, _, _ = client_with(tmp_path / "w", wrong_shape)
    with pytest.raises(RequestFailed, match="schema"):
        ask(client2)


def test_runs_stop_at_their_budget_and_later_runs_finish_the_candidate(workdir):
    cfg = fixture_config(workdir, workdir / "out")
    cfg.data["model"].update({"max_output_tokens": 32000, "roles": {}})
    cfg.data["review"]["online"].update({"max_searches": 3, "max_fetches": 0})
    provider = ReplayProvider(workdir)
    # One call reserves about $0.65 (32k output tokens at $20/M plus input; the web search call
    # about $0.75), so a $0.80 run can hold a single reservation at a time and dies as soon as its
    # real spend eats the headroom.
    limit = 0.80
    run = Run(cfg, kind="test", max_cost_usd=limit, provider=provider, log=lambda s: None)
    holder = {}

    def first(r):
        holder["cand"] = new_fixture_dev(r, "dev-combo", prepare(r))
        r.process(holder["cand"])
        return "completed", "", None

    records = [execute(run, first)]
    cid = holder["cand"]["id"]
    stages_at_stop = []
    for _ in range(20):
        if records[-1]["outcome"] == "completed":
            break
        assert records[-1]["outcome"] == "budget_exhausted" and records[-1]["pending_left"] == [cid]
        nxt = Run(cfg, kind="test", max_cost_usd=limit, provider=provider, log=lambda s: None)
        stages_at_stop.append(nxt.store.load_candidate(cid)["stage"])
        assert not list((workdir / "out" / "problems").glob("*/*/statement.md"))   # nothing published early
        records.append(execute(nxt, resume_body()))
    assert records[-1]["outcome"] == "completed" and len(records) >= 3
    assert all(r["spent_usd"] <= limit for r in records)
    final = Run(cfg, kind="test", max_cost_usd=limit, provider=provider, log=lambda s: None)
    cand = final.store.load_candidate(cid)
    final.close("nothing_to_do")
    assert cand["status"] == "accepted"
    assert len(list((workdir / "out" / "problems").glob("*/*/statement.md"))) == 1
    # The parallel calibrator seats need two reservations at once; a run that can hold only one
    # stops there on its budget, and the seat that did finish is reused by the next run.
    assert "difficulty" in stages_at_stop
    # No request was bought twice across all the runs.
    done = [e["request_id"] for e in events(workdir / "out" / "state" / "ledger") if e["event"] == "completed"]
    assert len(done) == len(set(done)) == 13 and len(provider.calls) == 13


def test_shortfall_is_reported_and_the_bar_is_not_lowered(workdir):
    """Asked for 3, the system finds 1 acceptable problem: it publishes 1 and says so."""
    tdir = workdir / "fixtures" / "transcripts" / "dev-combo"

    def script(req, n):
        step = req.meta.get("step", "")
        if req.role == "miner":
            return None
        from conftest import replay_response
        return replay_response(tdir, req)

    cfg = fixture_config(workdir, workdir / "out")
    cfg.data["budget"]["max_candidates_per_slot"] = 2
    provider = ReplayProvider(workdir, script=script)
    run = Run(cfg, kind="generate", max_cost_usd=50.0, provider=provider, log=lambda s: None)

    def body(r):
        prepare(r)
        return generate_body("regional", 3, subject="number_theory", route="combination", include_fixture_cards=True)(r)

    rec = execute(run, body)
    assert rec["outcome"] == "shortfall"
    assert rec["batch"] == {"id": rec["batch"]["id"], "band": "regional", "requested": 3, "accepted": 1, "shortfall": 2}
    assert len(rec["accepted"]) == 1 and len(rec["closed_candidates"]) == 6
    # Every later candidate proposed the same statement and was rejected as a repeat of the
    # published problem, by the free deterministic check, before any reviewer was paid.
    rejected = [c for c in rec["closed_candidates"].values() if c["status"] == "rejected"]
    assert len(rejected) == 5 and all("matches an earlier output" in " ".join(c["reasons"]) for c in rejected)
    assert len(list((workdir / "out" / "problems").glob("*/*/statement.md"))) == 1
    assert sum(1 for c in provider.calls if c.role == "verifier") == 1
    batch = run.store.batches()[0]
    assert batch["status"] == "open" and len(batch["accepted"]) == 1      # a later run can keep filling it


def test_missing_credentials_stop_the_run_without_charging_or_blaming_candidates(workdir, monkeypatch):
    """With no key nothing may be reserved or charged and the operator is told plainly what is missing.
    Anthropic: the SDK fails on the first call. OpenRouter: the provider refuses before the run starts."""
    for var in ("ANTHROPIC_API_KEY", "ANTHROPIC_AUTH_TOKEN", "ANTHROPIC_PROFILE", "OPENROUTER_API_KEY"):
        monkeypatch.delenv(var, raising=False)
    monkeypatch.setenv("HOME", str(workdir))                       # no stored profile either
    paths = {"state": "live/state", "collection": "live/problems", "cache": "live/.cache"}
    cfg = load_config(workdir, overrides={"paths": paths, "model": {"provider": "anthropic"}})
    run = Run(cfg, kind="generate", max_cost_usd=2.0, log=lambda s: None)
    rec = execute(run, generate_body("national-hard", 1, route="exploration"))
    assert rec["outcome"] == "provider_unavailable" and "credentials" in rec["detail"]
    assert rec["spent_usd"] == 0 and rec["pending_left"] == []
    ev = events(workdir / "live" / "state" / "ledger")
    assert [e["event"] for e in ev] == ["issued", "failed"] and ev[1]["cost_usd"] == 0
    [session] = run.store.sessions.all()
    assert session["status"] == "plan" and not session.get("failures")
    again = Ledger(workdir / "live" / "state" / "ledger", "run-later", 2.0, 60.0)
    assert again.month_spent() == 0 and not again.uncertain()

    from forge import cli
    cfg2 = load_config(workdir)
    assert cfg2.data["model"]["provider"] == "openrouter"
    with pytest.raises(ProviderError) as e:
        Run(cfg2, kind="generate", max_cost_usd=2.0, log=lambda s: None)
    assert "OPENROUTER_API_KEY" in str(e.value)
    assert not (workdir / "state" / ".lock").exists()             # nothing left locked
    assert cli.main(["generate", "--difficulty", "regional", "--count", "1"]) == 4


def test_unforeseen_provider_exceptions_keep_the_reservation_charged(tmp_path):
    def boom(req, n):
        raise RuntimeError("socket closed in the middle of a response")

    client, ledger, _ = client_with(tmp_path, boom)
    with pytest.raises(RequestFailed, match="unexpected provider failure"):
        ask(client)
    ev = events(tmp_path / "ledger")
    assert [e["event"] for e in ev] == ["issued", "uncertain"] and ledger.run_spent() == ev[0]["reserved_usd"]
