"""Command line interface. `forge --help` lists the commands."""
from __future__ import annotations

import argparse
import json
import os
import random
import re
import sys
from collections import Counter
from pathlib import Path

from .budget import month_totals
from .config import ROUTES, SUBJECTS, load_config
from .util import month_key, read_json


def _checkpointer(cfg, run_id_holder: dict, mode: str):
    if mode in ("", "off", "0"):
        return None
    from .gitsync import GitCheckpointer
    paths = [cfg.data["paths"]["state"], cfg.data["paths"]["collection"], cfg.data["paths"].get("failed", "failed_attempts")]
    cp = GitCheckpointer(cfg.root, paths, run_id_holder.get("id", "run"), push=mode != "local")
    return cp


def _make_run(cfg, kind: str, max_cost: float | None, args: dict, provider=None):
    from .runner import Run
    mode = os.environ.get("FORGE_GIT_CHECKPOINT", "off")
    holder: dict = {}
    cp = _checkpointer(cfg, holder, mode)
    run = Run(cfg, kind=kind, max_cost_usd=max_cost, checkpoint=cp, strict_checkpoint=mode == "strict", args=args,
              provider=provider)
    if cp is not None:
        cp.run_id = run.run_id
        cp.message = f"forge {run.run_id}: state checkpoint"
    return run


def _report(rec: dict) -> int:
    print(f"\nrun {rec['id']} ended: {rec['outcome']} - {rec['detail']}")
    print(f"  spent ${rec.get('spent_usd', 0):.4f} of ${rec['limit_usd']:.2f} (month to date ${rec.get('month_spent_usd', 0):.4f})")
    if rec.get("batch"):
        b = rec["batch"]
        print(f"  batch {b['id']} [{b['band']}]: {b['accepted']}/{b['requested']} accepted"
              + (f", shortfall {b['shortfall']}" if b["shortfall"] else ""))
    for cid in rec["accepted"]:
        print(f"  accepted {cid}")
    for cid in rec["accepted_other_band"]:
        print(f"  accepted in a lower band (does not fill the request): {cid}")
    if rec.get("rejection_summary"):
        print("  not accepted: " + ", ".join(f"{k} x{v}" for k, v in rec["rejection_summary"].items()))
    if rec.get("pending_left"):
        print(f"  pending for `forge resume`: {', '.join(rec['pending_left'])}")
    fa = rec.get("failed_attempts") or {}
    for sess in rec.get("sessions", []):
        print(f"  session {sess['id']}: {sess['sketches']} sketches, {sess['dropped']} dropped, "
              f"{len(sess['candidates'])} sent to full review")
    if rec.get("sketches_dropped_by"):
        print("  sketches dropped at: " + ", ".join(f"{k} x{v}" for k, v in rec["sketches_dropped_by"].items()))
    if fa.get("attempts"):
        print(f"  {fa['attempts']} attempt(s) not accepted so far; reasons and reviews in failed_attempts/INDEX.md")
    for e in rec.get("errors", [])[:3]:
        print(f"  error: {e.get('error')}")
    if os.environ.get("FORGE_GIT_CHECKPOINT", "off") in ("", "off", "0"):
        print("  state is saved on disk but not committed: `git add state problems failed_attempts && git commit` (and push), "
              "or run with FORGE_GIT_CHECKPOINT=stage to commit and push automatically")
    return 0 if rec["outcome"] in ("completed", "nothing_to_do", "goal_reached", "budget_exhausted",
                                   "monthly_ceiling_reached", "shortfall", "paused", "no_seeds") else 1


# --- commands ----------------------------------------------------------------------------------
def cmd_generate(a) -> int:
    from .runner import execute, generate_body
    cfg = load_config()
    cfg.band_rank(a.difficulty)
    run = _make_run(cfg, "generate", a.max_cost_usd, {"difficulty": a.difficulty, "count": a.count})
    return _report(execute(run, generate_body(a.difficulty, a.count, subject=a.subject, route=a.route)))


def cmd_resume(a) -> int:
    from .runner import execute, resume_body
    cfg = load_config()
    run = _make_run(cfg, "resume", a.max_cost_usd, {})
    return _report(execute(run, resume_body()))


def cmd_scheduled(a) -> int:
    from .runner import execute, is_paused, scheduled_body
    cfg = load_config()
    prof = cfg.data["scheduled"]
    if is_paused(cfg):
        print("scheduled runs are paused (forge.toml [scheduled] paused = true, or FORGE_PAUSED=1)")
        return 0
    run = _make_run(cfg, "scheduled", float(prof["max_cost_usd"]), {"profile": prof})
    return _report(execute(run, scheduled_body()))


def cmd_paused(a) -> int:
    """Exit 0 if scheduled runs are paused, 1 otherwise (used by the workflow before anything else)."""
    from .runner import is_paused
    paused = is_paused(load_config())
    print("paused" if paused else "not paused")
    return 0 if paused else 1


def cmd_mine(a) -> int:
    from .runner import execute
    cfg = load_config()
    run = _make_run(cfg, "mine", a.max_cost_usd, {"limit": a.limit})

    def body(r):
        mined = r.mine(a.limit)
        r.record["mined"] = mined
        return "completed", f"mined {mined['solutions']} solutions: {mined['cards']} cards kept, {mined['refused']} refused", None
    return _report(execute(run, body))


def cmd_review(a) -> int:
    from .demo import new_review_only
    from .runner import execute
    cfg = load_config()
    run = _make_run(cfg, "review", a.max_cost_usd, {"file": a.file})

    def body(r):
        cand = new_review_only(r, Path(a.file), fixture=False, band=a.difficulty)
        if cand["status"] == "pending":
            r.process(cand)
        print(f"candidate {cand['id']}: {cand['status']}")
        for reason in (cand.get("decision") or {}).get("reasons", []):
            print(f"  - {reason}")
        return "completed", f"reviewed {cand['id']}: {cand['status']}", None
    return _report(execute(run, body))


def cmd_status(a) -> int:
    from .collection import Collection
    from .corpus import Corpus
    from .ideas import CardStore
    from .store import Store
    cfg = load_config()
    store = Store(cfg)
    coll = Collection(cfg.state_dir / "collection.json", cfg.collection_dir)
    cands = store.candidates()
    by_status = Counter(c["status"] for c in cands)
    months = month_totals(store.ledger_dir)
    cur = months.get(month_key(), {"total_usd": 0.0, "uncertain_usd": 0.0})
    runs = [r for r in store.runs() if r][-(a.runs):]
    data = {
        "collection": {"total": len(coll.entries), "by_band": dict(Counter(e["band"] for e in coll.entries))},
        "candidates": dict(by_status),
        "pending": [{"id": c["id"], "stage": c["stage"], "band": c["band_target"], "failures": len(c.get("stage_failures", []))}
                    for c in cands if c["status"] == "pending"],
        "open_batch": store.open_batch(),
        "month": {"key": month_key(), **cur, "ceiling_usd": cfg.data["budget"]["monthly_ceiling_usd"]},
        "corpus": Corpus(cfg).scope(),
        "idea_cards": len(CardStore(cfg.state_dir / "ideas" / "cards.jsonl")),
        "scheduled": {**cfg.data["scheduled"], "paused_env": os.environ.get("FORGE_PAUSED", "")},
        "recent_runs": [{k: r.get(k) for k in ("id", "kind", "status", "outcome", "detail", "spent_usd", "started",
                                               "ended", "batch", "rejection_summary")} for r in runs],
    }
    if a.json:
        print(json.dumps(data, indent=2, ensure_ascii=False))
        return 0
    print(f"collection: {data['collection']['total']} accepted " + json.dumps(data["collection"]["by_band"]))
    print(f"candidates: {dict(by_status) or 'none yet'}")
    for p in data["pending"]:
        print(f"  pending {p['id']} [{p['band']}] at stage {p['stage']}" + (f" ({p['failures']} failed attempt(s))" if p["failures"] else ""))
    ob = data["open_batch"]
    if ob:
        print(f"open batch {ob['id']} [{ob['band']}]: {len(ob['accepted'])}/{ob['count']} accepted, {ob['candidates_started']} candidates started")
    m = data["month"]
    print(f"spend {m['key']}: ${m.get('total_usd', 0):.4f} of ${m['ceiling_usd']:.2f} monthly ceiling"
          + (f" (includes ${m.get('uncertain_usd', 0):.4f} reserved for requests with unknown outcome)" if m.get("uncertain_usd") else ""))
    print(f"corpus: {data['corpus']['problems']} problems {data['corpus']['by_source']}; idea cards: {data['idea_cards']}")
    sessions = store.sessions.all()
    if sessions:
        open_ = [x["id"] for x in sessions if x["status"] not in ("done", "failed")]
        n_sk = sum(len(x.get("sketches", [])) for x in sessions)
        n_sel = sum(len(x.get("selected", [])) for x in sessions)
        print(f"ideation sessions: {len(sessions)} ({n_sk} sketches, {n_sel} sent to full review)"
              + (f"; open: {', '.join(open_)}" if open_ else "") + " - see failed_attempts/SKETCHES.md")
    print(f"workshop mode: {cfg.data['workshop'].get('mode', 'sessions')}")
    sch = data["scheduled"]
    print(f"scheduled profile: {sch['count']} x {sch['difficulty']} per run, ${sch['max_cost_usd']} per run, cron '{sch['cron']}'"
          + (" [PAUSED]" if sch.get("paused") or sch["paused_env"] in ("1", "true", "yes") else ""))
    print("recent runs:")
    for r in data["recent_runs"]:
        why = r["outcome"] or "still open (running, or killed without a close record)"
        print(f"  {r['id']} {r['kind']}: {why}" + (f" - {r['detail']}" if r.get("detail") else "")
              + (f" [${r['spent_usd']:.4f}]" if r.get("spent_usd") is not None else ""))
        if r.get("rejection_summary"):
            print("      not accepted: " + ", ".join(f"{k} x{v}" for k, v in r["rejection_summary"].items()))
    if not data["recent_runs"]:
        print("  none")
    return 0


def cmd_ingest(a) -> int:
    from .corpus import Corpus
    from .sources.registry import ingest
    cfg = load_config()
    corpus = Corpus(cfg)
    years = [int(y) for y in re.split(r"[,\s]+", a.years) if y] if a.years else None
    counts = ingest(cfg, corpus, a.source, years=years, limit=a.limit, refresh=a.refresh)
    print(json.dumps(counts, indent=2))
    return 0


def cmd_import(a) -> int:
    from .corpus import Corpus
    from .sources.local import import_file
    cfg = load_config()
    corpus = Corpus(cfg)
    total = Counter()
    for path in a.paths:
        total.update(import_file(corpus, Path(path), source=a.source))
    print(json.dumps(dict(total)))
    return 0


def cmd_import_aops(a) -> int:
    from .corpus import Corpus
    from .sources.aops import import_saved
    cfg = load_config()
    corpus = Corpus(cfg)
    total = Counter()
    for path in a.paths:
        total.update(import_saved(corpus, Path(path), contest=a.contest, year=a.year, label=a.label, url=a.url or ""))
    corpus.save()
    print(json.dumps(dict(total)))
    return 0


def cmd_demo(a) -> int:
    from .config import find_root
    from .demo import FIXTURE_DEVS, run_demo
    root = find_root()
    names = [a.name] if a.name else list(FIXTURE_DEVS)
    out = Path(a.out) if a.out else root / "sample_output"
    res = run_demo(root, out, names, fresh=not a.keep)
    for name, cand in res["candidates"].items():
        where = (cand.get("published") or {}).get("path", "")
        print(f"{name}: {cand['id']} -> {cand['status']}" + (f" at {out.name}/{where}" if where else ""))
        for reason in (cand.get("decision") or {}).get("reasons", [])[:4]:
            print(f"    {reason}")
    print("(fixture run: replayed transcripts, sample output only; not part of the real collection)")
    return 0 if res["run"]["outcome"] == "completed" else 1


def cmd_controls(a) -> int:
    from .config import find_root
    from .demo import run_controls
    results = run_controls(find_root(), Path(a.workdir) if a.workdir else None)
    if a.json:
        print(json.dumps(results, indent=2))
    return 0 if all(r["passed"] for r in results) else 1


def cmd_index(a) -> int:
    from .collection import Collection
    cfg = load_config()
    coll = Collection(cfg.state_dir / "collection.json", cfg.collection_dir)
    coll.write_browsable()
    print(f"wrote {cfg.collection_dir / 'INDEX.md'} ({len(coll.entries)} problems)")
    return 0


def cmd_audit(a) -> int:
    """Pattern statistics, sibling clusters, and a random sample of accepted work and near misses."""
    from .collection import Collection, _norm
    from .store import Store
    cfg = load_config()
    coll = Collection(cfg.state_dir / "collection.json", cfg.collection_dir)
    store = Store(cfg)
    pat = coll.patterns()
    print(json.dumps(pat, indent=2, ensure_ascii=False))
    clusters: dict[tuple, list[str]] = {}
    for e in coll.entries:
        clusters.setdefault((_norm(e.get("idea_family")), _norm(e.get("proof_pattern"))), []).append(e["id"])
    print("\nsibling clusters (same idea family and proof pattern):")
    shown = False
    for key, ids in clusters.items():
        if len(ids) > 1:
            shown = True
            print(f"  {key[0]} / {key[1]}: {', '.join(ids)}")
    if not shown:
        print("  none")
    rng = random.Random(a.seed)
    accepted = rng.sample(coll.entries, min(a.sample, len(coll.entries)))
    misses = [c for c in store.candidates() if c["status"] in ("rejected", "quarantined") and c["artifacts"].get("verify")]
    misses = rng.sample(misses, min(a.sample, len(misses)))
    print(f"\nrandom sample of {len(accepted)} accepted problem(s) to read:")
    for e in accepted:
        print(f"  {cfg.data['paths']['collection']}/{e['path']}  ({e.get('idea_family', '')})")
    print(f"\nrandom sample of {len(misses)} near miss(es) (reviewed, not accepted):")
    for c in misses:
        why = "; ".join((c.get("decision") or {}).get("reasons", [])[:2])
        print(f"  {cfg.data['paths']['state']}/candidates/{c['id']}.json  [{c['status']}] {why[:160]}")
    return 0


def cmd_retire(a) -> int:
    """Withdraw an accepted problem (for example the weaker of two siblings) from the collection."""
    import shutil
    from .collection import Collection
    from .store import Store
    from .util import now_iso, write_json
    cfg = load_config()
    coll = Collection(cfg.state_dir / "collection.json", cfg.collection_dir)
    entry = coll.get(a.id)
    if entry is None:
        print(f"{a.id} is not in the collection", file=sys.stderr)
        return 1
    src = cfg.collection_dir / entry["band"] / entry["id"]
    dst = cfg.collection_dir / "_retired" / entry["band"] / entry["id"]
    dst.parent.mkdir(parents=True, exist_ok=True)
    if src.exists():
        shutil.move(str(src), str(dst))
    coll.entries = [e for e in coll.entries if e["id"] != a.id]
    write_json(coll.index_path, coll.entries)
    coll.write_browsable()
    retired = read_json(cfg.state_dir / "retired.json", default=[]) or []
    retired.append({"id": a.id, "band": entry["band"], "reason": a.reason, "at": now_iso(),
                    "statement_fp": entry["statement_fp"]})
    write_json(cfg.state_dir / "retired.json", retired)
    store = Store(cfg)
    cand = store.load_candidate(a.id)
    if cand:
        cand["status"] = "rejected"
        cand["decision"] = {**(cand.get("decision") or {}), "outcome": "retired", "reasons": [f"retired by a human: {a.reason}"]}
        store.save_candidate(cand)
    _refresh_failures(cfg, store)
    print(f"retired {a.id}: moved to {dst.relative_to(cfg.root)}; it still blocks exact repeats")
    return 0


def _refresh_failures(cfg, store) -> dict:
    from .failures import sync
    from .ideas import CardStore
    return sync(cfg, store, CardStore(cfg.state_dir / "ideas" / "cards.jsonl"))


def cmd_rate(a) -> int:
    """Record your own verdict on a problem or candidate; triage judges use these as calibration."""
    from .collection import Collection
    from .ratings import add_rating
    from .store import Store
    cfg = load_config()
    store = Store(cfg)
    cand = store.load_candidate(a.id)
    statement = ""
    if cand and cand.get("artifacts", {}).get("develop", {}).get("proposal"):
        statement = cand["artifacts"]["develop"]["proposal"]["statement"]
    else:
        entry = Collection(cfg.state_dir / "collection.json", cfg.collection_dir).get(a.id)
        path = cfg.collection_dir / entry["band"] / entry["id"] / "statement.md" if entry else None
        if path and path.exists():
            statement = path.read_text(encoding="utf-8").split("\n", 2)[-1]
    if not statement.strip():
        print(f"no statement found for {a.id}", file=sys.stderr)
        return 1
    try:
        row = add_rating(cfg.state_dir, a.id, a.rating, a.note, statement)
    except ValueError as e:
        print(str(e), file=sys.stderr)
        return 2
    print(f"rated {a.id}: {row['rating']}/5" + (f" ({row['note']})" if row["note"] else ""))
    return 0


def cmd_estimate(a) -> int:
    """What a session and a batch are likely to cost, from what each role cost in past live runs."""
    from .estimate import session_estimate
    from .store import Store
    cfg = load_config()
    est = session_estimate(cfg, Store(cfg).ledger_dir)
    print(f"profile: {cfg.data.get('profile') or 'none'}; provider: {cfg.data['model']['provider']}")
    print("per call, by role (rescaled to the configured model):")
    for role, r in est["roles"].items():
        print(f"  {role:13s} ${r['usd']:.3f}  {r['model']:20s} ({r['source']}" + (f", {r['calls_seen']} calls" if r["calls_seen"] else "") + ")")
    print(f"ideation part of a session: about ${est['ideation']:.2f}")
    print(f"one sketch through every review: about ${est['per_full_review']:.2f}")
    print(f"one session: about ${est['session_low']:.2f} (picks rejected early) to ${est['session_high']:.2f} (both fully reviewed)")
    if a.budget:
        lo, hi = est["session_low"], est["session_high"]
        print(f"with ${a.budget:.2f}: roughly {int(a.budget // hi)} to {int(a.budget // lo)} sessions")
    print("These are estimates. The ledger records what each call really cost (OpenRouter reports it exactly).")
    return 0


def cmd_check(a) -> int:
    """Two tiny live calls that test the provider before real money is spent (a few cents)."""
    from .budget import Ledger
    from .llm import make_provider
    from .llm.base import LLMRequest, ProviderError, cost_usd
    from .review import online as online_review
    from .store import Store
    from .util import now_iso
    cfg = load_config()
    store = Store(cfg)
    provider = make_provider(cfg)
    run_id = "check-" + now_iso().replace(":", "")
    ledger = Ledger(store.ledger_dir, run_id, 0.5, cfg.data["budget"]["monthly_ceiling_usd"])
    ok = True
    if cfg.data["model"]["provider"] == "openrouter":
        from .llm.openrouter_provider import key_info
        try:
            info = key_info()
            print(f"OpenRouter key: limit {info.get('limit')}, remaining {info.get('limit_remaining')}, "
                  f"used {info.get('usage')} (USD; None means no cap set on the key)")
        except Exception as e:      # informational only
            print(f"could not read key info: {e}")

    def call(label, role, user, schema, tools=None, max_tokens=600):
        settings = cfg.role_settings(role)
        req = LLMRequest(request_id=f"{run_id}-{label}", role=role, model=settings["model"], effort="low",
                         max_tokens=max_tokens, system="Answer briefly.", user=user, schema=schema,
                         meta={}, tools=tools or [])
        ledger.reserve(req.request_id, 0.25, {"role": role, "model": settings["model"], "stage": "check"})
        try:
            resp = provider.complete(req)
        except ProviderError as e:
            ledger.fail(req.request_id, str(e))
            raise
        spent = cost_usd(resp.usage, cfg.price(settings["model"]))
        ledger.settle(req.request_id, spent, resp.usage)
        return resp, spent

    schema = {"type": "object", "properties": {"ok": {"type": "boolean"}, "n": {"type": "integer"}},
              "required": ["ok", "n"], "additionalProperties": False}
    try:
        resp, spent = call("json", "setter", "Reply with ok=true and n=7.", schema)
        data = json.loads(resp.text)
        good = data == {"ok": True, "n": 7}
        print(f"1. structured output on {cfg.role_settings('setter')['model']}: {'ok' if good else 'UNEXPECTED: ' + resp.text[:200]}"
              f" (served by {resp.model_served}; cost ${spent:.4f}"
              + ("" if resp.usage.get("cost_usd_micros") is not None else ", estimated: provider reported no cost") + ")")
        ok &= good
    except Exception as e:
        print(f"1. structured output FAILED: {e}")
        return 1
    try:
        tools = online_review.tools({"max_searches": 2, "max_fetches": 0, "tool_version": "20250305"})
        resp, spent = call("web", "prober", "Use web search: which OEIS sequence is 1, 2, 5, 14, 42, 132, 429? "
                           "Give its A-number and a URL.", None, tools=tools, max_tokens=1200)
        ev = resp.evidence
        searches = online_review.searches_executed(ev)
        print(f"2. web search on {cfg.role_settings('prober')['model']}: {searches} search(es) reported, "
              f"{len(ev.get('results', []))} result URL(s), {len(ev.get('fetched', []))} with page text; cost ${spent:.4f}")
        if not ev.get("results"):
            ok = False
            print("   no result URLs came back: the prior-art checks would find nothing; check [openrouter] web_engine")
        if searches == 0:
            ok = False
            print("   the provider reported no searches: every online check would be judged incomplete "
                  "(lower [review.online] min_searches only if you accept that)")
        print("   answer: " + " ".join(resp.text.split())[:200])
    except Exception as e:
        print(f"2. web search FAILED: {e}")
        ok = False
    print("all checks passed" if ok else "some checks failed: fix these before a real run")
    return 0 if ok else 1


def cmd_shelve(a) -> int:
    """Set a pending candidate aside (quarantined) so runs stop spending on it; `forge reopen` brings it back."""
    from .store import Store
    from .util import now_iso
    cfg = load_config()
    store = Store(cfg)
    store.acquire_lock("shelve")
    try:
        for cid in a.ids:
            cand = store.load_candidate(cid)
            if cand is None or cand["status"] != "pending":
                print(f"{cid}: not a pending candidate", file=sys.stderr)
                return 1
            cand["shelved_stage"] = cand["stage"]
            cand.update({"status": "quarantined", "stage": "done", "closed": now_iso(),
                         "decision": {"outcome": "quarantined", "gates": {}, "reasons": [f"shelved by the owner: {a.reason}"]}})
            cand["history"].append({"stage": "shelve", "at": now_iso(), "requests": [], "outcome": a.reason})
            store.save_candidate(cand)
            print(f"{cid}: shelved at stage {cand['shelved_stage']} (`forge reopen {cid}` resumes it there)")
        _refresh_failures(cfg, store)
    finally:
        store.release_lock()
    return 0


def cmd_oeis(a) -> int:
    """Download the OEIS files, or look up answer values: forge oeis 2,16,102,528,2470,11016"""
    from .oeis import OEIS, check
    cfg = load_config()
    o = OEIS(cfg.cache_dir)
    if a.download or not o.available():
        info = o.download(refresh=a.download)
        print("OEIS files: " + ", ".join(f"{k} {v['bytes'] // 1_000_000} MB" for k, v in info.items()))
    if a.terms:
        rec = check(o, a.terms, fetch_entries=2)
        print(rec["reason"])
        for h in rec["hits"]:
            print(f"  {h['anum']}: {h['name']}  (starts at term {h['offset'] + 1}) {h['url']}")
            for u in h.get("entry", {}).get("urls", [])[:4]:
                print(f"      {u}")
        if rec["known_enumeration"]:
            print("  -> a known count: a problem asking for it would be rejected as asked before")
    return 0


def cmd_failures(a) -> int:
    """Rebuild failed_attempts/ from state and print the breakdown by reason."""
    from .store import Store
    cfg = load_config()
    res = _refresh_failures(cfg, Store(cfg))
    print(f"{res['attempts']} failed attempt(s) written to {Path(res['path']).relative_to(cfg.root)}/")
    for cat, n in sorted(res["by_category"].items(), key=lambda kv: -kv[1]):
        print(f"  {n} x {cat}")
    return 0


def cmd_reopen(a) -> int:
    """Put quarantined candidates back in the queue; `forge resume` then continues them."""
    from .reopen import infer_stage, reopen
    from .store import Store
    cfg = load_config()
    store = Store(cfg)
    store.acquire_lock("reopen")
    try:
        if a.inadequate_search:
            targets = [c for c in store.candidates("quarantined") if infer_stage(c) == "prior_art"]
        else:
            targets = [store.load_candidate(cid) for cid in a.ids]
        if not targets or any(t is None for t in targets):
            print("no matching candidate" + ("" if a.inadequate_search else f": {a.ids}"), file=sys.stderr)
            return 1
        for cand in targets:
            try:
                stage = reopen(store, cand, a.stage or None, note=a.note)
            except ValueError as e:
                print(str(e), file=sys.stderr)
                return 1
            print(f"{cand['id']}: pending again at stage {stage}")
        _refresh_failures(cfg, store)
    finally:
        store.release_lock()
    print("run `forge resume --max-cost-usd N` to continue them")
    return 0


def cmd_redecide(a) -> int:
    """Apply the current gates to the saved reviews of quarantined candidates, at no cost.

    For use after a gate rule has changed. Nothing is re-reviewed: the run has a budget of zero,
    so it cannot make a model call. A candidate that now passes is published; one that does not
    returns to failed_attempts/ with its new reasons."""
    from .reopen import reopen
    from .runner import execute
    cfg = load_config()
    from .llm import NoCallsProvider
    run = _make_run(cfg, "redecide", 0.0, {"ids": a.ids, "note": a.note}, provider=NoCallsProvider())

    def body(r):
        for cid in a.ids:
            cand = r.store.load_candidate(cid)
            if cand is None:
                raise KeyError(f"no candidate {cid}")
            reopen(r.store, cand, "decide", note=a.note or "gates re-applied to the saved reviews")
            r.process(cand)
            where = (cand.get("published") or {}).get("path", "")
            print(f"{cid}: {cand['status']}" + (f" -> {where}" if where else ""))
            for reason in (cand.get("decision") or {}).get("reasons", [])[:4]:
                print(f"  - {reason}")
        return "completed", f"gates re-applied to {len(a.ids)} candidate(s)", None
    return _report(execute(run, body))


def cmd_schedule_sync(a) -> int:
    """Make the workflow's schedule match forge.toml: the cron line when active, no schedule when paused."""
    cfg = load_config()
    wf = cfg.root / ".github" / "workflows" / "forge.yml"
    prof = cfg.data["scheduled"]
    text = wf.read_text(encoding="utf-8")
    block = re.compile(r"  schedule:\n    - cron: (['\"]).*?\1[^\n]*\n")
    line = f"  schedule:\n    - cron: '{prof['cron']}'   # keep in step with forge.toml via `forge schedule-sync`\n"
    if prof.get("paused"):
        new = block.sub("", text)
        msg = "schedule removed from the workflow (paused in forge.toml); manual runs still work"
    elif block.search(text):
        new = block.sub(line, text)
        msg = f"workflow schedule set to '{prof['cron']}'"
    else:
        new, n = re.subn(r"^on:\n", "on:\n" + line, text, count=1, flags=re.M)
        if n != 1:
            print("could not find the `on:` block in .github/workflows/forge.yml", file=sys.stderr)
            return 1
        msg = f"workflow schedule restored: '{prof['cron']}'"
    wf.write_text(new, encoding="utf-8")
    print(msg + "; commit and push the workflow file for it to take effect")
    return 0


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="forge", description="Compose and review original olympiad problems.")
    sub = p.add_subparsers(dest="cmd", required=True)

    g = sub.add_parser("generate", help="resume pending work, then generate a batch in one difficulty band")
    g.add_argument("--difficulty", required=True)
    g.add_argument("--count", type=int, default=1)
    g.add_argument("--max-cost-usd", type=float, default=None)
    g.add_argument("--subject", choices=SUBJECTS, default=None)
    g.add_argument("--route", choices=ROUTES, default=None)
    g.set_defaults(fn=cmd_generate)

    r = sub.add_parser("resume", help="finish pending candidates and any open batch")
    r.add_argument("--max-cost-usd", type=float, default=None)
    r.set_defaults(fn=cmd_resume)

    s = sub.add_parser("status", help="collection, pending work, spend, and why recent runs ended")
    s.add_argument("--json", action="store_true")
    s.add_argument("--runs", type=int, default=8)
    s.set_defaults(fn=cmd_status)

    sc = sub.add_parser("scheduled", help="one scheduled run using the [scheduled] profile in forge.toml")
    sc.set_defaults(fn=cmd_scheduled)

    pz = sub.add_parser("paused", help="exit 0 if scheduled runs are paused")
    pz.set_defaults(fn=cmd_paused)

    m = sub.add_parser("mine", help="mine idea cards from ingested solutions")
    m.add_argument("--limit", type=int, default=5)
    m.add_argument("--max-cost-usd", type=float, default=None)
    m.set_defaults(fn=cmd_mine)

    rv = sub.add_parser("review", help="submit a ready-made problem (JSON) to the review gates")
    rv.add_argument("file")
    rv.add_argument("--difficulty", default=None)
    rv.add_argument("--max-cost-usd", type=float, default=None)
    rv.set_defaults(fn=cmd_review)

    i = sub.add_parser("ingest", help="fetch and parse a configured source (polite, cached, incremental)")
    i.add_argument("--source", required=True)
    i.add_argument("--years", default="")
    i.add_argument("--limit", type=int, default=None)
    i.add_argument("--refresh", action="store_true", help="revalidate cached pages with the server")
    i.set_defaults(fn=cmd_ingest)

    im = sub.add_parser("import", help="import a local JSON export (see forge/sources/local.py for the format)")
    im.add_argument("paths", nargs="+")
    im.add_argument("--source", default="local-import")
    im.set_defaults(fn=cmd_import)

    ia = sub.add_parser("import-aops", help="import saved AoPS threads (HTML or JSON export)")
    ia.add_argument("paths", nargs="+")
    ia.add_argument("--contest", default="")
    ia.add_argument("--year", type=int, default=None)
    ia.add_argument("--label", default="")
    ia.add_argument("--url", default="")
    ia.set_defaults(fn=cmd_import_aops)

    d = sub.add_parser("demo", help="offline fixture run into sample_output/ (replayed transcripts)")
    d.add_argument("--name", default="")
    d.add_argument("--out", default="")
    d.add_argument("--keep", action="store_true", help="keep existing output and resume it")
    d.set_defaults(fn=cmd_demo)

    c = sub.add_parser("controls", help="run the negative, recovery and positive controls")
    c.add_argument("--workdir", default="")
    c.add_argument("--json", action="store_true")
    c.set_defaults(fn=cmd_controls)

    ix = sub.add_parser("index", help="rebuild problems/INDEX.md from state")
    ix.set_defaults(fn=cmd_index)

    au = sub.add_parser("audit", help="pattern statistics, sibling clusters, random sample for human reading")
    au.add_argument("--sample", type=int, default=3)
    au.add_argument("--seed", type=int, default=None)
    au.set_defaults(fn=cmd_audit)

    rt = sub.add_parser("retire", help="withdraw an accepted problem, e.g. the weaker of two siblings")
    rt.add_argument("id")
    rt.add_argument("--reason", required=True)
    rt.set_defaults(fn=cmd_retire)

    rt2 = sub.add_parser("rate", help="your own 1-5 verdict on a problem; calibrates the triage judges")
    rt2.add_argument("id")
    rt2.add_argument("rating", type=int)
    rt2.add_argument("--note", default="", help="what you liked or disliked, in a sentence")
    rt2.set_defaults(fn=cmd_rate)

    es = sub.add_parser("estimate", help="likely cost of a session, from past live runs")
    es.add_argument("--budget", type=float, default=0.0, help="also say how many sessions this many USD buys")
    es.set_defaults(fn=cmd_estimate)

    ck = sub.add_parser("check", help="two tiny live calls (a few cents) that test the provider setup")
    ck.set_defaults(fn=cmd_check)

    sh = sub.add_parser("shelve", help="set pending candidates aside so runs stop spending on them")
    sh.add_argument("ids", nargs="+")
    sh.add_argument("--reason", default="set aside to save credits")
    sh.set_defaults(fn=cmd_shelve)

    oe = sub.add_parser("oeis", help="download the OEIS files, or look up answer values")
    oe.add_argument("terms", nargs="?", default="")
    oe.add_argument("--download", action="store_true", help="download (or refresh) the OEIS files")
    oe.set_defaults(fn=cmd_oeis)

    fl = sub.add_parser("failures", help="rebuild failed_attempts/ (why each candidate was not accepted)")
    fl.set_defaults(fn=cmd_failures)

    ro = sub.add_parser("reopen", help="send quarantined candidates back into the pipeline")
    ro.add_argument("ids", nargs="*")
    ro.add_argument("--stage", default="", help="stage to restart from (default: inferred from the quarantine reason)")
    ro.add_argument("--inadequate-search", action="store_true",
                    help="reopen every candidate quarantined only because its online search was incomplete")
    ro.add_argument("--note", default="")
    ro.set_defaults(fn=cmd_reopen)

    rd = sub.add_parser("redecide", help="re-apply the gates to saved reviews of quarantined candidates (free)")
    rd.add_argument("ids", nargs="+")
    rd.add_argument("--note", default="")
    rd.set_defaults(fn=cmd_redecide)

    ss = sub.add_parser("schedule-sync", help="copy [scheduled] cron from forge.toml into the workflow file")
    ss.set_defaults(fn=cmd_schedule_sync)
    return p


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    from .budget import BudgetExhausted
    from .llm.base import ProviderError
    from .store import LockHeld
    try:
        return args.fn(args)
    except LockHeld as e:
        print(f"another writer is active: {e}", file=sys.stderr)
        return 3
    except BudgetExhausted as e:
        print(f"cannot start: {e}", file=sys.stderr)
        return 0
    except KeyError as e:
        print(f"configuration error: {e}", file=sys.stderr)
        return 2
    except ProviderError as e:
        print(f"model provider unavailable: {e}", file=sys.stderr)
        return 4


if __name__ == "__main__":
    sys.exit(main())
