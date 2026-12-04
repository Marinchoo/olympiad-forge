"""Resumable, budgeted model calls.

Order of operations for one call:
  1. derive a stable request id from the request content;
  2. if a saved result exists, reuse it (no cost);
  3. reserve the worst-case cost in the ledger (`issued`) -> may raise BudgetExhausted;
  4. send; 5. save the result file; 6. settle the ledger with the actual cost.
A crash between 3 and 6 leaves an `issued` record that the next run converts to `uncertain`.
"""
from __future__ import annotations

import json
import time
from pathlib import Path
from typing import Callable

from ..budget import Ledger
from ..util import fault_point, now_iso, read_json, sha256_text, short_hash, write_json
from .base import (LLMRequest, Provider, ProviderError, ProviderRefusal, ProviderUncertain, cost_usd,
                   estimate_tokens)


class RequestFailed(Exception):
    """The call produced no usable result for a reason that will not go away by itself."""


class RequestTruncated(RequestFailed):
    """The reply hit its output limit before it was complete (billed, unusable)."""

    def __init__(self, message: str, max_tokens: int):
        super().__init__(message)
        self.max_tokens = max_tokens


class ProviderUnavailable(Exception):
    """Credentials, permissions or credit are missing: the run must stop; candidates are not at fault."""


class RequestUnresolved(Exception):
    """The attempt limit for this request was reached with its outcome still unknown."""


def validate(obj, schema: dict, path: str = "$") -> list[str]:
    """Minimal JSON-schema check (types, required, enum) for replayed and live outputs alike."""
    errs: list[str] = []
    t = schema.get("type")
    if t == "object":
        if not isinstance(obj, dict):
            return [f"{path}: expected object"]
        for k in schema.get("required", []):
            if k not in obj:
                errs.append(f"{path}.{k}: missing")
        for k, sub in schema.get("properties", {}).items():
            if k in obj:
                errs += validate(obj[k], sub, f"{path}.{k}")
    elif t == "array":
        if not isinstance(obj, list):
            return [f"{path}: expected array"]
        for i, item in enumerate(obj):
            errs += validate(item, schema.get("items", {}), f"{path}[{i}]")
    elif t == "string":
        if not isinstance(obj, str):
            errs.append(f"{path}: expected string")
        elif "enum" in schema and obj not in schema["enum"]:
            errs.append(f"{path}: {obj!r} not in {schema['enum']}")
    elif t == "boolean":
        if not isinstance(obj, bool):
            errs.append(f"{path}: expected boolean")
    elif t in ("number", "integer"):
        if isinstance(obj, bool) or not isinstance(obj, (int, float)):
            errs.append(f"{path}: expected {t}")
    return errs


class ModelClient:
    def __init__(self, cfg, ledger: Ledger, provider: Provider, responses_dir: Path,
                 sleep: Callable[[float], None] = time.sleep):
        self.cfg = cfg
        self.ledger = ledger
        self.provider = provider
        self.dir = Path(responses_dir)
        self.sleep = sleep
        self.max_attempts = int(cfg.data["budget"]["max_attempts_per_request"])

    def request_id(self, role: str, settings: dict, prompt_version: str, system: str, user: str,
                   schema: dict | None, tools: list | None = None, key_salt: str = "") -> str:
        parts = [role, settings["model"], settings["effort"], prompt_version, sha256_text(system),
                 sha256_text(user), schema]
        if tools:                         # appended only when present, so older request ids stay valid
            parts.append(tools)
        if key_salt:
            parts.append({"salt": key_salt})
        return "rq-" + short_hash(*parts, n=20)

    def saved(self, request_id: str) -> dict | None:
        rec = read_json(self.dir / f"{request_id}.json")
        return rec if rec and rec.get("status") == "completed" else None

    DEFAULT_TRUNCATION_NOTE = ("\n\nYour previous reply to this request ran out of room before it was complete. "
                               "Keep your reasoning focused and your answer as brief as the task allows.")

    def call(self, *, truncation_note: str | None = None, **kw) -> dict:
        """Make a model call; if the reply is cut off at its output limit and the role has a retry limit
        configured ([model] truncation_retry), retry once with that limit and a request for brevity.

        The model's reasoning counts against the output limit, so long writing calls (planning,
        sketches, write-ups) can run out before answering; in the pilot this cost two calls."""
        try:
            return self._call_once(**kw)
        except RequestTruncated as e:
            retry = int((self.cfg.data["model"].get("truncation_retry") or {}).get(kw["role"], 0))
            if retry <= e.max_tokens:
                raise
            meta = dict(kw.get("meta") or {})
            meta["step"] = (meta.get("step") or kw["role"]) + "-retry"
            return self._call_once(**{**kw, "user": kw["user"] + (truncation_note or self.DEFAULT_TRUNCATION_NOTE),
                                      "max_tokens": retry, "meta": meta})

    def _call_once(self, *, role: str, prompt_version: str, system: str, user: str, schema: dict | None,
                   meta: dict | None = None, sanitize: Callable[[dict], dict] | None = None,
                   tools: list | None = None, tool_reserve: dict | None = None,
                   sanitize_evidence: Callable[[dict], dict] | None = None, key_salt: str = "",
                   max_tokens: int | None = None) -> dict:
        """Return {"output": parsed JSON (or {"text": ...} when schema is None), "evidence": {...},
        "request_id": ..., "reused": bool, "cost_usd": float}.

        Saved results are reused whenever the same request is made again. For reviews that is
        right (the same proof deserves the same verdict). For creative calls it is wrong across
        candidates: two candidates with the same seed would get the same saved plan and become the
        same problem. `key_salt` (the candidate id) keeps such calls apart while still letting a
        resumed candidate find its own results.

        `tool_reserve` = {"input_tokens": n, "searches": k}: the most the provider-side tools may add
        to this request, reserved up front like everything else."""
        meta = dict(meta or {})
        settings = dict(self.cfg.role_settings(role))
        if max_tokens:
            settings["max_output_tokens"] = int(max_tokens)
        rid = self.request_id(role, settings, prompt_version, system, user, schema, tools, key_salt)
        hit = self.saved(rid)
        if hit is not None:
            return {"output": hit["output"], "evidence": hit.get("evidence", {}), "request_id": rid,
                    "reused": True, "cost_usd": 0.0}

        price = {**self.cfg.price(settings["model"]),
                 "web_search": float(self.cfg.data["model"].get("web_search_usd_per_search", 0.01))}
        reserve = tool_reserve or {}
        worst = ((estimate_tokens(system + user) + reserve.get("input_tokens", 0)) * price["input"]
                 + settings["max_output_tokens"] * price["output"]) / 1_000_000 \
            + reserve.get("searches", 0) * price["web_search"]
        req = LLMRequest(request_id=rid, role=role, model=settings["model"], effort=settings["effort"],
                         max_tokens=settings["max_output_tokens"], system=system, user=user, schema=schema,
                         meta=meta, tools=list(tools or []))
        ledger_meta = {"role": role, "model": settings["model"], "prompt_version": prompt_version,
                       "candidate_id": meta.get("candidate_id", ""), "stage": meta.get("stage", "")}
        backoff = 2.0
        while True:
            if self.ledger.attempts(rid) >= self.max_attempts:
                raise RequestUnresolved(
                    f"{rid} ({role}) reached {self.max_attempts} attempts without a saved result")
            self.ledger.reserve(rid, worst, ledger_meta)       # may raise BudgetExhausted
            fault_point("after_issue")
            try:
                resp = self.provider.complete(req)
            except ProviderUncertain as e:
                self.ledger.mark_uncertain(rid, str(e))
                self.sleep(backoff)
                backoff *= 2
                continue
            except ProviderRefusal as e:
                self.ledger.fail(rid, f"refusal: {e}")
                raise RequestFailed(f"model declined the request: {e}") from e
            except ProviderError as e:
                self.ledger.fail(rid, str(e))
                if e.fatal:
                    raise ProviderUnavailable(str(e)) from e
                if e.retryable:
                    self.sleep(min(max(backoff, e.retry_after), 120.0))
                    backoff *= 2
                    continue
                raise RequestFailed(str(e)) from e
            except Exception as e:
                # Anything unforeseen: we cannot tell whether the request went out, so the
                # reservation stays charged rather than silently in flight.
                self.ledger.mark_uncertain(rid, f"unexpected {type(e).__name__}: {e}")
                raise RequestFailed(f"unexpected provider failure: {type(e).__name__}: {e}") from e

            fault_point("after_provider_before_save")
            # If a refusal fallback served the request, bill at that model's configured price.
            served_price = {**price, **self.cfg.data["model"]["pricing"].get(resp.model_served, {})}
            spent = cost_usd(resp.usage, served_price)
            if resp.stop_reason == "max_tokens":
                self.ledger.fail(rid, "output truncated at max_tokens", cost_usd=spent)
                raise RequestTruncated(f"{role} output truncated at max_tokens ({settings['max_output_tokens']})",
                                       settings["max_output_tokens"])
            if schema is None:
                output = {"text": resp.text}
            else:
                try:
                    output = json.loads(resp.text)
                except json.JSONDecodeError as e:
                    self.ledger.fail(rid, f"invalid JSON: {e}", cost_usd=spent)
                    raise RequestFailed(f"{role} returned invalid JSON: {e}") from e
                problems = validate(output, schema)
                if problems:
                    self.ledger.fail(rid, "schema mismatch: " + "; ".join(problems[:5]), cost_usd=spent)
                    raise RequestFailed(f"{role} output does not match its schema: {problems[:5]}")
            stored = sanitize(output) if sanitize else output
            evidence = sanitize_evidence(resp.evidence) if sanitize_evidence else resp.evidence
            write_json(self.dir / f"{rid}.json", {
                "status": "completed", "request_id": rid, "role": role, "prompt_version": prompt_version,
                "model": settings["model"], "model_served": resp.model_served, "effort": settings["effort"],
                "provider": self.provider.name, "provider_request_id": resp.provider_request_id,
                "usage": resp.usage, "cost_usd": round(spent, 6), "at": now_iso(),
                "candidate_id": meta.get("candidate_id", ""), "stage": meta.get("stage", ""),
                "step": meta.get("step", ""), "input_sha256": sha256_text(system + "\n" + user),
                "output": stored, "evidence": evidence,
            })
            fault_point("after_save_before_settle")
            self.ledger.settle(rid, spent, resp.usage)
            return {"output": output, "evidence": evidence, "request_id": rid, "reused": False, "cost_usd": spent}
