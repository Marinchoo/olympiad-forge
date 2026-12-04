"""Normalise statements and proofs so that names, story, constants and notation stop mattering.

A fingerprint contains no source text: formula skeletons with variables renamed in order of first
appearance, and hashed word bigrams of the de-storied prose. Fingerprints are what the committed
corpus index stores, so neighbour retrieval works on a fresh machine without the source cache.
"""
from __future__ import annotations

import hashlib
import re
from difflib import SequenceMatcher

MATH_SEGMENT = re.compile(
    r"\$\$(.+?)\$\$|\\\[(.+?)\\\]|\\\((.+?)\\\)|\$(.+?)\$|\\begin\{(?:equation|align|gather)\*?\}(.+?)\\end\{(?:equation|align|gather)\*?\}",
    re.S,
)
TOKEN = re.compile(r"\\[a-zA-Z]+|\\.|[a-zA-Z]|\d+(?:\.\d+)?|\S")

DROP = {
    "\\left", "\\right", "\\,", "\\;", "\\!", "\\:", "\\ ", "\\quad", "\\qquad", "\\displaystyle",
    "\\textstyle", "\\big", "\\Big", "\\bigg", "\\Bigg", "\\bigl", "\\bigr", "\\Bigl", "\\Bigr",
    "\\limits", "\\nolimits", "{", "}", "&", "\\\\", "\\mathrm", "\\mathit", "\\mathbf", "\\operatorname",
    "\\text", "\\textrm", "\\mbox", "\\,",
}
CANON = {
    "\\leq": "\\le", "\\leqslant": "\\le", "\\geq": "\\ge", "\\geqslant": "\\ge", "\\neq": "\\ne",
    "\\cdot": "*", "\\times": "*", "\\dfrac": "\\frac", "\\tfrac": "\\frac", "\\colon": ":",
    "\\dots": "\\ldots", "\\cdots": "\\ldots", "\\lvert": "|", "\\rvert": "|", "\\mid": "|",
    "\\to": "\\rightarrow", "\\land": "\\wedge", "\\lor": "\\vee", "\\tbinom": "\\binom", "\\dbinom": "\\binom",
}
GREEK = {
    "\\alpha", "\\beta", "\\gamma", "\\delta", "\\epsilon", "\\varepsilon", "\\zeta", "\\eta", "\\theta",
    "\\lambda", "\\mu", "\\nu", "\\xi", "\\rho", "\\sigma", "\\tau", "\\phi", "\\varphi", "\\chi", "\\psi",
    "\\omega", "\\kappa",
}
STOP = set("""a an the of to and or in on for with by from at as is are be been was were that this these
those it its if then let such there exists exist all every each any some which who whose where when we
show prove determine find given suppose assume consider denote call say called so have has not no do does
can may must will shall than into over under between also only one two both either neither their his her
they them he she you your our us i""".split())


def _frac_to_infix(s: str) -> str:
    """Rewrite \\frac{A}{B} as ((A))/((B)) so both notations for a quotient look alike."""
    out, i = [], 0
    pat = re.compile(r"\\[dt]?frac\s*")
    while True:
        m = pat.search(s, i)
        if not m:
            out.append(s[i:])
            return "".join(out)
        out.append(s[i:m.start()])
        j = m.end()
        groups = []
        for _ in range(2):
            while j < len(s) and s[j].isspace():
                j += 1
            if j < len(s) and s[j] == "{":
                depth, k = 0, j
                while k < len(s):
                    if s[k] == "{":
                        depth += 1
                    elif s[k] == "}":
                        depth -= 1
                        if depth == 0:
                            break
                    k += 1
                groups.append(_frac_to_infix(s[j + 1:k]))
                j = k + 1
            elif j < len(s):
                groups.append(s[j])
                j += 1
        if len(groups) == 2:
            out.append(f"(({groups[0]}))/(({groups[1]}))")
        i = j


def _strip_single_parens(tokens: list[str]) -> list[str]:
    """Remove parentheses that wrap a single token or another parenthesised group."""
    changed = True
    while changed:
        changed = False
        out, i = [], 0
        while i < len(tokens):
            if tokens[i] == "(" and i + 2 < len(tokens) and tokens[i + 2] == ")" and tokens[i + 1] not in "()":
                out.append(tokens[i + 1])
                i += 3
                changed = True
            else:
                out.append(tokens[i])
                i += 1
        tokens = out
        # ((X)) -> (X)
        out, i = [], 0
        while i < len(tokens):
            if tokens[i] == "(" and i + 1 < len(tokens) and tokens[i + 1] == "(":
                depth, k = 0, i + 1
                while k < len(tokens):
                    if tokens[k] == "(":
                        depth += 1
                    elif tokens[k] == ")":
                        depth -= 1
                        if depth == 0:
                            break
                    k += 1
                if k + 1 < len(tokens) and tokens[k + 1] == ")":
                    out.extend(tokens[i + 1:k + 1])
                    i = k + 2
                    changed = True
                    continue
            out.append(tokens[i])
            i += 1
        tokens = out
    return tokens


def math_segments(text: str) -> list[str]:
    return [next(g for g in m.groups() if g is not None) for m in MATH_SEGMENT.finditer(text)]


def skeleton(expr: str, names: dict[str, str] | None = None, keep_small_numbers: bool = True) -> list[str]:
    """Token skeleton of one formula. `names` carries the variable renaming across formulas."""
    names = {} if names is None else names
    raw = [CANON.get(t, t) for t in TOKEN.findall(_frac_to_infix(expr))]
    out: list[str] = []
    for t in raw:
        if t in DROP:
            continue
        if re.fullmatch(r"\d+(?:\.\d+)?", t):
            out.append(t if keep_small_numbers and t.isdigit() and int(t) < 10 else "#")
        elif re.fullmatch(r"[a-zA-Z]", t) or t in GREEK:
            if t not in names:
                names[t] = f"v{len(names) + 1}"
            out.append(names[t])
        else:
            out.append(t)
    return _strip_single_parens(out)


def _stem(w: str) -> str:
    for suf in ("ings", "ing", "edly", "ed", "es", "s"):
        if w.endswith(suf) and len(w) - len(suf) >= 4:
            return w[: -len(suf)]
    return w


def prose_tokens(text: str) -> list[str]:
    """Words of the statement with formulas, names, numbers and filler removed."""
    t = MATH_SEGMENT.sub(" MATHX ", text)
    t = re.sub(r"\\[a-zA-Z]+\*?(\[[^\]]*\])?", " ", t)
    words = re.findall(r"[A-Za-z][A-Za-z'-]*|MATHX", t)
    out = []
    for i, w in enumerate(words):
        if w == "MATHX":
            out.append("<m>")
            continue
        prev = words[i - 1] if i else ""
        # A capitalised word that does not start a sentence is treated as a name and dropped.
        if w[0].isupper() and i and not text_ends_sentence(prev):
            lw = w.lower()
            if lw not in STOP and not _common_math_word(lw):
                continue
        lw = w.lower()
        if lw in STOP:
            continue
        out.append(_stem(lw))
    return out


def text_ends_sentence(prev: str) -> bool:
    return prev == "" or prev == "MATHX"


_MATH_WORDS = set("""integer integers real reals positive negative prime primes triangle circle point
points line lines polynomial function sequence set sets number numbers rational natural square cube
divisor multiple sum product angle side sides graph vertex vertices edge edges board grid""".split())


def _common_math_word(w: str) -> bool:
    return w in _MATH_WORDS


def _h(s: str) -> int:
    return int.from_bytes(hashlib.blake2b(s.encode(), digest_size=6).digest(), "big")


def fingerprint(text: str) -> dict:
    names: dict[str, str] = {}
    strict, loose = [], []
    names_loose: dict[str, str] = {}
    for seg in math_segments(text):
        s = skeleton(seg, names, keep_small_numbers=True)
        if s:
            strict.append(s)
        l = skeleton(seg, names_loose, keep_small_numbers=False)
        if l:
            loose.append(l)
    words = prose_tokens(text)
    grams = set(words) | {" ".join(words[i:i + 2]) for i in range(len(words) - 1)}
    return {
        "math": strict,
        "math_loose": loose,
        "n_math_tokens": sum(len(s) for s in strict),
        "prose": sorted(_h(g) for g in grams if g != "<m>")[:600],
        "n_words": len(words),
    }


def _flat(exprs: list[list[str]]) -> list[str]:
    out: list[str] = []
    for e in exprs:
        out.extend(e)
        out.append(";")
    return out


def _local(expr: list[str]) -> tuple[str, ...]:
    """Re-number variables inside one formula so hypothesis order does not matter."""
    m: dict[str, str] = {}
    out = []
    for t in expr:
        if re.fullmatch(r"v\d+", t):
            m.setdefault(t, f"u{len(m) + 1}")
            out.append(m[t])
        else:
            out.append(t)
    return tuple(out)


def _expr_set_sim(a: list[list[str]], b: list[list[str]]) -> float:
    """Length-weighted overlap of formulas, each compared with variables numbered locally."""
    la, lb = [_local(e) for e in a if len(e) >= 3], [_local(e) for e in b if len(e) >= 3]
    if not la or not lb:
        return 0.0
    used, score = set(), 0.0
    for ea in la:
        best, best_j = 0.0, -1
        for j, eb in enumerate(lb):
            if j in used:
                continue
            r = SequenceMatcher(None, ea, eb, autojunk=False).ratio()
            if r > best:
                best, best_j = r, j
        if best_j >= 0 and best >= 0.6:
            used.add(best_j)
            score += best * (len(ea) + len(lb[best_j]))
    total = sum(len(e) for e in la) + sum(len(e) for e in lb)
    return score / total if total else 0.0


MIN_FORMULA_TOKENS = 3


NAME_TOKENS = {"_", ",", "(", ")", "'", "\\ldots", "\\{", "\\}", "[", "]"}
OPERATOR_TOKENS = {"=", "<", ">", "+", "-", "*", "/", "^", "|", "!", "\\le", "\\ge", "\\ne", "\\equiv",
                   "\\pmod", "\\bmod", "\\mod", "\\frac", "\\sqrt", "\\sum", "\\prod", "\\binom", "\\lfloor",
                   "\\lceil", "\\in", "\\subset", "\\subseteq", "\\cup", "\\cap", "\\setminus", "\\rightarrow",
                   "\\max", "\\min", "\\gcd", "\\infty", "\\perp", "\\parallel", "\\angle", "\\cdot", "\\circ"}


def substantive(exprs: list[list[str]]) -> list[list[str]]:
    """Formulas with real structure. Names of points, triangles and labelled objects ($A$, $ABP$,
    $I_P$, $I_PI_Q$, $\\omega$) become identical after renaming, so two geometry problems that merely
    name their points alike looked 89% similar (second OpenRouter pilot). A formula counts only if it
    contains an operation or relation and is not made of names and punctuation alone."""
    out = []
    for e in exprs:
        if len(e) < MIN_FORMULA_TOKENS:
            continue
        if any(t in OPERATOR_TOKENS or t.startswith("\\operatorname") for t in e):
            out.append(e)
    return out


def math_similarity(a: list[list[str]], b: list[list[str]]) -> float:
    a, b = substantive(a), substantive(b)
    fa, fb = _flat(a), _flat(b)
    if len(fa) < 8 or len(fb) < 8:
        return 0.0
    seq = SequenceMatcher(None, fa, fb, autojunk=False).ratio()
    return max(seq, _expr_set_sim(a, b))


def prose_similarity(a: list[int], b: list[int]) -> float:
    sa, sb = set(a), set(b)
    if len(sa) < 6 or len(sb) < 6:
        return 0.0
    return len(sa & sb) / len(sa | sb)


def similarity(fa: dict, fb: dict) -> dict:
    """Compare two fingerprints. `score` is what thresholds are applied to."""
    strict = math_similarity(fa["math"], fb["math"])
    loose = math_similarity(fa["math_loose"], fb["math_loose"])
    prose = prose_similarity(fa["prose"], fb["prose"])
    # Computed from the formulas themselves (not the stored count) so that old fingerprints agree.
    enough_math = min(sum(map(len, substantive(fa["math"]))), sum(map(len, substantive(fb["math"])))) >= 12
    math_part = strict if enough_math else 0.0
    blend = 0.6 * strict + 0.4 * prose if enough_math else prose
    return {
        "score": round(max(math_part, prose, blend), 4),
        "math_strict": round(strict, 4),
        "math_loose": round(loose, 4),
        "prose": round(prose, 4),
        "enough_math": enough_math,
    }
