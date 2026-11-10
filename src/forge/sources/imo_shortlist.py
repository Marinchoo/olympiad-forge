"""IMO Shortlist booklets from imo-official.org: PDFs with official solutions.

The booklets are typeset PDFs. Text extraction keeps the words but loses much of the notation
(subscripts, fractions, and a font encoding that maps relation symbols to accented letters). The
unambiguous symbols are mapped back; everything else is left as extracted and the record is
flagged notation = "pdf-text" so later stages know the formulas are approximate. Geometry
solutions refer to figures that text extraction cannot keep, so those are flagged as well.
"""
from __future__ import annotations

import io
import re

from .base import RawProblem, RawSolution

SUBJECT = {"A": "algebra", "C": "combinatorics", "G": "geometry", "N": "number_theory"}
# Glyphs that the booklet's math fonts consistently extract as these characters.
SYMBOLS = str.maketrans({"ě": "≥", "ď": "≤", "ă": "<", "ą": ">", "“": "=", "´": "−", "`": "+", "‰": "≠",
                         "¨": "·", "Ñ": "→", "ﬁ": "fi", "ﬂ": "fl", "ﬀ": "ff", "ﬃ": "ffi", "ﬄ": "ffl",
                         "˘": "±", "⏐": "|"})
HEADER = re.compile(r"^(Shortlisted problems( – solutions)?\s*\d+|\d+\s+[A-Z][^\n]{0,60}\d{4})\s*$", re.M)
LABEL = re.compile(r"^([ACGN])(\d{1,2})\.\s", re.M)
SOLUTION = re.compile(r"^Solution(?:\s+(\d+))?\s*(?:\([^)\n]{0,60}\))?\.\s", re.M)
COMMENT = re.compile(r"^Comment(?:\s+\d+)?\.\s", re.M)
COUNTRY = re.compile(r"^\(([A-Z][A-Za-z .,'&-]{2,40})\)\s*$", re.M)


def pdf_pages(data: bytes) -> list[str]:
    from pypdf import PdfReader

    reader = PdfReader(io.BytesIO(data))
    return [(page.extract_text() or "") for page in reader.pages]


def clean(text: str) -> str:
    return HEADER.sub("", text).translate(SYMBOLS)


def solutions_section(pages: list[str]) -> str:
    """Everything from the page headed 'Solutions' onwards."""
    for i, page in enumerate(pages):
        head = "\n".join(page.strip().splitlines()[:3])
        if re.search(r"^Solutions\s*$", head, re.M) and "solutions" in head.lower():
            return "\n".join(clean(p) for p in pages[i:])
    return ""


def parse_solutions(text: str, year: int, url: str) -> list[RawProblem]:
    marks = [m for m in LABEL.finditer(text)]
    # Keep the first occurrence of each label in order; later matches are references inside proofs.
    seen, starts = set(), []
    for m in marks:
        label = m.group(1) + m.group(2)
        if label in seen:
            continue
        expected_next = (m.group(1), int(m.group(2)))
        if starts and expected_next[0] == starts[-1][0][0] and expected_next[1] != int(starts[-1][0][1:]) + 1:
            continue
        seen.add(label)
        starts.append((label, m))
    out = []
    for i, (label, m) in enumerate(starts):
        end = starts[i + 1][1].start() if i + 1 < len(starts) else len(text)
        chunk = text[m.end():end]
        sols = list(SOLUTION.finditer(chunk))
        if not sols:
            continue
        head = chunk[:sols[0].start()]
        country = COUNTRY.search(head)
        statement = (head[:country.start()] if country else head).strip()
        answer = ""
        if country:
            tail = head[country.end():].strip()
            if tail.lower().startswith("answer"):
                answer = tail
        solutions = []
        for j, s in enumerate(sols):
            s_end = sols[j + 1].start() if j + 1 < len(sols) else len(chunk)
            body = COMMENT.split(chunk[s.end():s_end])[0].strip()
            if len(body) > 80:
                solutions.append(RawSolution(kind="official", text=((answer + "\n\n") if answer else "") + body,
                                             author="Problem Selection Committee", url=url))
        if not statement or not solutions:
            continue
        geometry = label.startswith("G")
        out.append(RawProblem(
            source="imo-shortlist", contest="IMO Shortlist", year=year, label=label, statement=statement, url=url,
            solutions=solutions, notation="pdf-text", subject_hint=SUBJECT[label[0]],
            diagram_missing=geometry or bool(re.search(r"\b(figure|diagram|picture)\b", chunk, re.I)),
            aliases=[f"ISL {year} {label}"]))
    return out


def fetch_year(fetcher, year: int, base_url: str, refresh: bool = False) -> tuple[list[RawProblem], dict]:
    url = f"{base_url}IMO{year}SL.pdf"
    r = fetcher.get(url, refresh=refresh, binary=True)
    problems = parse_solutions(solutions_section(pdf_pages(r["content"])), year, url)
    for p in problems:
        p.retrieved = r["meta"]["retrieved"][:10]
    return problems, {"from_cache": r["from_cache"], "changed": r["changed"]}
