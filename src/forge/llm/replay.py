"""Offline provider that replays scripted transcripts.

Used by tests, `forge demo` and `forge controls`. A transcript directory holds one JSON file per
pipeline step (`setter-plan.json`, `verify.json`, ...). The replayed text plays the part of the
model; every decision is still taken by the real review code acting on that text. Results obtained
this way are fixture results, never evidence about a live model.

`script` lets in-process tests inject provider behaviour (errors, timeouts) for specific calls.
"""
from __future__ import annotations

import json
from pathlib import Path
from typing import Callable

from .base import LLMRequest, LLMResponse, ProviderError, estimate_tokens


class ReplayProvider:
    name = "replay"
    can_open_pages = True
    supports_idempotency = False

    def __init__(self, root: Path, script: Callable[[LLMRequest, int], LLMResponse | None] | None = None):
        self.root = Path(root)
        self.script = script
        self.calls: list[LLMRequest] = []

    def complete(self, req: LLMRequest) -> LLMResponse:
        self.calls.append(req)
        if self.script is not None:
            out = self.script(req, len(self.calls))
            if out is not None:
                return out
        transcript = req.meta.get("transcript")
        step = req.meta.get("step", req.role)
        if not transcript:
            raise ProviderError(
                f"replay provider has no transcript for candidate {req.meta.get('candidate_id')} "
                f"(step {step}); set [model] provider = \"anthropic\" for live runs", retryable=False)
        path = self.root / transcript / f"{step}.json"
        if not path.exists():
            raise ProviderError(f"replay transcript missing: {path}", retryable=False)
        data = json.loads(path.read_text(encoding="utf-8"))
        output = data.get("output", data)
        text = output["text"] if req.schema is None else json.dumps(output, ensure_ascii=False)
        usage = data.get("usage") or {
            "input_tokens": estimate_tokens(req.system + req.user),
            "output_tokens": estimate_tokens(text),
        }
        return LLMResponse(text=text, usage=usage, provider_request_id=f"replay-{req.request_id}",
                           model_served=f"replay:{req.model}", evidence=data.get("evidence", {}))
