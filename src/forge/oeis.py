"""Look up a problem's answer values in the OEIS, offline.

Why: the first accepted problem counted two-colourings of a grid with at most one colour change per
row and column. Twelve web searches found nothing, but its answer values 2, 16, 102, 528, 2470, 11016
are OEIS A032260, whose entry gives the same formula and links IBM's Ponder This challenge of March
2004. Searching the answer catches what searching the wording misses.

Access: OEIS's robots.txt disallows automated use of /search, so forge never queries it. OEIS
publishes the terms and names of every sequence as downloadable files (stripped.gz, names.gz); forge
downloads them once into the local cache and matches offline. Entry pages (/Annnnnn?fmt=json) are
allowed, with a crawl delay of 10 s; forge fetches at most a few per problem, for the references
the reviewers need. OEIS content is CC BY-SA 4.0; only A-numbers, names and links are kept in state.
"""
from __future__ import annotations

import gzip
import json
import re
from dataclasses import dataclass
from pathlib import Path

from .sources.http import Fetcher, FetchFailed, FetchRefused

BASE = "https://oeis.org"
MIN_TERMS = 5                       # fewer terms than this match far too many sequences
KNOWN_HINTS = re.compile(r"ponder this|olympiad|competition|contest|putnam|problem|puzzle|monthly|crux|"
                         r"kvant|math\.stackexchange|mathoverflow|art of problem solving|aops", re.I)


def parse_terms(text: str) -> list[int]:
    """'2, 16, 102' or '2 16 102' -> [2, 16, 102]. Anything that is not a list of integers -> []."""
    parts = [p for p in re.split(r"[,\s;]+", (text or "").strip()) if p]
    out = []
    for p in parts:
        if not re.fullmatch(r"-?\d{1,60}", p):
            return []
        out.append(int(p))
    return out


def is_informative(terms: list[int]) -> bool:
    """Constant, tiny or arithmetic runs match thousands of sequences and say nothing."""
    if len(terms) < MIN_TERMS:
        return False
    if len(set(terms)) <= 2 or max(abs(t) for t in terms) < 10:
        return False
    diffs = {b - a for a, b in zip(terms, terms[1:])}
    return len(diffs) > 1


@dataclass
class Hit:
    anum: str
    name: str
    offset: int                      # position in the sequence where the query starts (0-based)


class OEIS:
    def __init__(self, cache_dir: Path, fetcher: Fetcher | None = None, max_hits: int = 5):
        self.dir = Path(cache_dir) / "oeis"
        self.fetcher = fetcher or Fetcher(Path(cache_dir), min_interval_s=10.0)
        self.max_hits = max_hits
        self._seqs: dict[str, str] | None = None
        self._names: dict[str, str] | None = None

    # --- data files -----------------------------------------------------------------------------
    def available(self) -> bool:
        return (self.dir / "stripped.gz").exists() and (self.dir / "names.gz").exists()

    def download(self, refresh: bool = False) -> dict:
        self.dir.mkdir(parents=True, exist_ok=True)
        out = {}
        for name in ("stripped.gz", "names.gz"):
            r = self.fetcher.get(f"{BASE}/{name}", refresh=refresh, binary=True)
            (self.dir / name).write_bytes(r["content"])
            out[name] = {"bytes": len(r["content"]), "retrieved": r["meta"]["retrieved"], "from_cache": r["from_cache"]}
        self._seqs = self._names = None
        return out

    def _load(self) -> None:
        if self._seqs is not None:
            return
        seqs, names = {}, {}
        with gzip.open(self.dir / "stripped.gz", "rt", encoding="utf-8", errors="replace") as fh:
            for line in fh:
                if line.startswith("A"):
                    anum, _, data = line.partition(" ")
                    seqs[anum] = data.strip()          # ",2,16,102,...,"
        with gzip.open(self.dir / "names.gz", "rt", encoding="utf-8", errors="replace") as fh:
            for line in fh:
                if line.startswith("A"):
                    anum, _, name = line.partition(" ")
                    names[anum] = name.strip()
        self._seqs, self._names = seqs, names

    # --- lookup ---------------------------------------------------------------------------------
    def lookup(self, terms: list[int]) -> list[Hit]:
        """Sequences that contain `terms` as a contiguous run (the run may start anywhere)."""
        if not is_informative(terms) or not self.available():
            return []
        self._load()
        needle = "," + ",".join(str(t) for t in terms) + ","
        hits = []
        for anum, data in self._seqs.items():
            pos = data.find(needle)
            if pos >= 0:
                hits.append(Hit(anum, self._names.get(anum, ""), data[:pos].count(",")))
        # Sequences where the run starts at the beginning are the likeliest to be the same quantity.
        hits.sort(key=lambda h: (h.offset > 2, h.offset, h.anum))
        return hits[: self.max_hits]

    def entry(self, anum: str) -> dict:
        """References, links, formulas and comments of one entry (allowed by robots.txt, cached)."""
        try:
            r = self.fetcher.get(f"{BASE}/{anum}?fmt=json")
        except (FetchFailed, FetchRefused) as e:
            return {"error": str(e)}
        try:
            data = json.loads(r["content"])
        except ValueError:
            return {"error": "unreadable entry"}
        if isinstance(data, dict) and "results" in data:
            data = (data["results"] or [{}])[0]
        if isinstance(data, list):
            data = data[0] if data else {}
        links = [re.sub(r"<[^>]+>", "", x) for x in (data.get("link") or [])]
        hrefs = [m for x in (data.get("link") or []) for m in re.findall(r'href="([^"]+)"', x)]
        return {"name": data.get("name", ""), "formula": (data.get("formula") or [])[:4],
                "comment": (data.get("comment") or [])[:4], "reference": (data.get("reference") or [])[:6],
                "links": links[:10], "urls": [h if h.startswith("http") else BASE + h for h in hrefs][:10]}


def check(oeis: OEIS, terms_text: str, meaning: str = "", fetch_entries: int = 2) -> dict:
    """Look up the answer values of a problem. Returns a record for the review gates.

    `known_enumeration` is set when an exact run of at least six terms belongs to a sequence whose name
    is a count ("Number of ...") or whose entry points at a puzzle, contest or problem source: then the
    question being asked has been asked before."""
    terms = parse_terms(terms_text)
    rec = {"terms": terms, "meaning": meaning, "looked_up": False, "hits": [], "known_enumeration": False,
           "reason": ""}
    if not terms:
        rec["reason"] = "no integer answer values given"
        return rec
    if not is_informative(terms):
        rec["reason"] = f"too few or too uninformative terms ({len(terms)}) to look up"
        return rec
    if not oeis.available():
        rec["reason"] = "OEIS data not downloaded (run `forge oeis --download`)"
        return rec
    rec["looked_up"] = True
    for i, h in enumerate(oeis.lookup(terms)):
        hit = {"anum": h.anum, "name": h.name, "offset": h.offset, "url": f"{BASE}/{h.anum}"}
        if i < fetch_entries:
            hit["entry"] = oeis.entry(h.anum)
        text = " ".join([h.name] + [" ".join(hit.get("entry", {}).get(k, [])) for k in ("links", "reference", "comment")])
        hit["source_hint"] = bool(KNOWN_HINTS.search(text))
        if len(terms) >= 6 and (h.name.lower().startswith("number of") or hit["source_hint"]):
            rec["known_enumeration"] = True
        rec["hits"].append(hit)
    rec["reason"] = (f"answer values match {', '.join(x['anum'] for x in rec['hits'])}" if rec["hits"]
                     else "no OEIS sequence contains these values")
    return rec
