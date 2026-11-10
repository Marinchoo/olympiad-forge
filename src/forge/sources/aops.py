"""Art of Problem Solving threads.

AoPS's robots.txt allows general crawling but disallows AI crawlers and reserves AI-training use,
and its terms restrict automated collection. This adapter therefore fetches nothing unless the
operator sets `[sources.aops] direct_fetch = true` after confirming that their use is permitted;
the importer for threads the operator saved themselves works either way.

Accepted inputs:
  * a saved thread page (.html): posts are elements with class "cmty-post"; rendered LaTeX is an
    <img class="latex"> whose alt text is the TeX source, which is restored;
  * a JSON export containing a list of post objects with "post_canonical" or "post_rendered"
    and "username" (the shape of the site's own topic data), found anywhere in the document;
  * the neutral format {"title", "url", "contest", "year", "label", "posts": [{"author", "text"}]}.

The first post is the statement. Later posts are kept as "alternative" (a written-out proof by a
forum user, not vetted by anyone) or "forum-unverified" (an answer or claim without a proof);
chatter is dropped. Unverified claims are stored for reference and never mined for ideas.
The HTML and site-JSON layouts are implemented from the documented structure and should be
checked against a thread you saved yourself before relying on them.
"""
from __future__ import annotations

import json
import re
from pathlib import Path

from bs4 import BeautifulSoup

from .base import RawProblem, RawSolution, detect_missing_diagram, merge_into

PROOF_WORDS = re.compile(r"\b(hence|therefore|thus|it follows|suffices|we get|we obtain|implies|contradiction|"
                         r"as desired|as required|done|qed|so we|we conclude)\b|\\blacksquare|\\square|∎", re.I)
HEDGES = re.compile(r"\b(i think|i guess|not sure|is this (right|correct)|can (someone|anyone)|any ideas?|bump|"
                    r"just a sketch|hint please|answer is .{0,40}\?)", re.I)
TITLE = re.compile(r"(?P<contest>[A-Za-z][A-Za-z .&'-]{1,40}?)\s+(?P<year>(?:19|20)\d\d)\s*(?:/|,|#|\s|Problem|Prob\.?|P)+\s*"
                   r"(?P<label>[A-Z]?\d{1,2})\b")


def html_to_tex(fragment) -> str:
    """Rendered post HTML back to text with TeX: LaTeX images carry their source in alt."""
    soup = BeautifulSoup(str(fragment), "html.parser")
    for img in soup.find_all("img"):
        alt = img.get("alt", "")
        img.replace_with(alt if "latex" in " ".join(img.get("class", [])) or alt.startswith(("$", "\\[")) else "")
    for br in soup.find_all("br"):
        br.replace_with("\n")
    for block in soup.find_all(["p", "div", "li"]):
        block.append("\n")
    text = soup.get_text()
    return re.sub(r"\n{3,}", "\n\n", re.sub(r"[ \t]+", " ", text)).strip()


def classify_post(text: str) -> str | None:
    """'alternative', 'forum-unverified', or None for chatter."""
    n = len(text)
    if n < 40:
        return None
    if re.search(r"official solution", text, re.I) and n > 300:
        return "official"
    has_math = "$" in text or "\\" in text
    proofy = len(PROOF_WORDS.findall(text))
    if n >= 300 and has_math and proofy >= 2 and not (HEDGES.search(text) and n < 900):
        return "alternative"
    if has_math or re.search(r"\banswer\b", text, re.I) or HEDGES.search(text):
        return "forum-unverified"
    return None


def _find_posts(obj) -> list[dict] | None:
    if isinstance(obj, list) and obj and all(isinstance(x, dict) for x in obj) \
            and any(("post_canonical" in x or "post_rendered" in x) for x in obj):
        return obj
    if isinstance(obj, dict):
        for v in obj.values():
            found = _find_posts(v)
            if found:
                return found
    elif isinstance(obj, list):
        for v in obj:
            found = _find_posts(v)
            if found:
                return found
    return None


def _find_key(obj, key: str):
    if isinstance(obj, dict):
        if key in obj and isinstance(obj[key], (str, int)):
            return obj[key]
        for v in obj.values():
            r = _find_key(v, key)
            if r is not None:
                return r
    elif isinstance(obj, list):
        for v in obj:
            r = _find_key(v, key)
            if r is not None:
                return r
    return None


def parse_thread(text: str, suffix: str = "") -> dict:
    """Return {"title", "url", "posts": [{"author", "text"}], optional contest/year/label}."""
    stripped = text.lstrip()
    if suffix == ".json" or stripped.startswith(("{", "[")):
        data = json.loads(text)
        if isinstance(data, dict) and "posts" in data and data["posts"] and "text" in data["posts"][0]:
            return data
        posts = _find_posts(data) or []
        posts = sorted(posts, key=lambda p: p.get("post_number", 0))
        return {"title": str(_find_key(data, "topic_title") or ""), "url": "",
                "topic_id": _find_key(data, "topic_id"),
                "posts": [{"author": str(p.get("username", "")),
                           "text": p.get("post_canonical") or html_to_tex(p.get("post_rendered", ""))} for p in posts]}
    soup = BeautifulSoup(text, "html.parser")
    # A live topic page embeds its first posts as JSON in a script tag.
    for script in soup.find_all("script"):
        m = re.search(r"AoPS\.bootstrap_data\s*=\s*(\{.*?\});\s*(?:AoPS|$)", script.string or "", re.S)
        if m:
            try:
                return parse_thread(m.group(1), ".json")
            except json.JSONDecodeError:
                pass
    title = soup.find(class_="cmty-topic-subject") or soup.find("title")
    posts = []
    for post in soup.find_all(class_="cmty-post"):
        body = post.find(class_="cmty-post-html") or post.find(class_="cmty-post-body") or post
        user = post.find(class_="cmty-post-username")
        posts.append({"author": user.get_text(strip=True) if user else "", "text": html_to_tex(body)})
    canonical = soup.find("link", rel="canonical")
    return {"title": title.get_text(strip=True) if title else "", "url": canonical.get("href", "") if canonical else "",
            "posts": posts}


def thread_to_problem(thread: dict, contest: str = "", year: int | None = None, label: str = "",
                      url: str = "") -> RawProblem | None:
    posts = [p for p in thread.get("posts", []) if p.get("text", "").strip()]
    if not posts:
        return None
    contest = contest or thread.get("contest", "")
    year = year or thread.get("year")
    label = label or str(thread.get("label", "") or "")
    if not (contest and label):
        m = TITLE.search(thread.get("title", ""))
        if m:
            contest, year, label = contest or m.group("contest").strip(), year or int(m.group("year")), label or m.group("label")
    if not (contest and label):
        contest, label = "AoPS thread", str(thread.get("topic_id") or thread.get("title") or "untitled")[:60]
    url = url or thread.get("url", "")
    statement = posts[0]["text"]
    solutions = []
    for p in posts[1:]:
        kind = classify_post(p["text"])
        if kind:
            solutions.append(RawSolution(kind=kind, text=p["text"], author=p.get("author", ""), url=url))
    return RawProblem(source="aops", contest=contest, year=year, label=label, statement=statement, url=url,
                      solutions=solutions, notation="html-latex",
                      diagram_missing=detect_missing_diagram(statement) or "[asy]" in statement,
                      aliases=[thread["title"]] if thread.get("title") else [])


def import_saved(corpus, path: Path, contest: str = "", year: int | None = None, label: str = "",
                 url: str = "", fixture: bool = False) -> dict:
    thread = parse_thread(Path(path).read_text(encoding="utf-8", errors="replace"), Path(path).suffix.lower())
    raw = thread_to_problem(thread, contest, year, label, url)
    if raw is None:
        return {"skipped": 1}
    _, status = merge_into(corpus, raw, fixture=fixture)
    return {status: 1}


def fetch_topic(fetcher, url: str, refresh: bool = False) -> RawProblem | None:
    """Direct fetch of one topic page; only called when the operator enabled direct_fetch."""
    r = fetcher.get(url, refresh=refresh)
    raw = thread_to_problem(parse_thread(r["content"], ".html"), url=url)
    if raw is not None:
        raw.retrieved = r["meta"]["retrieved"][:10]
    return raw
