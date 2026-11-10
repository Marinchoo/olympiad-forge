"""Source corpus: a committed index without source text, and a local text cache.

index row (state/corpus/index.jsonl):
  problem_id, contest, year, label, aliases, subject_hint, fixture,
  provenance: [{source, url, retrieved, sha256, solution_kinds}],
  solutions: [{solution_id, kind, author, url, retrieved, fp}],
  fp (statement fingerprint), diagram_missing, notation

Full text lives in <cache>/corpus/<problem_id>.json and is refetched on demand, because most
sources ask for links rather than copies. Fixture problems (written for this project) keep their
text in fixtures/corpus/ and are flagged `fixture: true`.
"""
from __future__ import annotations

from pathlib import Path

from .review.normalize import similarity
from .util import read_json, read_jsonl, write_json, write_jsonl

SOLUTION_KINDS = ("official", "compiled", "alternative", "forum-unverified")


class Corpus:
    def __init__(self, cfg, index_path: Path | None = None, text_dirs: list[Path] | None = None):
        self.cfg = cfg
        self.index_path = Path(index_path) if index_path else cfg.state_dir / "corpus" / "index.jsonl"
        self.text_dirs = text_dirs or [cfg.cache_dir / "corpus", cfg.root / "fixtures" / "corpus"]
        self.rows: dict[str, dict] = {r["problem_id"]: r for r in read_jsonl(self.index_path)}

    def __len__(self) -> int:
        return len(self.rows)

    def save(self) -> None:
        write_jsonl(self.index_path, [self.rows[k] for k in sorted(self.rows)])

    def upsert(self, row: dict) -> None:
        self.rows[row["problem_id"]] = row

    def text(self, problem_id: str) -> dict | None:
        """Full record with statement and solution text, if available locally."""
        for d in self.text_dirs:
            rec = read_json(Path(d) / f"{problem_id}.json")
            if rec:
                return rec
        return None

    def save_text(self, record: dict) -> None:
        write_json(self.text_dirs[0] / f"{record['problem_id']}.json", record)

    def scope(self) -> dict:
        sources: dict[str, int] = {}
        for r in self.rows.values():
            for p in r.get("provenance", []):
                sources[p["source"]] = sources.get(p["source"], 0) + 1
        return {"problems": len(self.rows), "by_source": dict(sorted(sources.items()))}

    def entry(self, problem_id: str, statement_fp: dict, proof_fp: dict | None) -> dict | None:
        """Similarity record of one corpus problem against a candidate."""
        r = self.rows.get(problem_id)
        if r is None:
            return None
        s = similarity(statement_fp, r["fp"])
        proof = 0.0
        if proof_fp is not None:
            for sol in r.get("solutions", []):
                if sol.get("fp"):
                    proof = max(proof, similarity(proof_fp, sol["fp"])["score"])
        return {
            "neighbor_id": r["problem_id"], "kind": "corpus",
            "name": " ".join(str(x) for x in (r.get("contest"), r.get("year"), r.get("label")) if x),
            "urls": [p["url"] for p in r.get("provenance", []) if p.get("url")],
            "statement": s, "proof_score": round(proof, 4),
            "score": max(s["score"], 0.0),
            "fixture": bool(r.get("fixture")),
        }

    def neighbors(self, statement_fp: dict, proof_fp: dict | None, k: int) -> list[dict]:
        """Nearest corpus problems by statement similarity and, separately, by proof structure."""
        scored = [self.entry(pid, statement_fp, proof_fp) for pid in self.rows]
        by_statement = sorted(scored, key=lambda n: -n["score"])[:k]
        by_proof = [n for n in sorted(scored, key=lambda n: -n["proof_score"])[:k] if n["proof_score"] >= 0.3]
        seen, out = set(), []
        for n in by_statement + by_proof:
            if n["neighbor_id"] not in seen:
                seen.add(n["neighbor_id"])
                out.append(n)
        return out
