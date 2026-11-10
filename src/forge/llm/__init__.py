from .base import (LLMRequest, LLMResponse, Provider, ProviderError, ProviderRefusal,  # noqa: F401
                   ProviderUncertain)
from .calls import ModelClient, ProviderUnavailable, RequestFailed, RequestUnresolved  # noqa: F401


def make_provider(cfg, **kwargs):
    name = cfg.data["model"]["provider"]
    if name == "replay":
        from .replay import ReplayProvider
        return ReplayProvider(cfg.root, **kwargs)
    if name == "anthropic":
        from .anthropic_provider import AnthropicProvider
        return AnthropicProvider(refusal_fallbacks=cfg.data["model"].get("refusal_fallbacks", True))
    raise ValueError(f"unknown model provider {name!r}")
