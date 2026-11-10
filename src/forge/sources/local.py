"""Local importer for permitted exports, in a neutral JSON format.

File: a JSON list (or {"problems": [...]}) of
  {"contest": str, "year": int, "label": str, "statement": str, "url": str, "notation": "tex",
   "subject_hint": str, "solutions": [{"kind": "official|compiled|alternative|forum-unverified",
                                        "author": str, "text": str, "url": str}]}
Use it for material you are allowed to hold (your own notes, licensed collections, exports a site
permits) when direct access is unavailable.
"""
from __future__ import annotations

import json
from pathlib import Path

from .base import RawProblem, RawSolution, merge_into


def load_records(path: Path, source: str) -> list[RawProblem]:
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    items = data["problems"] if isinstance(data, dict) else data
    out = []
    for it in items:
        out.append(RawProblem(
            source=it.get("source", source), contest=it["contest"], year=it.get("year"), label=str(it["label"]),
            statement=it["statement"], url=it.get("url", ""), notation=it.get("notation", "tex"),
            subject_hint=it.get("subject_hint", ""), retrieved=it.get("retrieved", ""),
            diagram_missing=bool(it.get("diagram_missing", False)), aliases=it.get("aliases", []),
            solutions=[RawSolution(kind=s.get("kind", "alternative"), text=s["text"], author=s.get("author", ""),
                                   url=s.get("url", "")) for s in it.get("solutions", [])]))
    return out


def import_file(corpus, path: Path, source: str = "local-import", fixture: bool = False) -> dict:
    counts = {"new": 0, "merged": 0, "unchanged": 0}
    for raw in load_records(path, source):
        _, status = merge_into(corpus, raw, fixture=fixture)
        counts[status] = counts.get(status, 0) + 1
    corpus.save()
    return counts
