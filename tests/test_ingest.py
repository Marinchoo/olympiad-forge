"""Milestone 2: parsing, dedupe/mirrors, provenance, solution kinds, incremental refresh."""
from pathlib import Path

import pytest

from forge.config import load_config
from forge.corpus import Corpus
from forge.sources import aops, putnam
from forge.sources.base import RawProblem, RawSolution, merge_into, problem_id
from forge.sources.http import Fetcher, FetchRefused
from forge.sources.local import import_file

FX = Path(__file__).resolve().parents[1] / "fixtures"


@pytest.fixture
def corpus(workdir):
    cfg = load_config(workdir)
    c = Corpus(cfg)
    import_file(c, FX / "corpus.json", source="fixture-corpus", fixture=True)
    return c


def test_multi_solution_thread_merges_into_mirrored_contest_problem(corpus):
    pid = problem_id("Fixture Olympiad", 2001, "Problem 3")
    before = corpus.rows[pid]
    assert [s["kind"] for s in before["solutions"]] == ["official"]

    counts = aops.import_saved(corpus, FX / "sources" / "aops_thread.html", fixture=True)
    assert counts == {"merged": 1}                       # same contest problem: no second record
    assert len(corpus) == 3
    row, text = corpus.rows[pid], corpus.text(pid)

    # Two provenance entries with URLs and retrieval dates.
    assert {p["source"] for p in row["provenance"]} == {"fixture-corpus", "aops"}
    assert all(p["retrieved"] and p["sha256"] for p in row["provenance"])
    assert any(p["url"] == "fixture://forum/t0001" for p in row["provenance"])

    kinds = [s["kind"] for s in row["solutions"]]
    # The repost of the official argument is folded into it as a mirror; the genuinely different
    # proof is kept; the unproved claim is kept apart; chatter is dropped.
    assert kinds == ["official", "alternative", "forum-unverified"]
    official = row["solutions"][0]
    assert official["mirrors"] and official["mirrors"][0]["author"] == "solver_a"
    alt = next(s for s in row["solutions"] if s["kind"] == "alternative")
    assert alt["author"] == "solver_b"
    alt_text = next(t["text"] for t in text["solutions"] if t["solution_id"] == alt["solution_id"])
    assert r"$\sum_{i=1}^5 x_i y_i^2 = 0$" in alt_text        # TeX restored from the image alt text
    assert "Nice problem" not in " ".join(t["text"] for t in text["solutions"])


def test_mirror_with_different_identifiers_is_matched_by_statement(corpus):
    pid = problem_id("Fixture Olympiad", 2001, "Problem 3")
    counts = aops.import_saved(corpus, FX / "sources" / "mirror_thread.json", fixture=True)
    assert counts == {"merged": 1} and len(corpus) == 3
    row = corpus.rows[pid]
    assert any("FO Day One" in a for a in row["aliases"])
    assert any(p["matched_by"].startswith("statement similarity") for p in row["provenance"])
    assert "forum-unverified" in [s["kind"] for s in row["solutions"]]


def test_reingesting_the_same_material_changes_nothing(corpus):
    assert import_file(corpus, FX / "corpus.json", source="fixture-corpus", fixture=True) == \
        {"new": 0, "merged": 0, "unchanged": 3}
    snapshot = {k: dict(v) for k, v in corpus.rows.items()}
    aops.import_saved(corpus, FX / "sources" / "aops_thread.html", fixture=True)
    once = {k: [s["solution_id"] for s in v["solutions"]] for k, v in corpus.rows.items()}
    assert aops.import_saved(corpus, FX / "sources" / "aops_thread.html", fixture=True) == {"unchanged": 1}
    assert once == {k: [s["solution_id"] for s in v["solutions"]] for k, v in corpus.rows.items()}
    assert set(snapshot) == set(corpus.rows)


def test_index_holds_no_source_text(corpus):
    raw = corpus.index_path.read_text()
    assert "pigeonhole" not in raw and "divisible" not in raw
    assert "fixture://olympiad/2001/3" in raw              # provenance links are kept


def test_putnam_tex_parser_splits_solutions_and_expands_macros():
    d = FX / "sources" / "putnam_like"
    probs = putnam.parse_year(2001, (d / "2001.tex").read_text(), (d / "2001s.tex").read_text(), "fixture://putnam/")
    assert [p.label for p in probs] == ["A1", "A2"]
    a1, a2 = probs
    assert len(a1.solutions) == 2 and all(s.kind == "compiled" for s in a1.solutions)
    assert r"\mathbb{Z}" in a1.solutions[0].text and r"\operatorname{lcm}" in a1.solutions[0].text
    assert a1.solutions[1].author == "A. Reader"
    assert "Remark" not in a1.solutions[1].text and "n^5" not in a1.solutions[1].text
    assert r"\item[(a)]" in a2.statement and len(a2.solutions) == 1     # nested items stay in the statement


def test_missing_diagram_and_pdf_notation_are_flagged(workdir):
    c = Corpus(load_config(workdir))
    raw = RawProblem(source="t", contest="T", year=2000, label="G1", notation="pdf-text",
                     statement="In the triangle shown in the figure, prove that AB = AC.",
                     solutions=[RawSolution(kind="official", text="By symmetry of the figure, AB = AC, hence done.")])
    pid, status = merge_into(c, raw)
    assert status == "new" and c.rows[pid]["diagram_missing"] and c.rows[pid]["notation"] == "pdf-text"


class FakeResponse:
    def __init__(self, status, text="", headers=None, url=""):
        self.status_code, self.text, self.headers, self.url = status, text, headers or {}, url
        self.content = text.encode()


class FakeSession:
    """Serves one document with an ETag; answers 304 to a matching conditional request."""

    def __init__(self, robots="User-agent: *\nAllow: /\n", fail_first=0):
        self.headers, self.log, self.robots, self.fail_first = {}, [], robots, fail_first
        self.body, self.etag = "version one", '"v1"'

    def get(self, url, headers=None, timeout=None):
        self.log.append((url, dict(headers or {})))
        if url.endswith("/robots.txt"):
            return FakeResponse(200, self.robots)
        if self.fail_first > 0:
            self.fail_first -= 1
            return FakeResponse(503)
        if (headers or {}).get("If-None-Match") == self.etag:
            return FakeResponse(304)
        return FakeResponse(200, self.body, {"ETag": self.etag, "Content-Type": "text/plain"}, url)


def test_fetcher_caches_revalidates_backs_off_and_respects_robots(tmp_path):
    naps = []
    session = FakeSession(fail_first=2)
    f = Fetcher(tmp_path, min_interval_s=0.0, session=session, sleep=naps.append)
    first = f.get("https://example.test/doc.tex")
    assert first["content"] == "version one" and not first["from_cache"] and first["changed"]
    assert len(naps) == 2 and naps[1] > naps[0] >= 1         # backed off twice on 503, growing delay
    n = len(session.log)
    again = f.get("https://example.test/doc.tex")               # cache hit: no network
    assert again["from_cache"] and len(session.log) == n
    same = f.get("https://example.test/doc.tex", refresh=True)  # conditional request -> 304
    assert same["from_cache"] and not same["changed"] and session.log[-1][1].get("If-None-Match") == '"v1"'
    session.body, session.etag = "version two", '"v2"'
    new = f.get("https://example.test/doc.tex", refresh=True)
    assert new["content"] == "version two" and new["changed"] and new["meta"]["retrieved"]

    blocked = Fetcher(tmp_path / "b", min_interval_s=0.0, session=FakeSession(robots="User-agent: *\nDisallow: /\n"),
                      sleep=lambda s: None)
    with pytest.raises(FetchRefused):
        blocked.get("https://example.test/private.tex")


def test_aops_direct_fetch_is_off_by_default(workdir):
    from forge.sources.registry import ingest
    cfg = load_config(workdir)
    counts = ingest(cfg, Corpus(cfg), "aops", urls=["https://artofproblemsolving.com/community/c6h1"])
    assert counts["network_requests"] == 0 and "switched off" in counts["errors"][0]
