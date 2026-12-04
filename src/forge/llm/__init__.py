from .base import (LLMRequest, LLMResponse, Provider, ProviderError, ProviderRefusal,  # noqa: F401
                   ProviderUncertain)
from .calls import ModelClient, ProviderUnavailable, RequestFailed, RequestTruncated, RequestUnresolved  # noqa: F401


def make_provider(cfg, **kwargs):
    name = cfg.data["model"]["provider"]
    if name == "replay":
        from .replay import ReplayProvider
        return ReplayProvider(cfg.root, **kwargs)
    if name == "openrouter":
        from .openrouter_provider import OpenRouterProvider
        return OpenRouterProvider(settings=cfg.data.get("openrouter", {}))
    if name == "anthropic":
        from .anthropic_provider import AnthropicProvider
        return AnthropicProvider(refusal_fallbacks=cfg.data["model"].get("refusal_fallbacks", True))
    raise ValueError(f"unknown model provider {name!r}")


class NoCallsProvider:
    """For commands that must not spend anything (forge redecide): any model call is a bug."""
    name = "none"
    supports_idempotency = False

    def complete(self, req):
        raise ProviderError(f"{req.role} call attempted by a command that makes no model calls", fatal=True)
