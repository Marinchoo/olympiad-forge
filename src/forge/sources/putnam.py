"""Putnam archive (kskedlaya.org): TeX sources for problems (YYYY.tex) and solutions (YYYYs.tex).

The archive asks that its solutions be linked rather than reproduced and not be called official,
so they are recorded with kind "compiled", their text stays in the local cache, and published
material only ever links to the archive.
"""
from __future__ import annotations

import re

from .base import RawProblem, RawSolution, detect_missing_diagram

ITEM = re.compile(r"\\item\s*\[\s*([AB][1-6])\s*\]")
SOLUTION_MARK = re.compile(
    r"(?:\\noindent\s*)?\\textbf\{\s*((?:First|Second|Third|Fourth|Fifth|Sixth|Another|Alternate|Alternative)\s+solution"
    r"|Solution\s+\d+)\s*[.:]?\s*\}\s*[.:]?(\s*\((?:by|due to|from|suggested by)\s+([^)]{2,80})\))?", re.I)
REMARK_MARK = re.compile(r"(?:\\noindent\s*)?\\textbf\{\s*Remarks?\s*[.:]?\s*\}", re.I)


def _macros(preamble: str) -> dict[str, str]:
    out = {}
    for m in re.finditer(r"\\(?:re)?newcommand\{?(\\[A-Za-z]+)\}?\{((?:[^{}]|\{[^{}]*\})*)\}", preamble):
        out[m.group(1)] = m.group(2)
    for m in re.finditer(r"\\DeclareMathOperator\*?\{(\\[A-Za-z]+)\}\{([^{}]*)\}", preamble):
        out[m.group(1)] = r"\operatorname{" + m.group(2) + "}"
    return out


def _expand(text: str, macros: dict[str, str]) -> str:
    for name, body in macros.items():
        text = re.sub(re.escape(name) + r"(?![A-Za-z])", lambda _m, b=body: b, text)
    return text


def split_items(tex: str) -> dict[str, str]:
    """Body of the main itemize, split by \\item[A1] ... \\item[B6]."""
    start = tex.find(r"\begin{document}")
    body = tex[start:] if start >= 0 else tex
    body = re.sub(r"(?<!\\)%.*", "", body)
    marks = list(ITEM.finditer(body))
    out = {}
    for i, m in enumerate(marks):
        end = marks[i + 1].start() if i + 1 < len(marks) else len(body)
        chunk = body[m.end():end]
        if i + 1 == len(marks):
            chunk = re.split(r"\\end\{itemize\}\s*\\end\{document\}", chunk)[0]
        out[m.group(1)] = chunk.strip()
    return out


def split_solutions(chunk: str) -> list[dict]:
    """Separate 'First solution', 'Second solution', ... and drop trailing remarks."""
    marks = list(SOLUTION_MARK.finditer(chunk))
    if not marks:
        text = REMARK_MARK.split(chunk)[0].strip()
        return [{"text": text, "author": ""}] if text else []
    preamble = chunk[:marks[0].start()].strip()      # usually the answer, shared by all solutions
    out = []
    for i, m in enumerate(marks):
        end = marks[i + 1].start() if i + 1 < len(marks) else len(chunk)
        text = REMARK_MARK.split(chunk[m.end():end])[0].strip()
        if text:
            out.append({"text": (preamble + "\n\n" + text).strip(), "author": (m.group(3) or "").strip()})
    return out


def parse_year(year: int, problems_tex: str, solutions_tex: str, base_url: str) -> list[RawProblem]:
    statements = split_items(problems_tex)
    macros = _macros(solutions_tex.split(r"\begin{document}")[0])
    sol_items = split_items(solutions_tex) if solutions_tex else {}
    out = []
    for label, statement in statements.items():
        sols = [RawSolution(kind="compiled", text=_expand(s["text"], macros), author=s["author"],
                            url=f"{base_url}{year}s.tex")
                for s in split_solutions(sol_items.get(label, ""))]
        out.append(RawProblem(
            source="putnam-archive", contest="Putnam", year=year, label=label, statement=statement,
            url=f"{base_url}{year}.tex", solutions=sols, notation="tex",
            diagram_missing=detect_missing_diagram(statement)))
    return out


def fetch_year(fetcher, year: int, base_url: str, refresh: bool = False) -> tuple[list[RawProblem], dict]:
    p = fetcher.get(f"{base_url}{year}.tex", refresh=refresh)
    s = fetcher.get(f"{base_url}{year}s.tex", refresh=refresh)
    problems = parse_year(year, p["content"], s["content"], base_url)
    retrieved = min(p["meta"]["retrieved"], s["meta"]["retrieved"])[:10]
    for prob in problems:
        prob.retrieved = retrieved
    return problems, {"from_cache": p["from_cache"] and s["from_cache"], "changed": p["changed"] or s["changed"]}
