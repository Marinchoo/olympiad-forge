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
        counts[status] = counts.get(status, 0) + 1
    corpus.save()
    return counts


def restore_missing_text(cfg, corpus, max_fetches: int = 3) -> dict:
    """Refetch source files for indexed problems whose text is not in the local cache.

    The index is committed and the text is not, so a fresh machine starts with an empty cache.
    Only fetchable sources are restored, a few (source, year) files per run, politely.
    """
    wanted: dict[tuple[str, int], int] = {}
    for row in corpus.rows.values():
        if row.get("fixture") or corpus.text(row["problem_id"]) is not None:
            continue
        for prov in row.get("provenance", []):
            src = cfg.data["sources"].get(prov["source"], {})
            if src.get("kind") in ("putnam", "imo_shortlist") and src.get("enabled", True) and row.get("year"):
                wanted[(prov["source"], int(row["year"]))] = wanted.get((prov["source"], int(row["year"])), 0) + 1
    done = {"restored": 0, "fetched": [], "errors": []}
    for (source, year), _n in sorted(wanted.items(), key=lambda kv: -kv[1])[:max_fetches]:
        counts = ingest(cfg, corpus, source, years=[year])
        done["restored"] += counts.get("restored", 0)
        done["fetched"].append(f"{source} {year}")
        done["errors"] += counts["errors"]
    return done
