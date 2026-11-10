"""`forge ingest`: run one configured source adapter with polite fetching and incremental refresh."""
from __future__ import annotations

from pathlib import Path

from .base import merge_into
from .http import FetchFailed, FetchRefused, Fetcher


def ingest(cfg, corpus, name: str, years: list[int] | None = None, limit: int | None = None,
           refresh: bool = False, fetcher: Fetcher | None = None, urls: list[str] | None = None) -> dict:
    src = cfg.data["sources"].get(name)
    if src is None:
        raise KeyError(f"unknown source {name!r}; configured: {sorted(cfg.data['sources'])}")
    counts = {"source": name, "new": 0, "merged": 0, "unchanged": 0, "errors": [], "network_requests": 0,
              "served_from_cache": 0}
    if not src.get("enabled", True):
        counts["errors"].append("source is disabled in forge.toml")
        return counts
    fetcher = fetcher or Fetcher(cfg.cache_dir, min_interval_s=src.get("min_interval_s", 3.0))
    kind = src["kind"]
    problems = []
    try:
        if kind in ("putnam", "imo_shortlist"):
            if not years:
                raise KeyError("--years is required for this source (e.g. --years 2022,2023)")
            from . import imo_shortlist, putnam
            mod = putnam if kind == "putnam" else imo_shortlist
            for year in years:
                try:
                    found, info = mod.fetch_year(fetcher, year, src["base_url"], refresh=refresh)
                except (FetchFailed, FetchRefused) as e:
                    counts["errors"].append(f"{year}: {e}")
                    continue
                counts["served_from_cache"] += int(info["from_cache"])
                problems += found
        elif kind == "aops":
            if not src.get("direct_fetch", False):
                counts["errors"].append("direct fetching of AoPS is switched off ([sources.aops] direct_fetch = false); "
                                        "use `forge import-aops <saved thread>` for threads you saved yourself")
                return counts
            from . import aops
            for url in urls or []:
                try:
                    raw = aops.fetch_topic(fetcher, url, refresh=refresh)
                except (FetchFailed, FetchRefused) as e:
                    counts["errors"].append(f"{url}: {e}")
                    continue
                if raw is not None:
                    problems.append(raw)
        else:
            raise KeyError(f"unknown source kind {kind!r}")
    finally:
        counts["network_requests"] = fetcher.network_requests
    for raw in problems[: limit or None]:
        _, status = merge_into(corpus, raw)
        counts[status] += 1
    corpus.save()
    return counts
