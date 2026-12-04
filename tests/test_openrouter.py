"""OpenRouter provider, tested against a fake HTTP server: request shape, cost, citations, errors."""
import json

import pytest
import requests

from forge.config import load_config
from forge.llm.base import LLMRequest, ProviderError, ProviderUncertain, cost_usd
from forge.llm.openrouter_provider import OpenRouterProvider, openrouter_model
from forge.review import online as online_review

SCHEMA = {"type": "object", "properties": {"x": {"type": "integer"}}, "required": ["x"], "additionalProperties": False}


class Resp:
    def __init__(self, status, body, headers=None):
        self.status_code, self._body, self.headers = status, body, headers or {}
        self.text = json.dumps(body)

    def json(self):
        return self._body


class FakeHTTP:
    def __init__(self, *responses):
        self.responses, self.sent = list(responses), []

    def post(self, url, headers=None, data=None, timeout=None):
        self.sent.append({"url": url, "headers": headers, "body": json.loads(data)})
        r = self.responses.pop(0)
        if isinstance(r, Exception):
            raise r
        return r


def ok(content, cost=0.0123, finish="stop", annotations=None, searches=None):
    usage = {"prompt_tokens": 1200, "completion_tokens": 300, "cost": cost,
             "completion_tokens_details": {"reasoning_tokens": 120}}
    if searches is not None:
        usage["server_tool_use_details"] = {"web_search_requests": searches}
    msg = {"role": "assistant", "content": content}
    if annotations:
        msg["annotations"] = annotations
    return Resp(200, {"id": "gen-abc", "model": "anthropic/claude-opus-5.5",
                      "choices": [{"message": msg, "finish_reason": finish}], "usage": usage})


def req(schema=SCHEMA, tools=(), model="claude-opus-5-5", effort="high"):
    return LLMRequest(request_id="rq-1", role="verifier", model=model, effort=effort, max_tokens=4000,
                      system="be careful", user="check this", schema=schema, tools=list(tools))


def provider(http, **settings):
    return OpenRouterProvider(settings={"require_parameters": True, "web_engine": "native", **settings},
                              api_key="sk-or-test", session=http)


def test_model_names():
    assert openrouter_model("claude-opus-5-5") == "anthropic/claude-opus-5.5"
    assert openrouter_model("claude-sonnet-5-5") == "anthropic/claude-sonnet-5.5"
    assert openrouter_model("claude-sonnet-5") == "anthropic/claude-sonnet-5"
    assert openrouter_model("anthropic/claude-opus-5.5:nitro") == "anthropic/claude-opus-5.5:nitro"


def test_structured_request_and_exact_cost():
    http = FakeHTTP(ok('```json\n{"x": 3}\n```'))
    resp = provider(http).complete(req())
    sent = http.sent[0]
    assert sent["url"] == "https://openrouter.ai/api/v1/chat/completions"
    assert sent["headers"]["Authorization"] == "Bearer sk-or-test"
    body = sent["body"]
    assert body["model"] == "anthropic/claude-opus-5.5" and body["max_tokens"] == 4000
    assert body["messages"] == [{"role": "system", "content": "be careful"}, {"role": "user", "content": "check this"}]
    assert body["reasoning"] == {"effort": "high"}
    assert body["response_format"]["json_schema"] == {"name": "output", "strict": True, "schema": SCHEMA}
    assert body["provider"] == {"require_parameters": True} and "plugins" not in body
    assert resp.text == '{"x": 3}' and resp.provider_request_id == "gen-abc"
    assert resp.usage["input_tokens"] == 1200 and resp.usage["reasoning_tokens"] == 120
    # The ledger charges OpenRouter's reported cost, not a token-price estimate.
    assert cost_usd(resp.usage, {"input": 100.0, "output": 100.0}) == pytest.approx(0.0123)


def test_truncation_and_free_text():
    resp = provider(FakeHTTP(ok("partial", finish="length"))).complete(req(schema=None))
    assert resp.stop_reason == "max_tokens" and resp.text == "partial"


def test_web_search_becomes_the_web_plugin_and_citations_become_evidence():
    tools = online_review.tools({"max_searches": 4, "max_fetches": 2, "tool_version": "20250305",
                                 "blocked_domains": ["spam.example"]})
    ann = [{"type": "url_citation", "url_citation": {"url": "https://www.example.org/p/1/", "title": "Problem 1",
                                                     "content": "Determine all n such that ...", "start_index": 0, "end_index": 5}},
           {"type": "url_citation", "url_citation": {"url": "https://example.org/p/1", "title": "Problem 1"}},
           {"type": "url_citation", "url_citation": {"url": "https://other.net/x", "title": "Other"}}]
    http = FakeHTTP(ok("Report.\nVERDICT: none", annotations=ann, searches=3))
    resp = provider(http, web_max_results=7).complete(req(schema=None, tools=tools))
    body = http.sent[0]["body"]
    assert body["plugins"] == [{"id": "web", "max_results": 7, "engine": "native", "exclude_domains": ["spam.example"]}]
    assert body["web_search_options"] == {"search_context_size": "medium"} and "response_format" not in body
    ev = resp.evidence
    assert [r["url"] for r in ev["results"]] == ["https://www.example.org/p/1/", "https://other.net/x"]
    assert ev["fetched"] == [{"url": "https://www.example.org/p/1/", "title": "Problem 1", "text": "Determine all n such that ..."}]
    assert ev["searches_billed"] == 3 and online_review.searches_executed(ev) == 3


@pytest.mark.parametrize("status, body, headers, kind, fatal, retryable", [
    (402, {"error": {"code": 402, "message": "Insufficient credits", "metadata": {"limit_source": "openrouter_credits"}}}, {}, ProviderError, True, False),
    (402, {"error": {"code": 402, "message": "busy", "metadata": {"limit_source": "openrouter_in_flight_budget"}}}, {"Retry-After": "3"}, ProviderError, False, True),
    (401, {"error": {"code": 401, "message": "bad key"}}, {}, ProviderError, True, False),
    (404, {"error": {"code": 404, "message": "No endpoints found that support the requested parameters"}}, {}, ProviderError, True, False),
    (429, {"error": {"code": 429, "message": "rate limited"}}, {"Retry-After": "7"}, ProviderError, False, True),
    (502, {"error": {"code": 502, "message": "upstream"}}, {}, ProviderError, False, True),
    (400, {"error": {"code": 400, "message": "bad request"}}, {}, ProviderError, False, False),
])
def test_errors(status, body, headers, kind, fatal, retryable):
    with pytest.raises(kind) as e:
        provider(FakeHTTP(Resp(status, body, headers))).complete(req())
    assert e.value.fatal == fatal and e.value.retryable == retryable
    if headers.get("Retry-After"):
        assert e.value.retry_after == float(headers["Retry-After"])


def test_timeouts_are_possibly_billed():
    with pytest.raises(ProviderUncertain):
        provider(FakeHTTP(requests.Timeout("read timed out"))).complete(req())
    with pytest.raises(ProviderUncertain):
        provider(FakeHTTP(Resp(200, {"choices": [{"message": {"content": ""}, "finish_reason": "error"}]}))).complete(req())


def test_missing_key_is_reported_plainly(monkeypatch):
    monkeypatch.delenv("OPENROUTER_API_KEY", raising=False)
    with pytest.raises(ProviderError) as e:
        OpenRouterProvider(settings={})
    assert e.value.fatal and "OPENROUTER_API_KEY" in str(e.value)


def test_default_configuration_is_the_openrouter_pilot(root):
    cfg = load_config(root)
    assert cfg.data["model"]["provider"] == "openrouter" and cfg.data["profile"] == "pilot"
    assert cfg.data["budget"]["monthly_ceiling_usd"] <= 25
    for role in ("setter", "verifier", "solver", "originality", "calibrator"):
        assert cfg.role_settings(role)["model"] == "claude-opus-5-5"          # judgments that decide acceptance
    for role in ("triage", "prober", "searcher", "online_judge", "ablation"):
        assert cfg.role_settings(role)["model"] == "claude-sonnet-5-5"


def test_full_run_through_openrouter_with_a_fake_server(workdir, monkeypatch):
    """A whole fixture candidate through the real OpenRouter code path, answers taken from the
    dev-combo transcripts. The ledger must record OpenRouter's reported cost for every call."""
    from forge.demo import fixture_config, new_fixture_dev, prepare
    from forge.runner import Run
    from forge.util import read_jsonl
    tdir = workdir / "fixtures" / "transcripts"
    mine = {s.parent.name: json.loads(s.read_text())["output"] for s in (tdir / "mine").glob("*/miner.json")}
    steps = {f.stem: json.loads(f.read_text()) for f in (tdir / "dev-combo").glob("*.json")}

    class Server:
        def __init__(self):
            self.n = 0

        def post(self, url, headers=None, data=None, timeout=None):
            body = json.loads(data)
            self.n += 1
            user = body["messages"][1]["content"]
            if "Solution (" in user and "--------" in user:                 # miner
                sid = next(k for k in mine if any(c["move"][:20] in json.dumps(mine[k]) for c in mine[k]["cards"]))
                return ok(json.dumps(mine.pop(sid)), cost=0.001)
            step = self.step(body)
            out = steps[step]["output"]
            if "plugins" in body:
                ann = [{"type": "url_citation", "url_citation": {"url": r["url"], "title": r["title"]}}
                       for r in steps[step]["evidence"]["results"]]
                return ok(out["text"], cost=0.05, annotations=ann, searches=steps[step]["evidence"]["searches_billed"])
            return ok(json.dumps(out), cost=0.01)

        def step(self, body):
            sys_prompt, user = body["messages"][0]["content"], body["messages"][1]["content"]
            if "start of a workshop session" in sys_prompt:
                return "setter-plan"
            if "continuing a problem-setting workshop" in sys_prompt:
                return "setter-final-1" if "Experiment rounds remaining: 1" in user else "setter-final-2"
            for key, name in (("refereeing a proposed", "verifier"), ("strong olympiad contestant", "solver"),
                              ("checking a newly composed olympiad problem for originality", "originality"),
                              ("already public. The collection", "prior-art-search"),
                              ("second reader of an online prior-art", "prior-art-judge"),
                              ("stress-testing a proposed", "ablation")):
                if key in sys_prompt:
                    return name
            return "calibrator-1" if "seat 1" in user else "calibrator-2"

    server = Server()
    monkeypatch.setenv("OPENROUTER_API_KEY", "sk-or-test")
    cfg = fixture_config(workdir, workdir / "out")
    cfg.data["model"]["provider"] = "openrouter"
    from forge.llm.openrouter_provider import OpenRouterProvider
    prov = OpenRouterProvider(settings=cfg.data["openrouter"], session=server)
    run = Run(cfg, kind="test", max_cost_usd=5.0, provider=prov, log=lambda s: None)
    cand = run.process(new_fixture_dev(run, "dev-combo", prepare(run)))
    rec = run.close("completed")
    assert cand["status"] == "accepted", cand.get("decision", {}).get("reasons")
    ledger = [e for f in (workdir / "out" / "state" / "ledger").glob("*.jsonl") for e in read_jsonl(f)]
    costs = sorted(round(e["cost_usd"], 4) for e in ledger if e["event"] == "completed")
    assert set(costs) <= {0.001, 0.01, 0.05} and costs.count(0.05) == 1
    assert rec["spent_usd"] == pytest.approx(sum(costs))


def test_shelve_and_reopen(workdir, capsys):
    from forge import cli
    from forge.demo import fixture_config, new_fixture_dev, prepare
    from forge.llm.replay import ReplayProvider
    from forge.runner import Run
    cfg = fixture_config(workdir, workdir / "out")
    run = Run(cfg, kind="test", max_cost_usd=5.0, provider=ReplayProvider(workdir), log=lambda s: None)
    cand = new_fixture_dev(run, "dev-combo", prepare(run))
    cand["stage"] = "prior_art"
    run.store.save_candidate(cand)
    run.close("completed")
    toml = (workdir / "forge.toml").read_text().replace('state = "state"', 'state = "out/state"') \
        .replace('failed = "failed_attempts"', 'failed = "out/failed_attempts"')
    (workdir / "forge.toml").write_text(toml)
    assert cli.main(["shelve", cand["id"], "--reason", "saving credits"]) == 0
    shelved = json.loads((workdir / "out" / "state" / "candidates" / f"{cand['id']}.json").read_text())
    assert shelved["status"] == "quarantined" and shelved["shelved_stage"] == "prior_art"
    review = (workdir / "out" / "failed_attempts" / "quarantined" / cand["id"] / "review.md").read_text()
    assert "shelved by the owner" in review and f"`forge reopen {cand['id']}` restarts it at stage `prior_art`" in review
    assert cli.main(["reopen", cand["id"]]) == 0
    back = json.loads((workdir / "out" / "state" / "candidates" / f"{cand['id']}.json").read_text())
    assert back["status"] == "pending" and back["stage"] == "prior_art" and "shelved_stage" not in back


def test_estimate_uses_live_history_and_rescales_models(workdir, capsys, monkeypatch):
    from forge.estimate import role_costs, session_estimate
    from forge.util import append_jsonl
    monkeypatch.setenv("FORGE_PROFILE", "pilot")                  # ablation runs on Sonnet in the pilot
    cfg = load_config(workdir)
    led = workdir / "led"
    for i, (role, model, cost) in enumerate([("verifier", "claude-opus-5-5", 0.08), ("verifier", "claude-opus-5-5", 0.12),
                                             ("ablation", "claude-opus-5-5", 0.06)]):
        append_jsonl(led / "2026-12.jsonl", {"event": "issued", "request_id": f"r{i}", "role": role, "model": model})
        append_jsonl(led / "2026-12.jsonl", {"event": "completed", "request_id": f"r{i}", "cost_usd": cost, "usage": {}})
    r = role_costs(cfg, led)
    assert r["verifier"]["usd"] == pytest.approx(0.10) and r["verifier"]["source"] == "past live runs"
    assert r["ablation"]["model"] == "claude-sonnet-5-5" and r["ablation"]["usd"] == pytest.approx(0.03)   # half the price
    assert r["triage"]["source"] == "rough default"
    est = session_estimate(cfg, led)
    assert 0 < est["session_low"] < est["session_high"]
