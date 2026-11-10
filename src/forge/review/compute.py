"""Deterministic checks: counterexample search and computational shortcut attacks.

Two inputs are understood:
  * a symbolic claim (variables, domain, lhs, relation, rhs in sympy syntax). The system writes its
    own search script: exact evaluation on a grid that includes equal values, boundary values and
    extreme ratios, plus seeded random rationals; and it tries the cheapest attacks (does the
    difference expand to zero, is it a perfect square).
  * a check script supplied by the setter or by the verifier, which must print a JSON object on its
    last line: {"counterexample": null | "...", "cases_checked": int, "exhaustive": bool}.

A search that finds nothing proves nothing. These checks can only reject or cap difficulty.
"""
from __future__ import annotations

import json
import re

from ..sandbox import RunResult, run_script

ALLOWED_FUNCS = {
    "sqrt", "Abs", "abs", "binomial", "factorial", "floor", "ceiling", "gcd", "lcm", "Rational", "log",
    "exp", "sin", "cos", "tan", "pi", "E", "Max", "Min", "root", "cbrt", "sign", "Mod",
}
EXPR_OK = re.compile(r"^[A-Za-z0-9_+\-*/^().,\s]*$")
RELATIONS = {">=", "<=", "==", ">", "<"}
DOMAINS = {"real", "positive", "integer", "positive_integer"}


def symbolic_spec_problem(formal: dict) -> str:
    """Return '' when the symbolic claim is usable, else why it is ignored."""
    if not formal or formal.get("claim_type") not in ("identity", "inequality"):
        return "no symbolic claim"
    names = formal.get("variables", "").replace(",", " ").split()
    if not names or len(names) > 6 or not all(re.fullmatch(r"[A-Za-z][A-Za-z0-9_]{0,7}", n) for n in names):
        return "variables must be 1-6 simple names"
    if formal.get("relation") not in RELATIONS or formal.get("domain") not in DOMAINS:
        return "unsupported relation or domain"
    for side in ("lhs", "rhs"):
        e = formal.get(side, "")
        if not e.strip() or len(e) > 2000 or not EXPR_OK.match(e) or "__" in e:
            return f"{side} is empty or contains unsupported characters"
        for word in re.findall(r"[A-Za-z_][A-Za-z0-9_]*", e):
            if word not in names and word not in ALLOWED_FUNCS:
                return f"{side} uses unknown name {word!r}"
    return ""


_SYMBOLIC_TEMPLATE = r'''
import itertools, json, random
import sympy as sp

NAMES = {names!r}
DOMAIN = {domain!r}
REL = {rel!r}
integer = DOMAIN in ("integer", "positive_integer")
positive = DOMAIN in ("positive", "positive_integer")
syms = sp.symbols(" ".join(NAMES), integer=integer or None, positive=positive or None, real=True)
if len(NAMES) == 1:
    syms = (syms,)
ns = dict(zip(NAMES, syms))
ns.update({{"sqrt": sp.sqrt, "Abs": sp.Abs, "abs": sp.Abs, "binomial": sp.binomial,
           "factorial": sp.factorial, "floor": sp.floor, "ceiling": sp.ceiling, "gcd": sp.gcd,
           "lcm": sp.lcm, "Rational": sp.Rational, "log": sp.log, "exp": sp.exp, "sin": sp.sin,
           "cos": sp.cos, "tan": sp.tan, "pi": sp.pi, "E": sp.E, "Max": sp.Max, "Min": sp.Min,
           "root": sp.root, "cbrt": sp.cbrt, "sign": sp.sign, "Mod": sp.Mod}})
lhs = sp.sympify({lhs!r}.replace("^", "**"), locals=ns)
rhs = sp.sympify({rhs!r}.replace("^", "**"), locals=ns)
diff = lhs - rhs
out = {{"evaluated": 0, "counterexample": None, "expands_to_zero": False, "perfect_square": False,
        "notes": []}}

try:
    out["expands_to_zero"] = bool(sp.simplify(sp.expand(diff)) == 0)
except Exception as e:
    out["notes"].append("expand failed: " + type(e).__name__)

if REL in (">=", "<=") and not out["expands_to_zero"]:
    try:
        d = sp.together(diff if REL == ">=" else -diff)
        num, den = sp.fraction(d)
        fac = sp.factor_list(sp.expand(num))
        coeff_ok = fac[0] > 0
        squares = all(exp % 2 == 0 for _, exp in fac[1])
        den_fac = sp.factor_list(sp.expand(den))
        den_ok = den_fac[0] > 0 and all(exp % 2 == 0 or (positive and all(c > 0 for c in sp.Poly(b, *syms).coeffs()))
                                        for b, exp in den_fac[1])
        out["perfect_square"] = bool(coeff_ok and squares and den_ok and len(fac[1]) > 0)
    except Exception as e:
        out["notes"].append("factor failed: " + type(e).__name__)

R = sp.Rational
if integer:
    base = list(range(1, 13)) if positive else list(range(-6, 7))
else:
    base = [R(1, 100), R(1, 7), R(1, 3), R(1, 2), R(2, 3), 1, R(3, 2), 2, 3, 5, 10, 100]
    if not positive:
        base = sorted(set(base + [0] + [-b for b in base]))
points = []
n = len(NAMES)
if len(base) ** n <= 3000:
    points = list(itertools.product(base, repeat=n))
else:
    rng = random.Random(0)
    points = [tuple(v for _ in range(n)) for v in base]          # all variables equal
    points += [tuple(rng.choice(base) for _ in range(n)) for _ in range(3000)]
rng = random.Random(1)
for _ in range(400):
    if integer:
        lo = 1 if positive else -40
        points.append(tuple(rng.randint(lo, 40) for _ in range(n)))
    else:
        def rnd():
            v = R(rng.randint(1, 60), rng.randint(1, 60))
            return v if positive or rng.random() < 0.5 else -v
        points.append(tuple(rnd() for _ in range(n)))

def holds(val):
    if REL == ">=": return val >= 0
    if REL == "<=": return val <= 0
    if REL == ">":  return val > 0
    if REL == "<":  return val < 0
    return val == 0

for pt in points:
    try:
        val = diff.subs(dict(zip(syms, pt)))
        if val.is_number is not True or val.has(sp.zoo, sp.nan, sp.oo, -sp.oo):
            continue                      # outside the natural domain (division by zero etc.)
        if val.is_real is False:
            continue
        exact = val.is_rational is True
        v = val if exact else sp.N(val, 30)
        out["evaluated"] += 1
        ok = holds(v)
        if not exact and abs(v) < sp.Float("1e-12"):
            ok = True if REL in (">=", "<=", "==") else ok
        if not ok:
            out["counterexample"] = {{"point": {{k: str(x) for k, x in zip(NAMES, pt)}},
                                     "lhs": str(sp.nsimplify(lhs.subs(dict(zip(syms, pt)))) if exact else sp.N(lhs.subs(dict(zip(syms, pt))), 12)),
                                     "rhs": str(sp.nsimplify(rhs.subs(dict(zip(syms, pt)))) if exact else sp.N(rhs.subs(dict(zip(syms, pt))), 12)),
                                     "exact": bool(exact)}}
            break
    except Exception:
        continue
print(json.dumps(out))
'''


def run_symbolic(formal: dict, timeout_s: float = 30.0) -> dict:
    problem = symbolic_spec_problem(formal)
    if problem:
        return {"ran": False, "skipped": problem}
    code = _SYMBOLIC_TEMPLATE.format(
        names=formal["variables"].replace(",", " ").split(), domain=formal["domain"],
        rel=formal["relation"], lhs=formal["lhs"], rhs=formal["rhs"])
    res = run_script(code, timeout_s=timeout_s, trusted=True)
    data = res.last_json()
    if not res.ok or data is None:
        return {"ran": False, "skipped": "symbolic check did not complete",
                "stderr": res.stderr[-400:], "timed_out": res.timed_out, "rejected": res.rejected}
    return {"ran": True, **data}


def run_check_script(code: str, origin: str, timeout_s: float = 30.0) -> dict:
    """Run a setter- or verifier-written check and interpret its JSON report."""
    if not (code or "").strip():
        return {"ran": False, "origin": origin, "skipped": "no script"}
    res: RunResult = run_script(code, timeout_s=timeout_s)
    data = res.last_json()
    base = {"origin": origin, "seconds": res.seconds, "stdout_tail": res.stdout[-1500:]}
    if not res.ok or data is None:
        return {"ran": False, **base, "skipped": res.rejected or ("timeout" if res.timed_out else "no JSON report"),
                "stderr": res.stderr[-400:]}
    cex = data.get("counterexample")
    return {"ran": True, **base, "counterexample": None if cex in (None, "", False) else json.dumps(cex) if not isinstance(cex, str) else cex,
            "cases_checked": int(data.get("cases_checked") or 0), "exhaustive": bool(data.get("exhaustive"))}


def assess(symbolic: dict, scripts: list[dict], lowest_band: str, short_casework_limit: int = 64) -> dict:
    """Turn raw check results into (a) counterexamples and (b) difficulty caps with reasons."""
    counterexamples, caps, notes = [], [], []
    if symbolic.get("ran"):
        if symbolic.get("counterexample"):
            counterexamples.append({"origin": "system symbolic search", "detail": symbolic["counterexample"]})
        if symbolic.get("expands_to_zero"):
            caps.append({"band": lowest_band, "route": "direct_computation",
                         "reason": "the claimed relation reduces to 0 = 0 by direct expansion"})
        elif symbolic.get("perfect_square"):
            caps.append({"band": lowest_band, "route": "direct_computation",
                         "reason": "the difference of the two sides factors as a perfect square"})
    for s in scripts:
        if not s.get("ran"):
            continue
        if s.get("counterexample"):
            counterexamples.append({"origin": f"{s['origin']} check script", "detail": s["counterexample"]})
        elif s.get("exhaustive") and 0 < s.get("cases_checked", 0) <= short_casework_limit:
            caps.append({"band": lowest_band, "route": "brute_force_or_casework",
                         "reason": f"the whole problem is a finite check of {s['cases_checked']} cases"})
        elif s.get("exhaustive"):
            notes.append(f"finite problem: {s['cases_checked']} cases settle it by machine ({s['origin']} script)")
    return {"counterexamples": counterexamples, "difficulty_caps": caps, "notes": notes}
