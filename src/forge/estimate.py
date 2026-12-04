"""Cost estimates before spending, from what each role actually cost in earlier runs.

The ledger records the real cost of every completed request with its role and model. The average
per role is rescaled to the model the current configuration uses for that role (by blended token
price), and the web search roles are rescaled by the configured number of searches. Roles never
seen in a live run fall back to a rough default. The result is a range: a session whose sketches
are all rejected early costs the low end; one whose two picks go through every review the high end.
"""
from __future__ import annotations

from collections import defaultdict

from .util import read_jsonl

DEFAULTS = {  # USD per call on Opus 5.5, used when the ledger has no live history for a role
    "setter": 0.20, "verifier": 0.06, "solver": 0.06, "originality": 0.08, "searcher": 0.90,
    "online_judge": 0.05, "ablation": 0.06, "calibrator": 0.055, "triage": 0.10, "prober": 0.30, "miner": 0.03,
}
SEARCH_ROLES = {"searcher": 8.0, "prober": 4.0}   # searches behind the default or history figure


def _blended(price: dict) -> float:
    # Calls here read roughly three input tokens per output token.
    return 0.75 * float(price["input"]) + 0.25 * float(price["output"])


def role_costs(cfg, ledger_dir) -> dict[str, dict]:
    issued, seen = {}, defaultdict(list)
    for f in sorted(ledger_dir.glob("*.jsonl")) if ledger_dir.exists() else []:
        for e in read_jsonl(f):
            if e.get("event") == "issued":
                issued[e["request_id"]] = e
            elif e.get("event") == "completed" and e["request_id"] in issued:
                meta = issued[e["request_id"]]
                if meta.get("role") and float(e.get("cost_usd", 0)) > 0 and "replay" not in meta.get("model", ""):
                    seen[meta["role"]].append((float(e["cost_usd"]), meta.get("model", ""), e.get("usage", {})))
    online = cfg.data["review"]["online"]
    out = {}
    for role in DEFAULTS:
        settings = cfg.role_settings(role)
        target_price = _blended(cfg.price(settings["model"]))
        if seen.get(role):
            costs = []
            for cost, model, usage in seen[role]:
                try:
                    ratio = target_price / _blended(cfg.price(model))
                except KeyError:
                    ratio = 1.0
                costs.append(cost * ratio)
            avg, source, n = sum(costs) / len(costs), "past live runs", len(costs)
            searches_then = (sum(u.get("web_search_requests", 0) for _, _, u in seen[role]) / len(seen[role])) or None
        else:
            avg = DEFAULTS[role] * target_price / _blended(cfg.price("claude-opus-5-5"))
            source, n, searches_then = "rough default", 0, SEARCH_ROLES.get(role)
        if role in SEARCH_ROLES and searches_then:
            now = online["max_searches"] if role == "searcher" else cfg.data["ideation"]["probe_searches"]
            # Search calls re-read everything found so far on every pass: cost grows faster than linearly.
            avg *= (float(now) / float(searches_then)) ** 1.5
        out[role] = {"usd": round(avg, 4), "model": settings["model"], "source": source, "calls_seen": n}
    return out


def session_estimate(cfg, ledger_dir) -> dict:
    r = role_costs(cfg, ledger_dir)
    ide = cfg.data["ideation"]
    c = lambda role: r[role]["usd"]
    ideation = c("setter") * 2.5 + int(ide["judges"]) * c("triage") + int(ide["probe_top"]) * c("prober")
    early_reject = c("setter") + c("originality")              # written up, then caught as a relative
    full_review = (c("setter") + c("originality") + c("verifier") * 1.3 + c("solver") + c("searcher")
                   + c("online_judge") + c("ablation") + int(cfg.data["review"]["calibrators"]) * c("calibrator"))
    select = int(ide["select"])
    return {"roles": r, "ideation": round(ideation, 2), "per_full_review": round(full_review, 2),
            "session_low": round(ideation + select * early_reject, 2),
            "session_high": round(ideation + select * full_review, 2)}
