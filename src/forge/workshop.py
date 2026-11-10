"""Choosing what the setter works on: subject, route, idea cards or a starting object.

Sampling follows the configured weights and leans toward underexplored material: a card is less
likely to be drawn the more often it has been used and the larger its idea family already is in
the collection.
"""
from __future__ import annotations

import random
import tomllib
from collections import Counter

from .collection import _norm


class NoSeeds(Exception):
    pass


def _weighted(rng: random.Random, weights: dict[str, float]) -> str:
    items = [(k, float(v)) for k, v in weights.items() if float(v) > 0]
    if not items:
        raise NoSeeds("all weights are zero")
    total = sum(w for _, w in items)
    x = rng.random() * total
    for k, w in items:
        x -= w
        if x <= 0:
            return k
    return items[-1][0]


def load_objects(cfg) -> dict[str, list[str]]:
    path = cfg.root / "config" / "objects.toml"
    if not path.exists():
        return {}
    with path.open("rb") as fh:
        return tomllib.load(fh)


def load_anchors(cfg) -> dict[str, list[dict]]:
    path = cfg.root / "config" / "anchors.toml"
    if not path.exists():
        return {}
    with path.open("rb") as fh:
        return tomllib.load(fh)


def choose_seed(cfg, cards, collection, store, rng: random.Random, subject: str | None = None,
                route: str | None = None, include_fixture_cards: bool = False, batch_id: str = "") -> dict:
    subject = subject or _weighted(rng, cfg.data["subjects"])
    route = route or _weighted(rng, cfg.data["routes"])
    pool = [c for c in cards.by_subject(subject) if include_fixture_cards or not c.get("fixture")]
    everyone = store.candidates()
    used = Counter(cid for c in everyone for cid in c.get("seed", {}).get("card_ids", []))
    families = Counter(_norm(e.get("idea_family")) for e in collection.entries)
    # Within one batch a card is used at most once, and other cards from the same source problem
    # are strongly disfavoured: in the first live run one problem's cards produced three
    # candidates out of five, all relatives of that problem.
    by_id = {c["card_id"]: c for c in pool}
    batch_cards = {cid for c in everyone if batch_id and c.get("batch_id") == batch_id
                   for cid in c.get("seed", {}).get("card_ids", [])}
    batch_problems = {by_id[cid]["problem_id"] for cid in batch_cards if cid in by_id}

    def weight(card: dict) -> float:
        w = 1.0 / ((1 + used[card["card_id"]]) ** 2 * (1 + families[_norm(card.get("idea_family"))]))
        return w * (0.2 if card["problem_id"] in batch_problems else 1.0)

    def draw(exclude_problem: str | None = None) -> dict | None:
        cands = [c for c in pool if c["problem_id"] != exclude_problem and c["card_id"] not in batch_cards]
        if not cands:
            return None
        ws = [weight(c) for c in cands]
        return rng.choices(cands, weights=ws, k=1)[0]

    seed: dict = {"card_ids": [], "avoid": collection.overused(cfg.data["review"]["max_family_share"])}
    if route == "combination":
        first = draw()
        second = draw(exclude_problem=first["problem_id"]) if first else None
        if first and second:
            seed["card_ids"] = [first["card_id"], second["card_id"]]
        else:
            route = "single_idea" if first else "exploration"
            if first:
                seed["card_ids"] = [first["card_id"]]
    elif route == "single_idea":
        first = draw()
        if first:
            seed["card_ids"] = [first["card_id"]]
        else:
            route = "exploration"
    if route == "exploration":
        objects = load_objects(cfg).get(subject, [])
        if not objects:
            raise NoSeeds(f"no idea cards and no exploration objects for {subject}")
        seen = Counter(c.get("seed", {}).get("object", "") for c in store.candidates())
        ws = [1.0 / (1 + seen[o]) for o in objects]
        seed["object"] = rng.choices(objects, weights=ws, k=1)[0]
    return {"subject": subject, "route": route, "seed": seed}
