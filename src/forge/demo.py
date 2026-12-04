"""Offline fixture runs: `forge demo` and `forge controls`.

Everything here uses the replay provider and writes under a separate output directory
(sample_output/ or a temporary directory), never the real collection. The fixture corpus and the
scripted transcripts were written for this project; a result obtained here shows that the plumbing
and the deterministic review code work, and says nothing about what a live model would judge.
"""
from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

from .config import load_config
from .ideas import mine_solution
from .llm.replay import ReplayProvider
from .runner import Run, execute
from .sources.local import import_file
from .util import read_json

FIXTURE_DEVS = {
    # name: (band, subject, route, which fixture cards seed it)
    "dev-combo": ("regional", "number_theory", "combination", ["square", "gap"]),
    "dev-single": ("regional", "number_theory", "single_idea", ["gap"]),
}


def fixture_config(root: Path, out_dir: Path):
    rel = os.path.relpath(out_dir, root)
    return load_config(root, overrides={
        "paths": {"state": f"{rel}/state", "collection": f"{rel}/problems", "cache": f"{rel}/.cache",
                  "failed": f"{rel}/failed_attempts"},
        "model": {"provider": "replay"},
        "budget": {"monthly_ceiling_usd": 1000.0},
        # The scripted fixtures replay one-problem developments; ideation sessions have their own tests.
        "workshop": {"mode": "single"},
        "oeis": {"auto_download": False},
    })


def prepare(run: Run) -> dict[str, str]:
    """Ingest the fixture corpus through the local importer and mine its idea cards (replayed)."""
    ctx, root = run.ctx, run.cfg.root
    import_file(ctx.corpus, root / "fixtures" / "corpus.json", source="fixture-corpus", fixture=True)
    cards: dict[str, str] = {}
    for row in sorted(ctx.corpus.rows.values(), key=lambda r: r["problem_id"]):
        rec = ctx.corpus.text(row["problem_id"])
        for sol in rec["solutions"]:
            tdir = Path("fixtures") / "transcripts" / "mine" / sol["solution_id"]
            if not (root / tdir / "miner.json").exists():
                continue
            out = mine_solution(run.client, {**row, **rec}, sol, transcript=str(tdir))
            for card in out["cards"]:
                ctx.cards.add(card)
            run.record.setdefault("fixture_mining", []).append(
                {"solution": sol["solution_id"], "kept": len(out["cards"]), "refused": out["refused"]})
    ctx.cards.save()
    for card in ctx.cards.cards.values():
        if "unit gap" in card["idea_family"]:
            cards["gap"] = card["card_id"]
        elif "square" in card["idea_family"]:
            cards["square"] = card["card_id"]
    return cards


def new_fixture_dev(run: Run, name: str, cards: dict[str, str]) -> dict:
    band, subject, route, wanted = FIXTURE_DEVS[name]
    cand = run.store.new_candidate(
        band=band, subject=subject, route=route,
        seed={"card_ids": [cards[w] for w in wanted], "avoid": {}},
        run_id=run.run_id, fixture=True, transcript=f"fixtures/transcripts/{name}", salt=name)
    existing = run.store.load_candidate(cand["id"])      # stable id: a rerun finds its earlier self
    if existing is not None:
        return existing
    run.store.save_candidate(cand)
    return cand


def new_review_only(run: Run, path: Path, fixture: bool = True, band: str | None = None) -> dict:
    """Submit a ready-made problem (statement, solution, optional formal claim) for review."""
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    cand = run.store.new_candidate(
        band=band or data["band"], subject=data.get("subject", "algebra"), route=data.get("route", "exploration"),
        seed={"provided": True, "proposal": data["proposal"], "notes": data.get("notes", []), "card_ids": []},
        run_id=run.run_id, fixture=fixture, transcript=data.get("transcript", ""), salt=Path(path).name)
    existing = run.store.load_candidate(cand["id"])
    if existing is not None:
        return existing
    run.store.save_candidate(cand)
    return cand


def run_demo(root: Path, out_dir: Path, names: list[str], log=print, fresh: bool = True) -> dict:
    out_dir = Path(out_dir)
    if fresh and out_dir.exists():
        shutil.rmtree(out_dir)
    cfg = fixture_config(root, out_dir)
    mode = os.environ.get("FORGE_GIT_CHECKPOINT", "off")
    checkpoint = None
    if mode not in ("", "off", "0"):
        from .gitsync import GitCheckpointer
        rel = os.path.relpath(out_dir, root)
        checkpoint = GitCheckpointer(root, [f"{rel}/state", f"{rel}/problems", f"{rel}/failed_attempts"], "demo",
                                      push=mode != "local")
    run = Run(cfg, kind="demo", max_cost_usd=25.0, provider=ReplayProvider(root), log=log, args={"names": names},
              checkpoint=checkpoint, strict_checkpoint=mode == "strict")
    if checkpoint is not None:
        checkpoint.message = f"forge {run.run_id}: state checkpoint"
    results: dict[str, dict] = {}

    def body(r: Run):
        cards = prepare(r)
        r.resume_pending()
        for name in names:
            cand = new_fixture_dev(r, name, cards)
            results[name] = r.process(cand) if cand["status"] == "pending" else cand
        return "completed", f"fixture demo: {', '.join(names)}", None

    record = execute(run, body)
    return {"run": record, "candidates": results, "out_dir": str(out_dir)}


# --- controls --------------------------------------------------------------------------------
def _child(root: Path, out_dir: Path, name: str, fault: str = "") -> subprocess.CompletedProcess:
    env = {**os.environ, "FORGE_ROOT": str(root)}
    env.pop("FORGE_FAULT", None)
    if fault:
        env["FORGE_FAULT"] = fault
        env["FORGE_FAULT_COUNTER"] = str(Path(out_dir) / ".fault-counter")
    return subprocess.run([sys.executable, "-m", "forge.cli", "demo", "--name", name, "--out", str(out_dir), "--keep"],
                          env=env, capture_output=True, text=True, cwd=root)


def _published(out_dir: Path) -> list[str]:
    pdir = Path(out_dir) / "problems"
    return sorted(str(p.parent.relative_to(pdir)) for p in pdir.glob("*/*/statement.md")) if pdir.exists() else []


def run_controls(root: Path, workdir: Path | None = None, log=print) -> list[dict]:
    """Four negative or recovery controls plus one positive control, on the real review code."""
    tmp = Path(workdir) if workdir else Path(tempfile.mkdtemp(prefix="forge-controls-"))
    results = []

    # 1-3: candidates submitted for review; each must be stopped by a deterministic check.
    out = tmp / "negatives"
    cfg = fixture_config(root, out)
    run = Run(cfg, kind="controls", max_cost_usd=25.0, provider=ReplayProvider(root), log=lambda s: None)
    expectations = [
        ("disguised-copy", "disguised known problem is rejected", "originality"),
        ("false-conjecture", "false conjecture cannot reach the collection", "correctness"),
        ("inflated-identity", "routine shortcut defeats an inflated difficulty label", "difficulty"),
    ]
    done: dict[str, dict] = {}

    counts: dict[str, int] = {}

    def body(r: Run):
        prepare(r)
        for name, _, _ in expectations:
            cand = new_review_only(r, root / "fixtures" / "candidates" / f"{name}.json")
            done[name] = r.process(cand)
        counts["free"] = len([c for c in r.provider.calls if c.role != "miner"])
        # A sound problem that the (scripted) web search finds on a public page under other letters,
        # while the (scripted) judge waves it through: the deterministic comparison must overrule.
        done["online-known"] = r.process(new_review_only(r, root / "fixtures" / "candidates" / "online-known.json"))
        return "completed", "negative controls", None

    execute(run, body)
    for name, claim, gate in expectations:
        cand = done[name]
        g = (cand["decision"] or {}).get("gates", {}).get(gate, {})
        ok = cand["status"] == "rejected" and g.get("status") == "reject" and not _published(out)
        results.append({"control": claim, "passed": bool(ok), "kind": "deterministic check (no model judgment involved)",
                        "detail": "; ".join(g.get("reasons", []))[:300] or f"status {cand['status']}",
                        "candidate": cand["id"]})
    results[-1]["note"] = f"model calls made for the three negative candidates: {counts.get('free')}"
    cand = done["online-known"]
    g = (cand["decision"] or {}).get("gates", {}).get("originality", {})
    lenient = (cand["artifacts"].get("prior_art") or {}).get("judgment", {}).get("verdict") == "related_work_only"
    ok = cand["status"] == "rejected" and g.get("status") == "reject" and lenient and not _published(out) \
        and any("public page contains this problem" in r for r in g.get("reasons", []))
    results.append({"control": "a problem already public online is rejected, even past a lenient judge",
                    "passed": bool(ok),
                    "kind": "deterministic comparison with fetched page text; the search results themselves are "
                            "scripted fixture evidence (no live web search)",
                    "detail": "; ".join(g.get("reasons", []))[:300] or f"status {cand['status']}",
                    "candidate": cand["id"]})

    # 4: recovery. Kill the worker at three different points, resume each time.
    out = tmp / "recovery"
    steps = []
    for fault in ("after_issue:3", "after_provider_before_save:5", "after_publish_before_state:1"):
        p = _child(root, out, "dev-combo", fault=fault)
        steps.append({"fault": fault, "exit_code": p.returncode, "published_after_crash": _published(out)})
        counter = out / ".fault-counter"
        if counter.exists():
            counter.unlink()
    final = _child(root, out, "dev-combo")
    published = _published(out)
    index = read_json(out / "state" / "collection.json", default=[])
    ledger = [json.loads(line) for f in sorted((out / "state" / "ledger").glob("*.jsonl")) for line in f.read_text().splitlines() if line.strip()]
    uncertain = [e for e in ledger if e["event"] == "uncertain"]
    completed_ids = [e["request_id"] for e in ledger if e["event"] == "completed"]
    ok = (all(s["exit_code"] == 137 for s in steps) and final.returncode == 0 and len(published) == 1
          and len(index) == 1 and len(completed_ids) == len(set(completed_ids)) and len(uncertain) >= 2)
    results.append({"control": "interrupted run resumes without publishing the same problem twice",
                    "passed": bool(ok), "kind": "deterministic plumbing",
                    "detail": f"3 kills (exit codes {[s['exit_code'] for s in steps]}), then a clean resume: "
                              f"{len(published)} folder, {len(index)} index entry, {len(uncertain)} request(s) recorded as "
                              f"possibly billed, {len(completed_ids)} completed requests, none repeated",
                    "steps": steps, "stderr_tail": final.stderr[-300:]})

    # 5: positive control through the same gates.
    out = tmp / "positive"
    demo = run_demo(root, out, ["dev-combo"], log=lambda s: None)
    cand = demo["candidates"]["dev-combo"]
    gates = (cand["decision"] or {}).get("gates", {})
    ok = cand["status"] == "accepted" and all(gates[g]["status"] == "pass" for g in ("correctness", "originality", "editorial")) \
        and len(_published(out)) == 1
    results.append({"control": "a sound candidate passes the same gates (positive control)", "passed": bool(ok),
                    "kind": "deterministic checks ran for real; the reviewers' judgments are scripted fixture transcripts",
                    "detail": f"status {cand['status']}, published {_published(out)}", "candidate": cand["id"]})
    for r in results:
        log(("PASS  " if r["passed"] else "FAIL  ") + r["control"] + "\n      " + r["kind"] + "\n      " + r["detail"])
    return results
