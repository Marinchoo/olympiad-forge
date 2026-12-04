"""Live provider: Claude through the official Anthropic SDK (streaming, adaptive thinking,
structured JSON output).

The Messages API offers no idempotency key, so `supports_idempotency` is False: a request whose
response never arrived is treated as possibly billed by the ledger (see forge/budget.py).
SDK retries are disabled; forge/llm/calls.py owns retries so that every attempt is budgeted.
"""
from __future__ import annotations

from .base import LLMRequest, LLMResponse, ProviderError, ProviderRefusal, ProviderUncertain

FALLBACK_BETA = "server-side-fallback-2026-07-01"
MAX_PAUSED_TURNS = 4


class AnthropicProvider:
    name = "anthropic"
    can_open_pages = True
    supports_idempotency = False

    def __init__(self, refusal_fallbacks: bool = True, timeout_s: float = 1800.0):
        import anthropic

        self._anthropic = anthropic
        # Credentials are resolved by the SDK (ANTHROPIC_API_KEY, ANTHROPIC_AUTH_TOKEN, or a profile).
        try:
            self.client = anthropic.Anthropic(max_retries=0, timeout=timeout_s)
        except anthropic.AnthropicError as e:
            raise ProviderError(f"no usable Anthropic credentials: {e}", fatal=True) from e
        self.refusal_fallbacks = refusal_fallbacks

    def complete(self, req: LLMRequest) -> LLMResponse:
        a = self._anthropic
        output_config: dict = {"effort": req.effort}
        if req.schema is not None:
            output_config["format"] = {"type": "json_schema", "schema": req.schema}
        kwargs = dict(
            model=req.model,
            max_tokens=req.max_tokens,
            system=req.system,
            thinking={"type": "adaptive"},
            output_config=output_config,
        )
        if req.tools:
            kwargs["tools"] = req.tools
        messages: list = [{"role": "user", "content": req.user}]
        blocks: list = []                 # assistant content accumulated across paused turns
        usage_total: dict = {}
        try:
            for _turn in range(MAX_PAUSED_TURNS + 1):
                if self.refusal_fallbacks:
                    stream_cm = self.client.beta.messages.stream(betas=[FALLBACK_BETA], fallbacks="default",
                                                                 messages=messages, **kwargs)
                else:
                    stream_cm = self.client.messages.stream(messages=messages, **kwargs)
                with stream_cm as stream:
                    msg = stream.get_final_message()
                blocks.extend(msg.content)
                for key, value in _usage(msg).items():
                    usage_total[key] = usage_total.get(key, 0) + value
                if msg.stop_reason != "pause_turn":
                    break
                # A long server-tool turn paused: send the conversation back unchanged and the
                # server resumes where it stopped. No extra user message.
                messages = [{"role": "user", "content": req.user}, {"role": "assistant", "content": list(blocks)}]
        except TypeError as e:
            # The SDK raises a plain TypeError before sending anything when no credentials resolve.
            if "authentication" in str(e).lower():
                raise ProviderError(f"no usable Anthropic credentials: {e}", fatal=True) from e
            raise
        except a.APITimeoutError as e:
            raise ProviderUncertain(f"timeout: {e}") from e
        except a.APIConnectionError as e:
            # The connection may have dropped after the request was accepted.
            raise ProviderUncertain(f"connection error: {e}") from e
        except a.RateLimitError as e:
            retry_after = 0.0
            try:
                retry_after = float(e.response.headers.get("retry-after", "0") or 0)
            except (ValueError, AttributeError):
                pass
            raise ProviderError(f"rate limited: {e}", retryable=True, retry_after=retry_after) from e
        except (a.AuthenticationError, a.PermissionDeniedError, a.NotFoundError) as e:
            raise ProviderError(f"{type(e).__name__}: {e}", fatal=True) from e
        except a.BadRequestError as e:
            text = str(e).lower()
            out_of_credit = "credit balance" in text or "billing" in text
            raise ProviderError(f"BadRequestError: {e}", fatal=out_of_credit) from e
        except a.APIStatusError as e:
            # An HTTP error status means no message was produced, so nothing was billed.
            raise ProviderError(f"API error {e.status_code}: {e}", retryable=e.status_code >= 500) from e
        except a.APIError as e:
            # An error event in the middle of a stream: output may already have been generated.
            raise ProviderUncertain(f"stream error: {e}") from e

        if msg.stop_reason == "refusal":
            raise ProviderRefusal(str(getattr(msg, "stop_details", "") or "refused"))
        texts = [b.text for b in blocks if b.type == "text"]
        # With a schema the answer is one JSON text block; with tools the answer is prose that the
        # API splits into several text blocks around citations.
        text = (texts[-1] if texts else "") if req.schema is not None else "".join(texts)
        evidence = {}
        if req.tools:
            from .evidence import extract
            evidence = extract([b.to_dict() if hasattr(b, "to_dict") else dict(b) for b in blocks])
            evidence["searches_billed"] = usage_total.get("web_search_requests", 0)
        return LLMResponse(
            text=text,
            usage=usage_total,
            stop_reason=msg.stop_reason or "",
            provider_request_id=getattr(msg, "_request_id", "") or "",
            model_served=getattr(msg, "model", req.model),
            evidence=evidence,
        )


def _usage(msg) -> dict:
    raw = msg.usage.to_dict() if hasattr(msg.usage, "to_dict") else dict(msg.usage)
    usage = {k: v for k, v in raw.items() if isinstance(v, int) and not isinstance(v, bool)}
    tools = raw.get("server_tool_use") or {}
    for key in ("web_search_requests", "web_fetch_requests"):
        if isinstance(tools.get(key), int):
            usage[key] = tools[key]
    return usage
