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
        self.client = anthropic.Anthropic(max_retries=0, timeout=timeout_s)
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
        except a.APITimeoutError as e:
            raise ProviderUncertain(f"timeout: {e}") from e
        except a.APIConnectionError as e:
            # The connection may have dropped after the request was accepted.
            raise ProviderUncertain(f"connection error: {e}") from e
        except a.RateLimitError as e:
            raise ProviderError(f"rate limited: {e}", retryable=True) from e
        except (a.AuthenticationError, a.PermissionDeniedError, a.NotFoundError, a.BadRequestError) as e:
            raise ProviderError(f"{type(e).__name__}: {e}", retryable=False) from e
        except a.APIStatusError as e:
            if e.status_code >= 500:
                # A 5xx can arrive after generation started; treat it as possibly billed.
                raise ProviderUncertain(f"server error {e.status_code}: {e}") from e
            raise ProviderError(f"API error {e.status_code}: {e}", retryable=False) from e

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
