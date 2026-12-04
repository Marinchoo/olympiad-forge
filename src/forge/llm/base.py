"""Provider-neutral request/response types and error classes."""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Protocol


@dataclass
class LLMRequest:
    request_id: str
    role: str
    model: str
    effort: str
    max_tokens: int
    system: str
    user: str
    schema: dict | None                         # None: free-text answer (used with server tools)
    meta: dict = field(default_factory=dict)   # candidate_id, stage, step, transcript (replay only)
    tools: list = field(default_factory=list)  # provider-side tools, e.g. web search


@dataclass
class LLMResponse:
    text: str
    usage: dict                 # {"input_tokens": int, "output_tokens": int}
    stop_reason: str = "end_turn"
    provider_request_id: str = ""
    model_served: str = ""
    # What provider-side tools actually did: searches run, result URLs, pages fetched.
    evidence: dict = field(default_factory=dict)


class ProviderError(Exception):
    """The provider definitely did not produce a billable result (HTTP 4xx/5xx, rate limit)."""

    def __init__(self, message: str, retryable: bool = False, fatal: bool = False, retry_after: float = 0.0):
        super().__init__(message)
        self.retryable = retryable
        self.fatal = fatal            # credentials, permissions, credit: no request can succeed right now
        self.retry_after = retry_after


class ProviderUncertain(Exception):
    """The request may have been processed and billed, but no result reached us (timeout, dropped
    connection). The caller keeps the reservation charged."""


class ProviderRefusal(Exception):
    """The model declined the request (stop_reason == 'refusal')."""


class Provider(Protocol):
    name: str
    # True only if re-sending the same request_id is guaranteed not to be billed twice.
    supports_idempotency: bool

    def complete(self, req: LLMRequest) -> LLMResponse: ...


def cost_usd(usage: dict, price: dict) -> float:
    if usage.get("cost_usd_micros") is not None:
        # The provider reported its exact charge (OpenRouter does): use it, not an estimate.
        return int(usage["cost_usd_micros"]) / 1_000_000
    inp = usage.get("input_tokens", 0) + usage.get("cache_creation_input_tokens", 0) \
        + usage.get("cache_read_input_tokens", 0)
    tokens = (inp * price["input"] + usage.get("output_tokens", 0) * price["output"]) / 1_000_000
    return tokens + usage.get("web_search_requests", 0) * price.get("web_search", 0.0)


def estimate_tokens(text: str) -> int:
    """Deliberately pessimistic (about 2.5 characters per token) so reservations over-cover."""
    return int(len(text) / 2.5) + 16


def to_jsonable(x: Any) -> Any:
    if hasattr(x, "to_dict"):
        return x.to_dict()
    return x
