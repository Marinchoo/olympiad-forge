"""The accepted collection: machine index, browsable index, and pattern statistics.

state/collection.json is the authority for "what has been published"; problems/INDEX.md and
problems/index.json are regenerated from it. Fixture demos write to sample_output/ through a
separate Collection instance and never touch the real one.
"""
from __future__ import annotations

import re
from collections import Counter
from pathlib import Path

from .review.normalize import similarity
from .util import read_json, write_json, atomic_write_text


def _words(text: str) -> set[str]:
    return {w for w in re.findall(r"[a-z]{3,}", (text or "").lower())
            if w not in {"the", "and", "that", "with", "for", "are", "then", "this", "from", "has", "have"}}


def text_overlap(a: str, b: str) -> float:
    wa, wb = _words(a), _words(b)
    if len(wa) < 4 or len(wb) < 4:
        return 0.0
    return len(wa & wb) / len(wa | wb)


class Collection:
    def __init__(self, index_path: Path, problems_dir: Path):
        self.index_path = Path(index_path)
        self.problems_dir = Path(problems_dir)
        self.entries: list[dict] = read_json(self.index_path, default=[]) or []

    def ids(self) -> set[str]:
        return {e["id"] for e in self.entries}

    def get(self, pid: str) -> dict | None:
        return next((e for e in self.entries if e["id"] == pid), None)

    def add(self, entry: dict) -> bool:
        """Insert or refresh one entry. Returns False when it was already present (idempotent)."""
        existing = self.get(entry["id"])
        if existing is not None:
            if existing == entry:
                return False
            self.entries = [entry if e["id"] == entry["id"] else e for e in self.entries]
        else:
            self.entries.append(entry)
        self.entries.sort(key=lambda e: (e["band"], e["id"]))
        write_json(self.index_path, self.entries)
        return existing is None

    # --- neighbours and siblings -------------------------------------------------------------
    def neighbors(self, statement_fp: dict, proof_fp: dict | None, k: int) -> list[dict]:
        out = []
        for e in self.entries:
            s = similarity(statement_fp, e["statement_fp"])
            proof = similarity(proof_fp, e["proof_fp"])["score"] if proof_fp and e.get("proof_fp") else 0.0
            out.append({"neighbor_id": e["id"], "kind": "output", "name": f"collection {e['band']}/{e['id']}",
                        "statement": s, "proof_score": round(proof, 4), "score": s["score"]})
        return sorted(out, key=lambda n: -max(n["score"], n["proof_score"]))[:k]

    def sibling_suspects(self, proposal: dict, threshold: float) -> list[dict]:
        """Accepted problems that may ask for the same discovery in a different costume."""
        out = []
        for e in self.entries:
            obs = text_overlap(proposal.get("decisive_observation", ""), e.get("decisive_observation", ""))
            same_family = _norm(proposal.get("idea_family")) == _norm(e.get("idea_family")) != ""
            same_pattern = _norm(proposal.get("proof_pattern")) == _norm(e.get("proof_pattern")) != ""
            same_extremal = _norm(proposal.get("extremal_example")) == _norm(e.get("extremal_example")) != ""
            score = max(obs, 0.8 if (same_family and same_pattern) else 0.0,
                        0.6 if (same_family and same_extremal) else 0.0)
            if score >= min(threshold, 0.6):
                out.append({"neighbor_id": e["id"], "kind": "output", "observation_overlap": round(obs, 3),
                            "same_family": same_family, "same_pattern": same_pattern,
                            "same_extremal": same_extremal, "score": round(score, 3)})
        return sorted(out, key=lambda s: -s["score"])

    # --- statistics --------------------------------------------------------------------------
    def patterns(self) -> dict:
        fam = Counter(_norm(e.get("idea_family")) for e in self.entries if e.get("idea_family"))
        forms = Counter(_norm(e.get("statement_form")) for e in self.entries if e.get("statement_form"))
        proofs = Counter(_norm(e.get("proof_pattern")) for e in self.entries if e.get("proof_pattern"))
        extremal = Counter(_norm(e.get("extremal_example")) for e in self.entries if e.get("extremal_example"))
        subjects = Counter(e.get("subject", "") for e in self.entries)
        return {"total": len(self.entries), "idea_families": dict(fam.most_common()),
                "statement_forms": dict(forms.most_common()), "proof_patterns": dict(proofs.most_common()),
                "extremal_examples": dict(extremal.most_common()), "subjects": dict(subjects)}

    def overused(self, max_share: float) -> dict:
        p = self.patterns()
        n = max(p["total"], 1)

        def heavy(counter: dict) -> list[str]:
            return [k for k, v in counter.items() if v >= 2 and v / n > max_share]

        return {"idea_families": heavy(p["idea_families"]), "statement_forms": heavy(p["statement_forms"]),
                "proof_patterns": heavy(p["proof_patterns"])}

    # --- browsable index ---------------------------------------------------------------------
    def write_browsable(self, title: str = "Problem collection") -> None:
        lines = [f"# {title}", "",
                 f"{len(self.entries)} accepted problem{'' if len(self.entries) == 1 else 's'}. "
                 "Every problem still needs human review before contest use.",
                 ""]
        by_band: dict[str, list[dict]] = {}
        for e in self.entries:
            by_band.setdefault(e["band"], []).append(e)
        for band in sorted(by_band):
            lines += [f"## {band}", "", "| Problem | Subject | Idea family | Accepted | Opening |", "|---|---|---|---|---|"]
            for e in by_band[band]:
                opening = re.sub(r"\s+", " ", e.get("opening", "")).replace("|", "\\|")
                tag = " (fixture)" if e.get("fixture") else ""
                lines.append(f"| [{e['id']}]({band}/{e['id']}/statement.md){tag} | {e.get('subject', '')} | "
                             f"{e.get('idea_family', '')} | {e.get('accepted', '')[:10]} | {opening} |")
            lines.append("")
        atomic_write_text(self.problems_dir / "INDEX.md", "\n".join(lines))
        write_json(self.problems_dir / "index.json", [
            {k: e[k] for k in ("id", "band", "band_target", "subject", "idea_family", "statement_form",
                               "accepted", "path", "fixture") if k in e} for e in self.entries])


def _norm(s: str | None) -> str:
    return re.sub(r"[^a-z0-9]+", " ", (s or "").lower()).strip()
