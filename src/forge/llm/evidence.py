"""Extract what provider-side web tools actually did from the content blocks of a response.

The walker is deliberately generic (it looks at block and field names, not at one exact layout),
because the search and fetch tools come in several versions. It records only what is present in
the response: queries the model issued, result URLs and titles, pages fetched (with their text,
which the caller turns into similarity scores and then drops), and tool errors.
"""
from __future__ import annotations

import re
from urllib.parse import urlsplit


def norm_url(url: str) -> str:
    """Scheme, `www.`, fragment, query order and trailing slash do not distinguish two pages."""
    parts = urlsplit((url or "").strip())
    host = parts.netloc.lower()
    host = host[4:] if host.startswith("www.") else host
    path = re.sub(r"/+$", "", parts.path)
    return f"{host}{path}" + (f"?{parts.query}" if parts.query else "") if host else (url or "").strip().rstrip("/")


def _walk(obj):
    if isinstance(obj, dict):
        yield obj
        for v in obj.values():
            yield from _walk(v)
    elif isinstance(obj, list):
        for v in obj:
            yield from _walk(v)


def extract(blocks: list[dict]) -> dict:
    queries, results, fetched, cited, errors = [], {}, {}, {}, []
    for block in blocks:
        btype = block.get("type", "")
        if btype == "server_tool_use":
            inp = block.get("input") or {}
            if block.get("name") == "web_search" and inp.get("query"):
                queries.append(str(inp["query"]))
            elif block.get("name") == "web_fetch" and inp.get("url"):
                fetched.setdefault(norm_url(inp["url"]), {"url": inp["url"], "title": "", "text": ""})
        for d in _walk(block):
            dtype = d.get("type", "")
            if dtype == "web_search_result" and d.get("url"):
                results.setdefault(norm_url(d["url"]), {"url": d["url"], "title": d.get("title", "")})
            elif dtype == "web_fetch_result" and d.get("url"):
                entry = fetched.setdefault(norm_url(d["url"]), {"url": d["url"], "title": "", "text": ""})
                doc = d.get("content") or {}
                entry["title"] = doc.get("title") or entry["title"]
                src = doc.get("source") or {}
                if isinstance(src.get("data"), str) and src.get("media_type", "text/plain").startswith("text"):
                    entry["text"] = src["data"]
            elif dtype.endswith("_tool_result_error") or (dtype.endswith("_error") and d.get("error_code")):
                errors.append(str(d.get("error_code", dtype)))
            elif dtype in ("web_search_result_location", "search_result_location") and d.get("url"):
                cited.setdefault(norm_url(d["url"]), {"url": d["url"], "title": d.get("title", "")})
    return {"queries": queries, "results": list(results.values()), "fetched": list(fetched.values()),
            "cited": list(cited.values()), "errors": errors}


def all_urls(evidence: dict) -> set[str]:
    return {norm_url(x["url"]) for key in ("results", "fetched", "cited") for x in evidence.get(key, [])}
