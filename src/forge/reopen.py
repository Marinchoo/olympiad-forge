"""Send a quarantined candidate back into the pipeline at a chosen stage.

Quarantine means "unresolved", and some causes go away: a search that was cut short, a proof
defect the repair pass can now fix, a review that could not run. Reopening clears the artifacts
from the chosen stage onward; saved model results for unchanged requests are reused, so only the
work that actually has to be redone is paid for.
"""
from __future__ import annotations

from .pipeline import STAGES
from .util import now_iso

REVIEW_STAGES = [s for s in STAGES if s not in ("develop", "decide", "publish")]


def infer_stage(cand: dict) -> str | None:
    if cand.get("shelved_stage"):
        return cand["shelved_stage"]
    reasons = " | ".join((cand.get("decision") or {}).get("reasons") or []).lower()
    if not reasons:
        return None
    parts = [r for r in reasons.split(" | ") if r]
    online = ("online search", "online judge", "online prior-art", "public source could not be confirmed")
    if all(any(k in r for k in online) for r in parts):
        return "prior_art"
    if any(k in reasons for k in ("proof step marked", "verifier found a gap", "major issue", "fatal issue")):
        # Earlier stages may never have run for this candidate; start from the first missing one.
        for stage in REVIEW_STAGES:
            if stage not in cand.get("artifacts", {}):
                return stage if REVIEW_STAGES.index(stage) < REVIEW_STAGES.index("verify") else "verify"
        return "verify"
    return None


def reopen(store, cand: dict, stage: str | None = None, note: str = "") -> str:
    """Make `cand` pending again at `stage` (inferred from its quarantine reasons if omitted)."""
    if cand["status"] != "quarantined":
        raise ValueError(f"{cand['id']} is {cand['status']}; only quarantined candidates can be reopened")
    stage = stage or infer_stage(cand)
    if stage not in REVIEW_STAGES + ["decide", "develop"]:      # "decide": keep every review, apply the gates again
        raise ValueError(f"cannot tell where to reopen {cand['id']}; pass --stage ({', '.join(REVIEW_STAGES)})")
    previous = (cand.get("decision") or {}).get("reasons") or []
    for later in STAGES[STAGES.index(stage):] + ["revise"]:
        cand["artifacts"].pop(later, None)
    cand.update({"status": "pending", "stage": stage, "decision": None})
    cand.pop("closed", None)
    cand.pop("stage_failures", None)
    cand.pop("shelved_stage", None)
    cand["history"].append({"stage": "reopen", "at": now_iso(), "requests": [],
                            "outcome": f"reopened at {stage}" + (f": {note}" if note else "")
                            + (f" (was quarantined: {previous[0][:160]})" if previous else "")})
    store.save_candidate(cand)
    return stage
