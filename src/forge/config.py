"""Configuration loading (forge.toml) with defaults and a few derived helpers."""
from __future__ import annotations

import copy
import os
import tomllib
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

ROLES = ("miner", "setter", "verifier", "solver", "originality", "searcher", "online_judge", "ablation",
         "calibrator", "triage", "prober")
SUBJECTS = ("algebra", "combinatorics", "geometry", "number_theory")
ROUTES = ("single_idea", "combination", "exploration")

DEFAULTS: dict[str, Any] = {
    "paths": {"collection": "problems", "state": "state", "cache": ".cache", "failed": "failed_attempts"},
    "model": {
        "provider": "anthropic",
        "default": "claude-opus-5-5",
        "effort": "high",
        "max_output_tokens": 32000,
        "refusal_fallbacks": True,
        "web_search_usd_per_search": 0.01,
        "truncation_retry": {"setter": 80000},
        "roles": {},
        "pricing": {"claude-opus-5-5": {"input": 4.0, "output": 20.0}},
    },
    "budget": {
        "default_run_usd": 5.0,
        "monthly_ceiling_usd": 60.0,
        "max_attempts_per_request": 3,
        "parallel_calls": 2,
        "max_candidates_per_slot": 6,
    },
    "subjects": {s: 1.0 for s in SUBJECTS},
    "routes": {"single_idea": 0.45, "combination": 0.25, "exploration": 0.30},
    "workshop": {"max_experiment_rounds": 2, "experiment_timeout_s": 20, "max_revisions": 1, "max_repairs": 1,
                 "mode": "sessions"},
    "ideation": {"sketch_max_tokens": 64000, "sketches_after_truncation": 6,
                 "max_sketches": 20, "judges": 3, "min_interest": 6.0, "recognized_confidence": 0.5,
                 "probe_top": 4, "probe_searches": 4, "probe_fetches": 2, "select": 2,
                 "max_sessions_per_slot": 3, "min_elegance": 3.0},
    "review": {
        "hard_similarity": 0.80,
        "close_similarity": 0.50,
        "neighbors": 5,
        "calibrators": 2,
        "allow_lower_band_accept": True,
        "sibling_similarity": 0.75,
        "max_family_share": 0.25,
        "strict_originality": True,
        "online": {"enabled": True, "min_searches": 5, "max_searches": 12, "max_fetches": 6,
                   "fetch_max_tokens": 5000, "tool_version": "20250305", "fetch_tool_version": "20260209",
                   "blocked_domains": []},
    },
    "bands": [
        {"name": "regional", "description": "Regional level."},
        {"name": "national-easy", "description": "Easier national final problems."},
        {"name": "national-hard", "description": "Hard national final or IMO 1/4."},
        {"name": "imo-medium", "description": "IMO 2/5."},
        {"name": "imo-hard", "description": "IMO 3/6."},
    ],
    "scheduled": {
        "paused": False,
        "difficulty": "national-hard",
        "count": 2,
        "max_cost_usd": 4.0,
        "mine_cards": 4,
        "cron": "17 5 * * *",
    },
    "sources": {},
    "olympiad": {"syllabus": "", "standard": ""},
    "oeis": {"enabled": True, "auto_download": True},
    "openrouter": {"require_parameters": True, "web_engine": "native", "web_max_results": 5,
                   "web_context_size": "medium", "providers": []},
}


def _merge(base: dict, over: dict) -> dict:
    out = copy.deepcopy(base)
    for k, v in over.items():
        if isinstance(v, dict) and isinstance(out.get(k), dict):
            out[k] = _merge(out[k], v)
        else:
            out[k] = copy.deepcopy(v)
    return out


@dataclass
class Config:
    root: Path
    data: dict[str, Any] = field(default_factory=dict)

    # --- paths -------------------------------------------------------------------------------
    @property
    def collection_dir(self) -> Path:
        return self.root / self.data["paths"]["collection"]

    @property
    def state_dir(self) -> Path:
        return self.root / self.data["paths"]["state"]

    @property
    def failed_dir(self) -> Path:
        return self.root / self.data["paths"].get("failed", "failed_attempts")

    @property
    def cache_dir(self) -> Path:
        return self.root / self.data["paths"]["cache"]

    # --- bands -------------------------------------------------------------------------------
    @property
    def band_names(self) -> list[str]:
        return [b["name"] for b in self.data["bands"]]

    def band_rank(self, name: str) -> int:
        try:
            return self.band_names.index(name)
        except ValueError:
            raise KeyError(f"unknown difficulty band {name!r}; configured: {self.band_names}") from None

    def band(self, name: str) -> dict:
        return self.data["bands"][self.band_rank(name)]

    # --- model -------------------------------------------------------------------------------
    def role_settings(self, role: str) -> dict:
        m = self.data["model"]
        base = {"model": m["default"], "effort": m["effort"], "max_output_tokens": m["max_output_tokens"]}
        base.update(m.get("roles", {}).get(role, {}))
        return base

    def price(self, model: str) -> dict:
        pricing = self.data["model"]["pricing"]
        if model not in pricing:
            raise KeyError(
                f"no pricing configured for model {model!r}; add [model.pricing.\"{model}\"] to forge.toml"
            )
        return pricing[model]

    def get(self, *keys: str, default: Any = None) -> Any:
        cur: Any = self.data
        for k in keys:
            if not isinstance(cur, dict) or k not in cur:
                return default
            cur = cur[k]
        return cur


def find_root(start: Path | None = None) -> Path:
    env = os.environ.get("FORGE_ROOT")
    if env:
        return Path(env).resolve()
    cur = (start or Path.cwd()).resolve()
    for p in [cur, *cur.parents]:
        if (p / "forge.toml").exists():
            return p
    return cur


def load_config(root: Path | None = None, overrides: dict | None = None) -> Config:
    root = Path(root).resolve() if root else find_root()
    data = copy.deepcopy(DEFAULTS)
    path = root / "forge.toml"
    if path.exists():
        with path.open("rb") as fh:
            data = _merge(data, tomllib.load(fh))
    # A named profile (config/profiles/<name>.toml) is layered over forge.toml. FORGE_PROFILE overrides
    # the `profile` key; FORGE_PROFILE=none switches profiles off.
    profile = os.environ.get("FORGE_PROFILE", data.get("profile", "")) or ""
    if profile and profile != "none":
        ppath = root / "config" / "profiles" / f"{profile}.toml"
        if not ppath.exists():
            raise KeyError(f"profile {profile!r} not found at {ppath}")
        with ppath.open("rb") as fh:
            data = _merge(data, tomllib.load(fh))
        data["profile"] = profile
    if overrides:
        data = _merge(data, overrides)
    names = [b["name"] for b in data["bands"]]
    if len(set(names)) != len(names):
        raise ValueError("duplicate difficulty band names in forge.toml")
    return Config(root=root, data=data)
