"""Source-neutral problem records and the merge step (dedupe, mirrors, provenance).

Every adapter turns what it fetched into RawProblem objects; merge_into() is the only place that
writes to the corpus. It
  * identifies a problem by contest/year/label, and failing that by statement similarity, so the
    same contest problem mirrored on two sites becomes one record with two provenance entries;
  * keeps solutions that are genuinely different (by proof-structure fingerprint) and folds
    repeats into the copy with the most authoritative kind;
  * skips material whose content hash was already ingested (incremental refresh).
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field

from ..review.normalize import fingerprint, similarity
from ..util import sha256_text, short_hash, today

KIND_RANK = {"official": 0, "compiled": 1, "alternative": 2, "forum-unverified": 3}
NOTATION_RANK = {"tex": 0, "html-latex": 1, "pdf-text": 2}
MIRROR_SIMILARITY = 0.90
CONTEST_ALIASES = {
    "isl": "imo shortlist", "imo sl": "imo shortlist", "imo shortlist": "imo shortlist",
    "international olympiad shortlist": "imo shortlist", "international olympiad": "imo",
    "usa olympiad": "usamo", "united states of america olympiad": "usamo",
}
SAME_SOLUTION_SIMILARITY = 0.85


@dataclass
class RawSolution:
    kind: str                    # official | compiled | alternative | forum-unverified
    text: str
    author: str = ""
    url: str = ""


@dataclass
class RawProblem:
    source: str                  # adapter name, e.g. "putnam-archive"
    contest: str
    year: int | None
    label: str                   # e.g. "A1", "Problem 3", "C4"
    statement: str
    url: str = ""
    solutions: list[RawSolution] = field(default_factory=list)
    notation: str = "tex"        # tex | html-latex | pdf-text
    diagram_missing: bool = False
    subject_hint: str = ""
    retrieved: str = ""
    aliases: list[str] = field(default_factory=list)


def _norm_contest(s: str) -> str:
    s = re.sub(r"[^a-z0-9]+", " ", (s or "").lower()).strip()
    s = re.sub(r"\b(the|competition|contest|william lowell|mathematical|mathematics)\b", " ", s)
    s = re.sub(r"\s+", " ", s).strip()
    return CONTEST_ALIASES.get(s, s)


def _norm_label(s: str) -> str:
    s = re.sub(r"\b(problem|question|no|number|p)\b\.?", " ", (s or "").lower())
    s = re.sub(r"[^a-z0-9]+", "", s)
    return s


def problem_id(contest: str, year: int | None, label: str) -> str:
    return "p-" + short_hash(_norm_contest(contest), year, _norm_label(label), n=12)


def detect_missing_diagram(text: str) -> bool:
    """True when the text refers to a figure that is not part of what we hold."""
    return bool(re.search(r"\\includegraphics|\\begin\{(figure|picture|asy|tikzpicture)\}|\[asy\]|"
                          r"\b(see|in|shown in) the (figure|diagram|picture)\b|\bas shown\b|\bfigure \d", text, re.I))


def content_hash(raw: RawProblem) -> str:
    return sha256_text(raw.statement + "\x00" + "\x00".join(s.kind + s.author + s.text for s in raw.solutions))


def merge_into(corpus, raw: RawProblem, fixture: bool = False) -> tuple[str, str]:
    """Merge one fetched problem. Returns (problem_id, 'new' | 'merged' | 'unchanged')."""
    retrieved = raw.retrieved or today()
    digest = content_hash(raw)
    sfp = fingerprint(raw.statement)
    pid = problem_id(raw.contest, raw.year, raw.label)
    row = corpus.rows.get(pid)
    matched_by = "identifiers" if row else ""
    if row is None:
        # No identifier match: is this a mirror of something we already hold?
        best, best_row = 0.0, None
        for other in corpus.rows.values():
            s = similarity(sfp, other["fp"])
            score = max(s["score"], s["prose"])
            if score > best:
                best, best_row = score, other
        if best_row is not None and best >= MIRROR_SIMILARITY:
            row, pid, matched_by = best_row, best_row["problem_id"], f"statement similarity {best:.2f}"

    name = " ".join(str(x) for x in (raw.contest, raw.year, raw.label) if x)
    if row is None:
        row = {"problem_id": pid, "contest": raw.contest, "year": raw.year, "label": raw.label, "aliases": [],
               "subject_hint": raw.subject_hint, "fixture": fixture, "provenance": [], "solutions": [],
               "fp": sfp, "diagram_missing": False, "notation": raw.notation}
        text = {"problem_id": pid, "statement": raw.statement, "solutions": []}
        status = "new"
    else:
        known = any(p["sha256"] == digest and p["source"] == raw.source for p in row["provenance"])
        text = corpus.text(pid)
        if known and text is not None:
            return pid, "unchanged"
        # On a fresh machine the index knows the problem but the uncommitted text cache is empty:
        # the same material is merged again, which rebuilds the text without changing the index.
        status = "restored" if known else "merged"
        text = text or {"problem_id": pid, "statement": raw.statement, "solutions": []}
        if name != " ".join(str(x) for x in (row["contest"], row["year"], row["label"]) if x) and name not in row["aliases"]:
            row["aliases"].append(name)
        # Prefer the statement with the most faithful notation.
        if NOTATION_RANK.get(raw.notation, 9) < NOTATION_RANK.get(row["notation"], 9):
            row["notation"], row["fp"] = raw.notation, sfp
            text["statement"] = raw.statement
    for a in raw.aliases:
        if a not in row["aliases"]:
            row["aliases"].append(a)

    row["provenance"] = [p for p in row["provenance"] if not (p["source"] == raw.source and p["url"] == raw.url)]
    row["provenance"].append({"source": raw.source, "url": raw.url, "retrieved": retrieved, "sha256": digest,
                              "matched_by": matched_by or "new", "solution_kinds": sorted({s.kind for s in raw.solutions})})
    row["diagram_missing"] = bool(row["diagram_missing"] or raw.diagram_missing
                                  or detect_missing_diagram(raw.statement))

    for sol in raw.solutions:
        if not sol.text.strip():
            continue
        pfp = fingerprint(sol.text)
        twin = None
        for i, existing in enumerate(row["solutions"]):
            s = similarity(pfp, existing["fp"])
            if max(s["score"], s["prose"]) >= SAME_SOLUTION_SIMILARITY:
                twin = i
                break
        entry = {"solution_id": "s-" + short_hash(pid, sha256_text(sol.text), n=12), "kind": sol.kind,
                 "author": sol.author, "url": sol.url or raw.url, "source": raw.source, "retrieved": retrieved,
                 "fp": pfp, "mirrors": []}
        have_text = {t["solution_id"] for t in text["solutions"]}
        if twin is not None and row["solutions"][twin]["solution_id"] == entry["solution_id"]:
            if entry["solution_id"] not in have_text:        # identical solution, text cache was empty
                text["solutions"].append({"solution_id": entry["solution_id"], "kind": sol.kind,
                                          "author": sol.author, "text": sol.text, "url": entry["url"]})
        elif twin is None:
            row["solutions"].append(entry)
            text["solutions"].append({"solution_id": entry["solution_id"], "kind": sol.kind, "author": sol.author,
                                      "text": sol.text, "url": entry["url"]})
        else:
            kept = row["solutions"][twin]
            if KIND_RANK.get(sol.kind, 9) < KIND_RANK.get(kept["kind"], 9):
                # The new copy is more authoritative: it replaces the old one, which becomes a mirror.
                entry["mirrors"] = kept.get("mirrors", []) + [{"url": kept["url"], "kind": kept["kind"], "author": kept["author"]}]
                row["solutions"][twin] = entry
                text["solutions"] = [t for t in text["solutions"] if t["solution_id"] != kept["solution_id"]]
                text["solutions"].append({"solution_id": entry["solution_id"], "kind": sol.kind,
                                          "author": sol.author, "text": sol.text, "url": entry["url"]})
            else:
                mirror = {"url": entry["url"], "kind": sol.kind, "author": sol.author}
                if mirror not in kept.setdefault("mirrors", []):
                    kept["mirrors"].append(mirror)
    row["solutions"].sort(key=lambda s: (KIND_RANK.get(s["kind"], 9), s["solution_id"]))
    corpus.upsert(row)
    corpus.save_text(text)
    return pid, status
