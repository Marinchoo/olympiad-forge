"""Prompts and output schemas for each model role.

Each role runs in its own context: a call receives only the system prompt of that role and the
user message built for it by the pipeline. The setter never sees anchors; the solver sees only the
statement; the verifier sees the statement and the proposed solution but no development notes.
"""
from __future__ import annotations

import re
from functools import lru_cache
from importlib import resources

from .config import SUBJECTS

ROUTE_KINDS = ["direct_computation", "standard_theorem", "brute_force_or_casework", "known_trick",
               "genuine_insight"]


@lru_cache(maxsize=None)
def prompt(name: str) -> tuple[str, str]:
    """Return (version, text) of prompts/<name>.md."""
    text = resources.files("forge.prompts").joinpath(f"{name}.md").read_text(encoding="utf-8")
    m = re.match(r"<!--\s*version:\s*(\S+)\s*-->\s*", text)
    if not m:
        raise ValueError(f"prompt {name} has no version header")
    return m.group(1), text[m.end():].strip()


def _obj(props: dict) -> dict:
    return {"type": "object", "properties": props, "required": list(props), "additionalProperties": False}


def _arr(items: dict) -> dict:
    return {"type": "array", "items": items}


S = {"type": "string"}
B = {"type": "boolean"}
N = {"type": "number"}
I = {"type": "integer"}


def _enum(values) -> dict:
    return {"type": "string", "enum": list(values)}


EXPERIMENT = _obj({"purpose": S, "code": S})

MINER = _obj({
    "usable": B,
    "skip_reason": S,
    "cards": _arr(_obj({
        "enabling_feature": S, "move": S, "obstacle": S, "failure_condition": S,
        "source_step_quote": S, "example_or_obstruction": S, "search_tags": _arr(S),
        "idea_family": S, "subject": _enum(SUBJECTS), "source_gist": S,
    })),
})

SETTER_PLAN = _obj({
    "question": S, "why_worth_answering": S, "tempting_claim": S,
    "experiments": _arr(EXPERIMENT), "notes": _arr(S),
})

FORMAL = _obj({
    "claim_type": _enum(["identity", "inequality", "none"]),
    "variables": S,
    "domain": _enum(["real", "positive", "integer", "positive_integer", "none"]),
    "lhs": S,
    "relation": _enum([">=", "<=", "==", ">", "<", "none"]),
    "rhs": S,
    "check_script": S,
})


def setter_final(bands: list[str]) -> dict:
    return _obj({
        "decision": _enum(["propose", "more_experiments", "abandon"]),
        "abandon_reason": S,
        "experiments": _arr(EXPERIMENT),
        "notes": _arr(S),
        "failed_conjectures": _arr(_obj({
            "claim": S, "refuted_by": _enum(["experiment", "reasoning"]),
            "experiment_index": I, "counterexample": S,
        })),
        "statement": S, "answer": S, "solution": S, "alternative_solution": S,
        "decisive_observation": S,
        "ingredients": _arr(_obj({"name": S, "role": S, "source_card": S, "enabling_line": S})),
        "interaction": S, "inherited": S, "changed": S,
        "idea_family": S, "proof_pattern": S, "statement_form": S, "extremal_example": S,
        "formal": FORMAL,
        "answer_terms": S, "answer_terms_meaning": S,
        "self_assessed_band": _enum(bands),
    })


VERIFIER = _obj({
    "verdict": _enum(["verified", "gap", "false"]),
    "line_checks": _arr(_obj({"step": S, "status": _enum(["ok", "gap", "error"]), "comment": S})),
    "issues": _arr(_obj({"severity": _enum(["fatal", "major", "minor"]), "description": S})),
    "adversarial": _obj({
        "counterexample_search": S, "equality_cases": S, "boundary_and_degenerate": S,
        "extrema_attained": S, "converse_or_completeness": S,
    }),
    "check_script": S,
    "formalization_faithful": _enum(["yes", "no", "not_applicable"]),
    "summary": S,
    "confidence": N,
})


def solver(bands: list[str]) -> dict:
    return _obj({
        "solved": B, "answer": S, "solution": S,
        "route": _enum(ROUTE_KINDS + ["unsolved"]),
        "route_description": S, "key_step": S, "effort_note": S,
        "suspected_error_in_statement": S, "recognized_source": S,
        "band_estimate": _enum(bands), "confidence": N,
    })


ORIGINALITY = _obj({
    "comparisons": _arr(_obj({
        "neighbor_id": S,
        "relation": _enum(["unrelated", "shares_technique", "close_variant", "disguised_copy"]),
        "translatable": B, "what_differs": S, "independent_step": S,
    })),
    "recalled_relatives": _arr(_obj({"name": S, "relation": S, "translatable": B, "confidence": N})),
    "sibling_of_output": S,
    "same_discovery": B,
    "verdict": _enum(["no_close_match", "close_match", "disguised_copy"]),
    "summary": S,
    "confidence": N,
})

ABLATION = _obj({
    "ingredient_tests": _arr(_obj({"ingredient": S, "proof_survives_without_it": B, "explanation": S})),
    "independent_exercises_joined": B,
    "interaction_line": S,
    "hypothesis_tests": _arr(_obj({
        "item": S, "kind": _enum(["hypothesis", "constant", "definition", "story"]),
        "needed": B, "what_happens_if_removed": S,
    })),
    "decorative_elements": _arr(S),
    "natural_statement": S,
    "simplification_available": B,
    "simplified_statement": S,
    "artificial_difficulty": _arr(S),
    "verdict": _enum(["clean", "simplify", "forced_combination", "contrived"]),
    "summary": S,
})


def calibrator(bands: list[str]) -> dict:
    return _obj({
        "decisive_observation": S,
        "how_a_contestant_finds_it": S,
        "strongest_objection": S,
        "solver_solution_sound": _enum(["yes", "no", "partially", "not_provided"]),
        "answers_agree": _enum(["yes", "no", "not_applicable"]),
        "easiest_sound_route": S,
        "easiest_route_kind": _enum(ROUTE_KINDS),
        "anchor_comparisons": _arr(_obj({
            "anchor": S, "relation": _enum(["easier", "comparable", "harder"]), "reason": S,
        })),
        "assessed_band": _enum(bands),
        "confidence": N,
        "no_credit_factors": _arr(S),
        "elegance": I,
        "select_recommendation": _enum(["select", "borderline", "do_not_select"]),
        "out_of_syllabus": S,
        "after_standard_facts": S,
        "routine_after_standard_facts": B,
    })


REVISER = _obj({"statement": S, "answer": S, "solution": S, "what_changed": S, "formal": FORMAL})


ONLINE_RELATIONS = ["same_problem", "disguised_copy", "close_variant", "shares_technique", "unrelated"]

ONLINE_JUDGE = _obj({
    "matches": _arr(_obj({
        "url": S, "title": S, "quoted_statement": S, "relation": _enum(ONLINE_RELATIONS),
        "translatable": B, "what_differs": S, "confidence": N,
    })),
    "searched_adequately": B,
    "search_gaps": S,
    "verdict": _enum(["no_match_found", "related_work_only", "close_variant_exists", "already_public"]),
    "summary": S,
})


REPAIR = _obj({"cannot_repair": B, "reason": S, "solution": S, "alternative_solution": S, "what_changed": S})


SKETCH = _obj({
    "statement": S, "answer": S, "evidence": S, "evidence_experiments": _arr(I), "key_idea": S,
    "why_interesting": S, "surprise": S, "cheap_routes": S, "known_risk": S, "self_band": S,
    "idea_family": S, "statement_form": S, "answer_terms": S, "answer_terms_meaning": S,
})

IDEATE_SKETCHES = _obj({
    "more_experiments": _arr(EXPERIMENT),
    "notes": _arr(S),
    "sketches": _arr(SKETCH),
})


def triage(bands: list[str]) -> dict:
    return _obj({
        "ratings": _arr(_obj({
            "sketch_id": S, "interest": N, "band": _enum(bands), "recognized": S,
            "recognized_confidence": N, "reason": S, "objection": S,
            "out_of_syllabus": S, "after_standard_facts": S, "routine_after_standard_facts": B,
        })),
        "top_picks": _arr(S),
    })


DEDUPE = _obj({"groups": _arr(_obj({"sketch_ids": _arr(S), "why": S}))})
