"""Online prior-art check: is the candidate, or a close relative, already public?

Two model calls in separate contexts: a searcher with web search and fetch tools writes a report,
and a judge turns the report into a structured verdict. Around them sit checks that do not depend
on either model's opinion:
  * the number of searches that were actually executed (billed by the provider) must reach a
    minimum, otherwise the check counts as not done;
  * every page text the fetch tool returned is compared with the candidate by the same
    normalised similarity used for the source corpus;
  * every statement the judge quotes from a page is compared the same way;
  * a reported match whose URL is not among the pages the tools retrieved is flagged.
The deterministic comparisons can only make the outcome stricter. Public relatives that are found
are added to the corpus index (fingerprint and link only), so later candidates that resemble them
are rejected for free.
"""
from __future__ import annotations

import re

from ..llm.evidence import all_urls, norm_url
from ..sources.base import RawProblem, merge_into
from ..util import short_hash, today
from .normalize import fingerprint, similarity

CLOSE_RELATIONS = ("same_problem", "disguised_copy", "close_variant")


def tools(online_cfg: dict) -> list[dict]:
    version = str(online_cfg.get("tool_version", "20260209"))
    search: dict = {"type": f"web_search_{version}", "name": "web_search", "max_uses": int(online_cfg["max_searches"])}
    blocked = list(online_cfg.get("blocked_domains") or [])
    if blocked:
        search["blocked_domains"] = blocked
    out = [search]
    if int(online_cfg.get("max_fetches", 0)) > 0:
        fetch_version = "20260209" if version == "20260209" else "20250910"
        fetch: dict = {"type": f"web_fetch_{fetch_version}", "name": "web_fetch",
                       "max_uses": int(online_cfg["max_fetches"]), "max_content_tokens": 12000}
        if blocked:
            fetch["blocked_domains"] = blocked
        out.append(fetch)
    return out


def reserve(online_cfg: dict) -> dict:
    """Upper estimate of what the tools add to the request: result and page tokens, search fees."""
    return {"input_tokens": int(online_cfg["max_searches"]) * 6000 + int(online_cfg.get("max_fetches", 0)) * 13000,
            "searches": int(online_cfg["max_searches"])}


def best_window_similarity(statement_fp: dict, page_text: str, max_chunks: int = 600) -> dict:
    """Highest similarity between the candidate and any run of 1-3 paragraphs of a page."""
    paragraphs = [p.strip() for p in re.split(r"\n\s*\n|(?<=[.?!])\s*\n", page_text or "") if len(p.strip()) >= 40]
    best = {"score": 0.0, "math_strict": 0.0, "prose": 0.0}
    for i in range(min(len(paragraphs), max_chunks)):
        for width in (1, 2, 3):
            chunk = "\n".join(paragraphs[i:i + width])
            if len(chunk) > 6000:
                break
            s = similarity(statement_fp, fingerprint(chunk))
            if s["score"] > best["score"]:
                best = {"score": s["score"], "math_strict": s["math_strict"], "prose": s["prose"]}
    return best


def evidence_sanitizer(statement_fp: dict):
    """Replace fetched page text by its similarity to the candidate before anything is saved.

    Page text is third-party material and is never written to the committed state."""
    def sanitize(evidence: dict) -> dict:
        clean = {k: v for k, v in (evidence or {}).items() if k != "fetched"}
        clean["fetched"] = []
        for page in (evidence or {}).get("fetched", []):
            text = page.get("text", "")
            entry = {"url": page["url"], "title": page.get("title", ""), "text_chars": len(text)}
            if text:
                entry["similarity"] = best_window_similarity(statement_fp, text)
            elif "similarity" in page:                       # already sanitised (replayed or reused)
                entry["similarity"] = page["similarity"]
                entry["text_chars"] = page.get("text_chars", 0)
            clean["fetched"].append(entry)
        return clean
    return sanitize


def searches_executed(evidence: dict) -> int:
    """The provider's billed count when present (authoritative), else the queries seen in the response."""
    billed = evidence.get("searches_billed")
    return int(billed) if isinstance(billed, int) and billed > 0 else len(evidence.get("queries", []))


def assess(statement_fp: dict, evidence: dict, judgment: dict) -> dict:
    """Deterministic post-processing of the search evidence and the judge's matches."""
    retrieved = all_urls(evidence)
    matches = []
    for m in judgment.get("matches", []):
        quote = m.get("quoted_statement", "")
        quote_sim = similarity(statement_fp, fingerprint(quote))["score"] if len(quote) >= 40 else 0.0
        matches.append({**m, "quote_similarity": quote_sim,
                        "url_retrieved": norm_url(m.get("url", "")) in retrieved})
    pages = [{"url": p["url"], "title": p.get("title", ""), "similarity": p["similarity"]["score"]}
             for p in evidence.get("fetched", []) if p.get("similarity")]
    return {
        "searches_executed": searches_executed(evidence),
        "queries": evidence.get("queries", []),
        "results_seen": len(evidence.get("results", [])),
        "pages_read": len(evidence.get("fetched", [])),
        "tool_errors": evidence.get("errors", []),
        "page_similarity": sorted(pages, key=lambda p: -p["similarity"]),
        "matches": matches,
        "checked_on": today(),
    }


def register_relatives(corpus, assessment: dict, hard_similarity: float = 0.8) -> list[str]:
    """Remember public relatives (fingerprint and link, no committed text) for future candidates.

    A page counts as a relative if the judge called it close or if its quoted statement matches
    the candidate after normalisation, whatever the judge called it."""
    added = []
    for m in assessment["matches"]:
        quote = m.get("quoted_statement", "")
        close = m["relation"] in CLOSE_RELATIONS or m.get("translatable") or m.get("quote_similarity", 0) >= hard_similarity
        if not close or len(quote) < 40 or not m.get("url"):
            continue
        raw = RawProblem(source="web-search", contest=m.get("title") or "Public problem found online", year=None,
                         label="web-" + short_hash(norm_url(m["url"]), n=8), statement=quote, url=m["url"],
                         notation="html-latex")
        pid, _status = merge_into(corpus, raw)
        added.append(pid)
    if added:
        corpus.save()
    return added
