"""Answer values looked up in a local copy of the OEIS (the grid problem was OEIS A032260)."""
import gzip
import json

import pytest

from forge.oeis import OEIS, check, is_informative, parse_terms


class FakeFetcher:
    def __init__(self, entries):
        self.entries, self.urls = entries, []

    def get(self, url, refresh=False, binary=False):
        self.urls.append(url)
        anum = url.rsplit("/", 1)[1].split("?")[0]
        return {"content": json.dumps(self.entries.get(anum, {})), "meta": {"retrieved": "2026-12-04"}, "from_cache": False}


@pytest.fixture
def oeis(tmp_path):
    d = tmp_path / "oeis"
    d.mkdir()
    with gzip.open(d / "stripped.gz", "wt") as fh:
        fh.write("# OEIS sample\nA000027 ,1,2,3,4,5,6,7,8,9,10,\nA000079 ,1,2,4,8,16,32,64,128,256,\n"
                 "A032260 ,2,16,102,528,2470,11016,47950,205792,\nA999999 ,7,2,16,102,528,2470,11016,1,\n")
    with gzip.open(d / "names.gz", "wt") as fh:
        fh.write("A000027 The positive integers.\nA000079 Powers of 2.\n"
                 "A032260 Number of n X n (0,1) matrices such that each row and each column is nondecreasing or nonincreasing.\n"
                 "A999999 A sequence that happens to contain the run.\n")
    entries = {"A032260": {"name": "Number of n X n (0,1) matrices ...", "formula": ["a(n) = 2*n*(binomial(2*n, n)-n)."],
                           "link": ['Don Coppersmith, <a href="https://research.ibm.com/haifa/ponderthis/challenges/March2004.html">'
                                    'Ponder This: IBM Research Monthly Puzzles, March 2004 challenge</a>']}}
    return OEIS(tmp_path, fetcher=FakeFetcher(entries))


def test_terms_parsing_and_informativeness():
    assert parse_terms("2, 16, 102 528;2470") == [2, 16, 102, 528, 2470]
    assert parse_terms("1, 2, n+1") == [] and parse_terms("") == []
    assert not is_informative([1, 3, 5, 7, 9, 11])            # arithmetic: matches thousands of sequences
    assert not is_informative([2, 16, 102])                    # too short
    assert not is_informative([1, 1, 1, 1, 2, 2])
    assert is_informative([2, 16, 102, 528, 2470])


def test_the_grid_problem_would_have_been_caught(oeis):
    rec = check(oeis, "2, 16, 102, 528, 2470, 11016", "n x n boards, n = 1..6")
    assert rec["looked_up"] and rec["known_enumeration"]
    assert [h["anum"] for h in rec["hits"]] == ["A032260", "A999999"]          # best match (starts at term 1) first
    first = rec["hits"][0]
    assert "https://research.ibm.com/haifa/ponderthis/challenges/March2004.html" in first["entry"]["urls"]
    assert first["offset"] == 0 and rec["hits"][1]["offset"] == 1
    # Only the entry pages are fetched (allowed); never /search, which robots.txt disallows.
    assert all("/search" not in u for u in oeis.fetcher.urls)


def test_short_or_unmatched_values_do_not_decide(oeis):
    assert check(oeis, "2, 16, 102", "")["looked_up"] is False
    rec = check(oeis, "3, 17, 103, 529, 2471, 11017", "")
    assert rec["looked_up"] and rec["hits"] == [] and not rec["known_enumeration"]
    weak = check(oeis, "16, 102, 528, 2470, 11016", "")        # five terms: a lead, not a verdict
    assert weak["hits"] and not weak["known_enumeration"]


def test_gate_rejects_a_known_count_and_requires_comparison_of_other_hits(root):
    from forge.config import load_config
    from forge.review import gates
    cfg = load_config(root)
    hit = {"anum": "A032260", "name": "Number of n X n (0,1) matrices ...", "url": "https://oeis.org/A032260",
           "entry": {"urls": ["https://research.ibm.com/haifa/ponderthis/challenges/March2004.html"]}}
    art = {"static": {"neighbors": [], "oeis": {"terms": [2, 16, 102, 528, 2470, 11016], "hits": [hit], "known_enumeration": True}},
           "originality": {"report": {"comparisons": [], "recalled_relatives": [], "verdict": "no_close_match", "summary": ""}},
           "prior_art": {"enabled": False}}
    g = gates.originality_gate(art, {**cfg.data["review"], "online": {"enabled": False}})
    assert g["status"] == "reject" and "OEIS A032260" in g["reasons"][0] and "ponderthis" in g["reasons"][0]
    art["static"]["oeis"]["known_enumeration"] = False
    g = gates.originality_gate(art, {**cfg.data["review"], "online": {"enabled": False}})
    assert g["status"] == "quarantine" and "was not compared explicitly" in g["reasons"][0]
    art["originality"]["report"]["comparisons"] = [{"neighbor_id": "A032260", "relation": "disguised_copy", "translatable": True,
                                                    "what_differs": "same count", "independent_step": ""}]
    assert gates.originality_gate(art, {**cfg.data["review"], "online": {"enabled": False}})["status"] == "reject"


def test_sketch_with_a_known_answer_sequence_is_dropped_for_free(workdir, oeis):
    import sys
    sys.path.insert(0, str(workdir.parent))
    from test_ideation import SKETCHES, scripted, session_run
    from forge.ideation import SessionStore
    SKETCHES[6]["answer_terms"] = "2, 16, 102, 528, 2470, 11016"          # the tromino sketch, given the grid answer
    SKETCHES[6]["answer_terms_meaning"] = "n = 1..6"
    import forge.runner as runner_mod
    orig_init = runner_mod.Run.__init__

    def init(self, *a, **kw):
        orig_init(self, *a, **kw)
        self.ctx.oeis = oeis
    runner_mod.Run.__init__ = init
    try:
        calls = []
        session_run(workdir, calls)
    finally:
        runner_mod.Run.__init__ = orig_init
        SKETCHES[6]["answer_terms"] = SKETCHES[6]["answer_terms_meaning"] = ""
    [session] = SessionStore(workdir / "live" / "state").all()
    why = {d["sketch_id"]: (d["step"], d["reason"]) for d in session["dropped"]}
    assert why["K07"][0] == "filter" and "OEIS A032260" in why["K07"][1]
    assert not any("tromino" in u for r, s, u in calls if r == "triage")       # never paid for
