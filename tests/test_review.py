"""Milestone 4a: deterministic review code (normaliser, similarity, checks, sandbox)."""
from forge.review import compute
from forge.review.normalize import fingerprint, similarity
from forge.sandbox import run_script, static_check

KNOWN = r"Let $M$ be a positive integer and let $a<b$ be positive integers with $a\le M$. Prove that $\frac{a}{a+b}\le\frac{M}{2M+1}$, and determine when equality holds."


def sim(a, b):
    return similarity(fingerprint(a), fingerprint(b))


def test_disguises_are_normalised_away():
    disguises = {
        "renamed letters": r"Let $T$ be a positive integer and let $u<v$ be positive integers with $u\le T$. Prove that $\frac{u}{u+v}\le\frac{T}{2T+1}$, and find the equality case.",
        "story and names": r"Xenia has $x$ stamps and Yuri has $y$ stamps, $x<y$, and Xenia has at most $K$, so $x \leq K$. Show that her share satisfies $x/(x+y) \leq K/(2K+1)$.",
        "notation": r"Given a natural number $M$ and naturals $a<b$ such that $a\leq M$, show $\dfrac{a}{a+b}\leq\dfrac{M}{2M+1}$.",
        "reordered hypotheses": r"Positive integers satisfy $a\le M$ and $a<b$. Prove $\frac{a}{a+b}\le\frac{M}{2M+1}$.",
    }
    for name, text in disguises.items():
        assert sim(KNOWN, text)["score"] >= 0.80, name


def test_large_constants_are_normalised_but_structure_is_not():
    a = r"Find all positive integers $n$ such that $n^2+2024n+17$ is a perfect square and $n<10^{2024}$."
    b = r"Find all positive integers $m$ such that $m^2+1999m+31$ is a perfect square and $m<10^{1999}$."
    assert sim(a, b)["score"] >= 0.80                       # special constants changed: same problem
    p2 = r"Find all positive integers $x,y,z$ with $x^2+y^2=z^2$ and $x+y+z=1000$, where $x<y<z$."
    p3 = r"Find all positive integers $x,y,z$ with $x^3+y^3=z^3$ and $x+y+z=1000$, where $x<y<z$."
    s = sim(p2, p3)
    assert s["math_loose"] > s["math_strict"]               # exponents are structure, not decoration


def test_unrelated_problems_stay_below_the_review_threshold():
    others = [
        r"Let $k\ge 2$ be an integer, and let $a<b$ be positive integers such that $a^{k-1}b$ is a perfect $k$-th power. Prove that $\sqrt[k]{b}-\sqrt[k]{a}\ge 1$.",
        r"Prove that among any five integers one can choose three whose sum is divisible by $3$.",
        r"In triangle $ABC$ with incentre $I$, the line $AI$ meets the circumcircle again at $D$. Prove that $DB=DC=DI$.",
    ]
    for text in others:
        assert sim(KNOWN, text)["score"] < 0.50
    short = sim(r"Prove that $a+b=c$.", r"Show that $x+y=z$.")
    assert short["score"] < 0.80 and not short["enough_math"]     # tiny formulas cannot trigger a rejection


def test_symbolic_search_finds_counterexamples_and_cheap_routes():
    def f(**kw):
        return {"claim_type": "inequality", "variables": "x y", "domain": "real", "relation": ">=", **kw}

    false = compute.run_symbolic(f(lhs="x^4 + y^4 + 1", rhs="4*x*y"))
    assert false["ran"] and false["counterexample"]["exact"] and false["counterexample"]["lhs"] == "3"
    true = compute.run_symbolic(f(lhs="x^4 + y^4 + 2", rhs="4*x*y"))
    assert true["ran"] and true["counterexample"] is None and not true["expands_to_zero"]
    # Equality at equal variables must not be mistaken for a violation, and a boundary failure is found.
    nesbitt = compute.run_symbolic(f(variables="a b c", domain="positive", lhs="a/(b+c)+b/(c+a)+c/(a+b)", rhs="Rational(3,2)"))
    assert nesbitt["counterexample"] is None
    strict = compute.run_symbolic(f(variables="a b c", domain="positive", lhs="a/(b+c)+b/(c+a)+c/(a+b)", rhs="Rational(3,2)", relation=">"))
    assert strict["counterexample"]["lhs"] == "3/2"          # the strict version fails exactly at equality
    ident = compute.run_symbolic({"claim_type": "identity", "variables": "a b c", "domain": "real", "relation": "==",
                                  "lhs": "(a+b+c)^3 - a^3 - b^3 - c^3", "rhs": "3*(a+b)*(b+c)*(c+a)"})
    assert ident["expands_to_zero"]
    square = compute.run_symbolic(f(variables="a b", domain="positive", lhs="a/b + b/a", rhs="2"))
    assert square["perfect_square"] and not square["expands_to_zero"]

    lowest = "regional"
    assert compute.assess(false, [], lowest)["counterexamples"]
    assert compute.assess(ident, [], lowest)["difficulty_caps"][0]["route"] == "direct_computation"
    assert compute.assess(square, [], lowest)["difficulty_caps"]
    clean = compute.assess(true, [], lowest)
    assert clean == {"counterexamples": [], "difficulty_caps": [], "notes": []}     # no credit for surviving a search


def test_symbolic_claims_cannot_smuggle_code():
    bad = {"claim_type": "identity", "variables": "a", "domain": "real", "relation": "==",
           "lhs": "__import__('os').system('id')", "rhs": "a"}
    assert compute.run_symbolic(bad) == {"ran": False, "skipped": "lhs is empty or contains unsupported characters"}
    unknown = {**bad, "lhs": "open(a)"}
    assert "unknown name 'open'" in compute.run_symbolic(unknown)["skipped"]
    assert compute.run_symbolic({"claim_type": "none"})["skipped"] == "no symbolic claim"


def test_check_scripts_report_counterexamples_and_exhaustive_casework():
    cex = compute.run_check_script(
        "import json\n"
        "def prime(n):\n    return n > 1 and all(n % d for d in range(2, int(n**0.5) + 1))\n"
        "bad = next((n for n in range(1, 100) if not prime(n*n + n + 41)), None)\n"
        "print(json.dumps({'counterexample': None if bad is None else 'n=%d' % bad, 'cases_checked': 99, 'exhaustive': False}))",
        "setter")
    assert cex["ran"] and cex["counterexample"] == "n=40"
    tiny = compute.run_check_script(
        "import json\nok = [(x, y) for x in range(1, 7) for y in range(1, 7) if x != y and x**y == y**x]\n"
        "print(ok)\nprint(json.dumps({'counterexample': None, 'cases_checked': 36, 'exhaustive': True}))", "setter")
    a = compute.assess({"ran": False}, [cex, tiny], "regional")
    assert a["counterexamples"][0]["origin"] == "setter check script"
    assert a["difficulty_caps"][0]["route"] == "brute_force_or_casework"
    silent = compute.run_check_script("print('all good')", "verifier")
    assert not silent["ran"] and silent["skipped"] == "no JSON report"        # an unreadable report proves nothing


def test_sandbox_refuses_dangerous_code_and_enforces_time():
    for code, why in [("import os", "import of 'os'"), ("import subprocess", "import of 'subprocess'"),
                      ("open('/etc/passwd').read()", "name 'open'"), ("().__class__.__bases__", "dunder attribute"),
                      ("eval('1+1')", "name 'eval'"), ("from pathlib import Path", "import from 'pathlib'"),
                      ("x = __builtins__", "name '__builtins__'")]:
        assert why in static_check(code), code
        res = run_script(code)
        assert not res.ok and res.rejected and res.stdout == ""
    assert static_check("import math, itertools, sympy\nfrom fractions import Fraction\nprint(math.gcd(4, 6))") == ""
    ok = run_script("from fractions import Fraction\nprint(Fraction(1, 3) + Fraction(1, 6))")
    assert ok.ok and ok.stdout.strip() == "1/2"
    slow = run_script("while True:\n    pass", timeout_s=1.5)
    assert not slow.ok and slow.timed_out



def test_geometry_names_are_not_formulas():
    """Second pilot: two different geometry problems with alike point names scored 0.89 and one was
    rejected as a repeat. Names ($A$, $ABP$, $I_P$, $I_PI_Q$) carry no mathematics."""
    a = (r"Let $A$ and $B$ be distinct points on a circle $\omega$ with centre $O$. A point $P$ moves on the arc, and "
         r"$Q$ is diametrically opposite to $P$. Let $I_P$ and $I_Q$ be the incentres of triangles $ABP$ and $ABQ$. "
         r"Prove that the line $I_PI_Q$ passes through a fixed point.")
    b = (r"Let $\omega$ be a circle, let $A\neq B$ be two points, and let $F$ be a point inside $\omega$. A line through "
         r"$F$ meets $\omega$ at $P$ and $Q$. Let $K_P$ and $K_Q$ be the symmedian points of triangles $ABP$ and $ABQ$. "
         r"Prove that the line $K_PK_Q$ passes through a fixed point $Z$.")
    s = sim(a, b)
    assert not s["enough_math"] and s["score"] < 0.5
    # A genuine relabelling of the same geometry problem is still caught, by its wording.
    c = a.replace("$A$", "$X$").replace("$B$", "$Y$").replace("ABP", "XYP").replace("ABQ", "XYQ")
    assert sim(a, c)["score"] >= 0.8
