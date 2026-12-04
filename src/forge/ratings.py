"""The owner's own ratings of problems, used as calibration examples for the triage judges.

state/ratings.jsonl, one line per rating, latest rating of an id wins:
  {"id": ..., "rating": 1-5, "note": ..., "statement": ..., "at": ...}
The research on interestingness judgments consistently finds that model judges only partly agree
with people, so a handful of the owner's verdicts is the cheapest way to pull them closer.
"""
from __future__ import annotations

import re
from pathlib import Path

from .util import append_jsonl, now_iso, read_jsonl


def ratings_path(state_dir: Path) -> Path:
    return Path(state_dir) / "ratings.jsonl"


def load_ratings(state_dir: Path) -> dict[str, dict]:
    latest: dict[str, dict] = {}
    for row in read_jsonl(ratings_path(state_dir)):
        latest[row["id"]] = row
    return latest


def add_rating(state_dir: Path, pid: str, rating: int, note: str, statement: str) -> dict:
    if not 1 <= int(rating) <= 5:
        raise ValueError("rating must be between 1 and 5")
    row = {"id": pid, "rating": int(rating), "note": note.strip(), "statement": statement.strip(), "at": now_iso()}
    append_jsonl(ratings_path(state_dir), row)
    return row


def rating_examples(ratings: dict[str, dict], limit: int = 8) -> list[dict]:
    """Most recent ratings first, spread over high and low scores, statements shortened."""
    rows = sorted(ratings.values(), key=lambda r: r["at"], reverse=True)
    high = [r for r in rows if r["rating"] >= 4]
    low = [r for r in rows if r["rating"] <= 2]
    mid = [r for r in rows if r["rating"] == 3]
    picked: list[dict] = []
    for group in (high, low, mid):
        for r in group:
            if len(picked) < limit and r not in picked:
                picked.append(r)
    flat = lambda s: re.sub(r"\s+", " ", s).strip()
    return [{"rating": r["rating"], "note": r["note"],
             "statement": flat(r["statement"])[:400] + (" ..." if len(flat(r["statement"])) > 400 else "")}
            for r in picked]
