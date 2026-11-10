"""Live provider: Claude through the official Anthropic SDK (streaming, adaptive thinking,
structured JSON output).

The Messages API offers no idempotency key, so `supports_idempotency` is False: a request whose
response never arrived is treated as possibly billed by the ledger (see forge/budget.py).
SDK retries are disabled; forge/llm/calls.py owns retries so that every attempt is budgeted.
"""
from __future__ import annotations

from .base import LLMRequest, LLMResponse, ProviderError, ProviderRefusal, ProviderUncertain

FALLBACK_BETA = "server-side-fallback-2026-07-01"


class AnthropicProvider:
    name = "anthropic"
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
        kwargs = dict(
            model=req.model,
            max_tokens=req.max_tokens,
            system=req.system,
            messages=[{"role": "user", "content": req.user}],
            thinking={"type": "adaptive"},
            output_config={"effort": req.effort, "format": {"type": "json_schema", "schema": req.schema}},
        )
        try:
            if self.refusal_fallbacks:
                stream_cm = self.client.beta.messages.stream(betas=[FALLBACK_BETA], fallbacks="default", **kwargs)
            else:
                stream_cm = self.client.messages.stream(**kwargs)
            with stream_cm as stream:
                msg = stream.get_final_message()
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

        usage = msg.usage.to_dict() if hasattr(msg.usage, "to_dict") else dict(msg.usage)
        usage = {k: v for k, v in usage.items() if isinstance(v, int)}
        if msg.stop_reason == "refusal":
            raise ProviderRefusal(str(getattr(msg, "stop_details", "") or "refused"))
        text = next((b.text for b in msg.content if b.type == "text"), "")
        return LLMResponse(
            text=text,
            usage=usage,
            stop_reason=msg.stop_reason or "",
            provider_request_id=getattr(msg, "_request_id", "") or "",
            model_served=getattr(msg, "model", req.model),
        )
