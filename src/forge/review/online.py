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
    # The basic search tool hands results straight to the model. The 20260209 version filters
    # them through generated code first; in the first live runs that code failed and re-ran the
    # same query three times, using up the search allowance.
    version = str(online_cfg.get("tool_version", "20250305"))
    search: dict = {"type": f"web_search_{version}", "name": "web_search", "max_uses": int(online_cfg["max_searches"])}
    blocked = list(online_cfg.get("blocked_domains") or [])
    if blocked:
        search["blocked_domains"] = blocked
    out = [search]
    if int(online_cfg.get("max_fetches", 0)) > 0:
        # The 20260209 fetch tool returned page text correctly in the first live runs; keep it.
        fetch_version = str(online_cfg.get("fetch_tool_version", "20260209"))
        fetch: dict = {"type": f"web_fetch_{fetch_version}", "name": "web_fetch",
                       "max_uses": int(online_cfg["max_fetches"]),
                       "max_content_tokens": int(online_cfg.get("fetch_max_tokens", 5000))}
        if blocked:
            fetch["blocked_domains"] = blocked
        out.append(fetch)
    return out


def reserve(online_cfg: dict) -> dict:
    """Estimate of what the tools add to the request.

    Every search or fetch is one more pass of the server-side loop, and each pass re-reads
    everything gathered so far, so input tokens grow roughly with the square of the number of
    tool calls. The estimate is 60% of that triangle (observed runs sat well below it); set
    `reserve_input_tokens` to override it. The provider cannot be given a hard token cap for a
    tool loop, so a search can exceed its reservation; the ledger records the real cost."""
    searches, fetches = int(online_cfg["max_searches"]), int(online_cfg.get("max_fetches", 0))
    if online_cfg.get("reserve_input_tokens"):
        return {"input_tokens": int(online_cfg["reserve_input_tokens"]), "searches": searches}
    final_context = searches * 2500 + fetches * int(online_cfg.get("fetch_max_tokens", 5000))
    passes = searches + fetches + 1
    return {"input_tokens": int(0.6 * passes * final_context / 2), "searches": searches}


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


def distinct_queries(evidence: dict) -> list[str]:
    seen, out = set(), []
    for q in evidence.get("queries", []):
        key = re.sub(r"\s+", " ", q.strip().lower())
        if key and key not in seen:
            seen.add(key)
            out.append(q)
    return out


def searches_executed(evidence: dict) -> int:
    """Searches that count: the provider's billed number, but a repeated query counts once."""
    billed = evidence.get("searches_billed")
    billed = int(billed) if isinstance(billed, int) and billed > 0 else 0
    distinct = len(distinct_queries(evidence))
    if billed and distinct:
        return min(billed, distinct)
    return billed or distinct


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
        "searches_billed": evidence.get("searches_billed", 0),
        "queries": distinct_queries(evidence),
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
