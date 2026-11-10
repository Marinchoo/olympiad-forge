"""Idea cards: mining from source solutions, validation, storage.

A card answers four questions (enabling feature, precise move, obstacle, failure condition) and
points at the exact step of the source solution. Cards whose move is only a broad label are
refused. The committed card file holds the card in our own words plus a locator for the source
step; the verbatim quote stays in the local cache with the rest of the source text.
"""
from __future__ import annotations

import json
import re
from pathlib import Path

from . import roles
from .util import now_iso, read_jsonl, sha256_text, short_hash, write_jsonl

GENERIC = {
    "parity", "inversion", "invariant", "invariants", "use an invariant", "induction", "pigeonhole",
    "am-gm", "amgm", "cauchy", "cauchy-schwarz", "extremal principle", "extremal", "double counting",
    "counting in two ways", "angle chasing", "telescoping", "contradiction", "symmetry", "wlog",
    "coloring", "colouring", "modular arithmetic", "substitution", "vieta", "vieta jumping", "monovariant",
    "strong induction", "casework", "complex numbers", "coordinates", "generating functions", "bounding",
    "consider parity", "use induction", "apply am-gm", "use pigeonhole", "infinite descent",
}
_FILLER = re.compile(r"\b(use|using|apply|applying|consider|considering|the|a|an|of|by|via|with|argument|method|"
                     r"principle|technique|trick|idea|standard|classic|classical|simple|basic)\b")


def _stripped(s: str) -> str:
    s = re.sub(r"[^a-z0-9\- ]+", " ", (s or "").lower())
    return re.sub(r"\s+", " ", _FILLER.sub(" ", s)).strip()


def _has_math_content(s: str) -> bool:
    """A precise move names objects and a relation: look for a formula or a quantified sentence."""
    if re.search(r"\$[^$]+\$|\\[a-zA-Z]+|[=<>≤≥≡∣|]|\b\d+\b", s or ""):
        return True
    return len(re.findall(r"[A-Za-z]{3,}", s or "")) >= 14


def card_problems(card: dict, source_text: str | None = None) -> list[str]:
    """Reasons to refuse a card; empty when the card is specific enough to keep."""
    problems = []
    move = card.get("move", "")
    if _stripped(move) in GENERIC or _stripped(move) == "":
        problems.append("move is a broad label, not a specific idea")
    elif len(re.findall(r"\S+", move)) < 8:
        problems.append("move is too short to state a lemma with its hypotheses")
    elif not _has_math_content(move):
        problems.append("move names no mathematical objects or relations")
    for key, label in (("enabling_feature", "enabling feature"), ("obstacle", "obstacle"),
                       ("failure_condition", "failure condition")):
        text = card.get(key, "")
        if len(re.findall(r"\S+", text)) < 5 or _stripped(text) in GENERIC:
            problems.append(f"{label} is missing or generic")
    quote = card.get("source_step_quote", "")
    if source_text is not None:
        if not quote.strip():
            problems.append("no source step quoted")
        elif locate(quote, source_text) is None:
            problems.append("quoted source step does not occur in the solution")
    return problems


def _squash(s: str) -> str:
    return re.sub(r"\s+", "", s)


def locate(quote: str, source_text: str) -> dict | None:
    """Find the quoted step in the source, ignoring whitespace. Returns a locator or None."""
    q, src = _squash(quote), _squash(source_text)
    if len(q) < 8:
        return None
    pos = src.find(q)
    if pos < 0 and len(q) > 60:        # tolerate a long quote that drifts at the end
        pos = src.find(q[:60])
    if pos < 0:
        return None
    return {"offset_nows": pos, "length_nows": len(q), "sha256": sha256_text(q)}


class CardStore:
    def __init__(self, path: Path):
        self.path = Path(path)
        self.cards: dict[str, dict] = {c["card_id"]: c for c in read_jsonl(self.path)}

    def __len__(self) -> int:
        return len(self.cards)

    def save(self) -> None:
        write_jsonl(self.path, [self.cards[k] for k in sorted(self.cards)])

    def add(self, card: dict) -> None:
        old = self.cards.get(card["card_id"])
        if old is not None:
            card = {**card, "created": old.get("created", card.get("created"))}
        self.cards[card["card_id"]] = card

    def get(self, card_id: str) -> dict | None:
        return self.cards.get(card_id)

    def mined_solutions(self) -> set[str]:
        return {c["solution_id"] for c in self.cards.values()} | set(self._skipped())

    def _skipped_path(self) -> Path:
        return self.path.with_name("skipped.jsonl")

    def _skipped(self) -> list[str]:
        return [r["solution_id"] for r in read_jsonl(self._skipped_path())]

    def mark_skipped(self, solution_id: str, reason: str) -> None:
        rows = list(read_jsonl(self._skipped_path()))
        if solution_id not in {r["solution_id"] for r in rows}:
            rows.append({"solution_id": solution_id, "reason": reason, "at": now_iso()})
            write_jsonl(self._skipped_path(), rows)

    def by_subject(self, subject: str) -> list[dict]:
        return [c for c in self.cards.values() if c.get("subject") == subject]


def public_view(card: dict) -> dict:
    """What a setter is shown: the idea in our words, never the source statement or quote."""
    keys = ("card_id", "subject", "idea_family", "enabling_feature", "move", "obstacle",
            "failure_condition", "example_or_obstruction", "search_tags")
    return {k: card[k] for k in keys if k in card}


LOC_PREFIX = "@located:"


def _source_step(raw: dict, solution_text: str) -> tuple[dict | None, bool]:
    """Locator for the quoted step. Saved outputs carry the locator in place of the quote."""
    quote = raw.get("source_step_quote", "")
    if quote.startswith(LOC_PREFIX):
        loc = json.loads(quote[len(LOC_PREFIX):])
        return loc, True
    return locate(quote, solution_text), False


def build_cards(raw_cards: list[dict], problem: dict, solution: dict, model: str, prompt_version: str,
                fixture: bool = False) -> tuple[list[dict], list[dict]]:
    """Validate mined cards against the source solution. Returns (kept, refused-with-reasons)."""
    kept, refused = [], []
    for raw in raw_cards:
        loc, from_saved = _source_step(raw, solution.get("text", ""))
        problems = card_problems(raw, None)
        if loc is None:
            problems.append("quoted source step does not occur in the solution")
        if problems:
            refused.append({"move": raw.get("move", "")[:160], "problems": problems})
            continue
        card = {k: raw[k] for k in ("enabling_feature", "move", "obstacle", "failure_condition",
                                    "example_or_obstruction", "search_tags", "idea_family", "subject")}
        card["source_gist"] = raw.get("source_gist", "")
        card.update({
            "card_id": "k-" + short_hash(problem["problem_id"], solution["solution_id"], raw["move"], n=10),
            "problem_id": problem["problem_id"], "solution_id": solution["solution_id"],
            "solution_kind": solution.get("kind", ""), "solution_author": solution.get("author", ""),
            "source_urls": [p["url"] for p in problem.get("provenance", []) if p.get("url")],
            "source_name": " ".join(str(x) for x in (problem.get("contest"), problem.get("year"), problem.get("label")) if x),
            "source_step": loc,
            "created": now_iso(), "model": model, "prompt_version": prompt_version, "fixture": fixture,
        })
        kept.append(card)
    return kept, refused


def miner_message(problem: dict, solution: dict) -> str:
    flags = []
    if problem.get("diagram_missing"):
        flags.append("A diagram referred to by the source is missing.")
    if problem.get("notation") == "pdf-text":
        flags.append("The text was extracted from a PDF; some notation may be garbled.")
    kind = {"official": "official solution", "compiled": "solution compiled by the archive maintainers",
            "alternative": "alternative proof", "forum-unverified": "unverified forum post"}.get(solution.get("kind"), "solution")
    return (f"Problem\n-------\n{problem['statement']}\n\n"
            f"Solution ({kind}" + (f", by {solution['author']}" if solution.get("author") else "") + ")\n"
            f"--------\n{solution['text']}\n\n" + (" ".join(flags) + "\n" if flags else ""))


def sanitizer_for(solution_text: str):
    """Saved model outputs are committed, so the verbatim source quote is replaced by its locator."""
    def sanitize(output: dict) -> dict:
        clean = dict(output)
        clean["cards"] = [{**c, "source_step_quote": LOC_PREFIX + json.dumps(locate(c.get("source_step_quote", ""), solution_text))}
                          for c in output.get("cards", [])]
        return clean
    return sanitize


def mine_solution(client, problem: dict, solution: dict, transcript: str = "") -> dict:
    """One model call per solution. Returns {"cards": [...], "refused": [...], "skipped": reason}."""
    version, system = roles.prompt("miner")
    res = client.call(role="miner", prompt_version=version, system=system,
                      user=miner_message(problem, solution), schema=roles.MINER,
                      meta={"stage": "mine", "step": "miner", "candidate_id": solution["solution_id"],
                            "transcript": transcript},
                      sanitize=sanitizer_for(solution.get("text", "")))
    out = res["output"]
    if not out["usable"]:
        return {"cards": [], "refused": [], "skipped": out.get("skip_reason", "not usable"), "cost_usd": res["cost_usd"]}
    model = client.cfg.role_settings("miner")["model"]
    kept, refused = build_cards(out["cards"], problem, solution, model, version, fixture=bool(problem.get("fixture")))
    return {"cards": kept, "refused": refused, "skipped": "", "cost_usd": res["cost_usd"]}
