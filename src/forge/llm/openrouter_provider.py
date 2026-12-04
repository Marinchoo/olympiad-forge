"""OpenRouter provider: Claude models through OpenRouter's chat completions API (raw HTTP).

Mapping from a forge request:
  model           claude-opus-5-5 -> anthropic/claude-opus-5.5 (a name containing "/" is used as is)
  effort          reasoning: {"effort": ...}
  schema          response_format json_schema (strict); provider.require_parameters keeps the request on
                  endpoints that actually enforce it. The reply is still validated by forge.
  web tools       plugins: [{"id": "web", "engine": ..., "max_results": ...}]; the citations come back
                  as message.annotations and become the search evidence used by the review gates
  cost            usage.cost is OpenRouter's exact charge for the request; the ledger records it
                  instead of an estimate

Errors: 402 means out of credits (or the key's spending cap); it stops the run without retrying.
A timeout or dropped connection may have been billed, so it is reported as uncertain.
Credentials: OPENROUTER_API_KEY in the environment.
"""
from __future__ import annotations

import json
import os
import re

import requests

from .base import LLMRequest, LLMResponse, ProviderError, ProviderRefusal, ProviderUncertain
from .evidence import norm_url

API = "https://openrouter.ai/api/v1"


def openrouter_model(name: str) -> str:
    """claude-opus-5-5 -> anthropic/claude-opus-5.5; claude-fable-5-2 -> anthropic/claude-fable-5.2."""
    if "/" in name:
        return name
    m = re.fullmatch(r"(claude-[a-z]+)-(\d+)(?:-(\d+))?", name)
    if not m:
        return f"anthropic/{name}"
    return f"anthropic/{m.group(1)}-{m.group(2)}" + (f".{m.group(3)}" if m.group(3) else "")


def _fence_free(text: str) -> str:
    """Strip a ```json fence if a model wrapped its JSON in one."""
    t = (text or "").strip()
    m = re.fullmatch(r"```(?:json)?\s*(.*?)\s*```", t, re.S)
    return m.group(1) if m else t


class OpenRouterProvider:
    name = "openrouter"
    can_open_pages = False   # the web plugin returns result titles and excerpts only
    supports_idempotency = False

    def __init__(self, settings: dict | None = None, api_key: str | None = None, session=None, timeout_s: float = 1800.0):
        self.settings = settings or {}
        self.api_key = api_key if api_key is not None else os.environ.get("OPENROUTER_API_KEY", "")
        if not self.api_key:
            raise ProviderError("no usable OpenRouter credentials: set OPENROUTER_API_KEY in your shell", fatal=True)
        self.http = session or requests.Session()
        self.timeout = timeout_s

    def _headers(self) -> dict:
        return {"Authorization": f"Bearer {self.api_key}", "Content-Type": "application/json",
                "X-OpenRouter-Title": "olympiad-forge"}

    def body(self, req: LLMRequest) -> dict:
        body: dict = {
            "model": openrouter_model(req.model),
            "max_tokens": req.max_tokens,
            "messages": [{"role": "system", "content": req.system}, {"role": "user", "content": req.user}],
            "reasoning": {"effort": req.effort},
        }
        provider: dict = {}
        if self.settings.get("providers"):
            provider["order"] = list(self.settings["providers"])
        if req.schema is not None:
            body["response_format"] = {"type": "json_schema",
                                       "json_schema": {"name": "output", "strict": True, "schema": req.schema}}
            if self.settings.get("require_parameters", True):
                provider["require_parameters"] = True
        if provider:
            body["provider"] = provider
        web = next((t for t in req.tools if str(t.get("type", "")).startswith("web_search")), None)
        if web is not None:
            plugin: dict = {"id": "web", "max_results": int(self.settings.get("web_max_results", 5))}
            engine = self.settings.get("web_engine", "native")
            if engine:
                plugin["engine"] = engine
            if web.get("blocked_domains"):
                plugin["exclude_domains"] = list(web["blocked_domains"])
            body["plugins"] = [plugin]
            if engine == "native":
                body["web_search_options"] = {"search_context_size": self.settings.get("web_context_size", "medium")}
        return body

    def complete(self, req: LLMRequest) -> LLMResponse:
        body = self.body(req)
        try:
            resp = self.http.post(f"{API}/chat/completions", headers=self._headers(), data=json.dumps(body),
                                  timeout=self.timeout)
        except requests.Timeout as e:
            raise ProviderUncertain(f"timeout: {e}") from e
        except requests.ConnectionError as e:
            raise ProviderUncertain(f"connection error: {e}") from e
        try:
            data = resp.json()
        except ValueError:
            data = {}
        if resp.status_code != 200 or "error" in data:
            self._raise(resp, data)
        choice = (data.get("choices") or [{}])[0]
        msg = choice.get("message") or {}
        finish = choice.get("finish_reason") or choice.get("native_finish_reason") or ""
        if finish == "error":
            raise ProviderUncertain(f"generation failed mid-response: {json.dumps(choice)[:300]}")
        if finish in ("content_filter",) or msg.get("refusal"):
            raise ProviderRefusal(msg.get("refusal") or "content filter")
        usage = self._usage(data.get("usage") or {})
        text = msg.get("content") or ""
        if isinstance(text, list):          # some providers return content parts
            text = "".join(p.get("text", "") for p in text if isinstance(p, dict))
        evidence = self._evidence(msg, usage) if req.tools else {}
        return LLMResponse(
            text=_fence_free(text) if req.schema is not None else text,
            usage=usage,
            stop_reason="max_tokens" if finish == "length" else (finish or "end_turn"),
            provider_request_id=data.get("id", ""),
            model_served=data.get("model", openrouter_model(req.model)),
            evidence=evidence,
        )

    @staticmethod
    def _usage(raw: dict) -> dict:
        usage = {"input_tokens": int(raw.get("prompt_tokens") or 0), "output_tokens": int(raw.get("completion_tokens") or 0)}
        details = raw.get("completion_tokens_details") or {}
        if details.get("reasoning_tokens") is not None:
            usage["reasoning_tokens"] = int(details["reasoning_tokens"])
        prompt_details = raw.get("prompt_tokens_details") or {}
        if prompt_details.get("cached_tokens"):
            usage["cached_tokens"] = int(prompt_details["cached_tokens"])
        tools = raw.get("server_tool_use_details") or raw.get("server_tool_use") or {}
        if isinstance(tools.get("web_search_requests"), int):
            usage["web_search_requests"] = tools["web_search_requests"]
        if raw.get("cost") is not None:
            # OpenRouter's exact charge. cost_usd() uses it in place of a token-price estimate.
            usage["cost_usd_micros"] = int(round(float(raw["cost"]) * 1_000_000))
        return usage

    @staticmethod
    def _evidence(msg: dict, usage: dict) -> dict:
        results, fetched = {}, {}
        for a in msg.get("annotations") or []:
            cite = a.get("url_citation") or {}
            url = cite.get("url")
            if not url:
                continue
            key = norm_url(url)
            results.setdefault(key, {"url": url, "title": cite.get("title", "")})
            if cite.get("content"):
                # The cited page excerpt is compared with the candidate like a fetched page.
                entry = fetched.setdefault(key, {"url": url, "title": cite.get("title", ""), "text": ""})
                entry["text"] = (entry["text"] + "\n\n" + cite["content"]).strip()
        return {"queries": [], "results": list(results.values()), "fetched": list(fetched.values()), "cited": [],
                "errors": [], "searches_billed": int(usage.get("web_search_requests") or 0)}

    @staticmethod
    def _raise(resp, data: dict):
        err = data.get("error") or {}
        code = int(err.get("code") or resp.status_code or 0)
        meta = err.get("metadata") or {}
        message = f"OpenRouter {code}: {err.get('message') or resp.text[:300]}"
        source = meta.get("limit_source", "")
        retry_after = 0.0
        try:
            retry_after = float(resp.headers.get("Retry-After", "0") or 0)
        except (TypeError, ValueError):
            pass
        if code == 402 and source == "openrouter_in_flight_budget":
            raise ProviderError(message + " (in-flight budget; retrying)", retryable=True, retry_after=retry_after)
        if code == 402:
            raise ProviderError(message + " - out of OpenRouter credits or over the key's spending limit", fatal=True)
        if code in (401, 403):
            raise ProviderError(message, fatal=True)
        if code == 404 or (code == 400 and "require_parameters" in message.lower()):
            raise ProviderError(message + " (no endpoint supports this request; check the model name, or set "
                                          "[openrouter] require_parameters = false)", fatal=True)
        if code in (408, 429, 502, 503, 524, 529) or code >= 500:
            raise ProviderError(message, retryable=True, retry_after=retry_after)
        raise ProviderError(message)


def key_info(api_key: str | None = None, session=None) -> dict:
    """What OpenRouter reports about the key: spending limit, remaining, usage."""
    key = api_key if api_key is not None else os.environ.get("OPENROUTER_API_KEY", "")
    http = session or requests
    resp = http.get(f"{API}/key", headers={"Authorization": f"Bearer {key}"}, timeout=30)
    resp.raise_for_status()
    return resp.json().get("data", {})
