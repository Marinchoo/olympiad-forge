"""Online prior-art check: evidence handling, deterministic comparisons, the strict gate."""
import copy
import json
from types import SimpleNamespace

import pytest

from forge.config import load_config
from forge.demo import fixture_config, new_fixture_dev, new_review_only, prepare, run_demo
from forge.llm.base import LLMRequest
from forge.llm.evidence import all_urls, extract, norm_url
from forge.llm.replay import ReplayProvider
from forge.review import gates, online
from forge.review.normalize import fingerprint
from forge.runner import Run

STATEMENT = r"Let $N\ge 3$ be an integer. Over all triples of integers $1\le a<b<c\le N$ with $b^2\ne ac$, determine the minimum value of $\left|\frac{b}{a}-\frac{c}{b}\right|$ and all triples for which it is attained."
DISGUISED = r"Let $n\ge 3$ be an integer. Among all integers $1\le x<y<z\le n$ with $y^2\ne xz$, find the least possible value of $|y/x-z/y|$ and determine when it is attained."

BLOCKS = [
    {"type": "thinking", "thinking": ""},
    {"type": "server_tool_use", "id": "t1", "name": "web_search", "input": {"query": "least value |y/x - z/y| integers"}},
    {"type": "web_search_tool_result", "tool_use_id": "t1", "content": [
        {"type": "web_search_result", "url": "https://www.example.org/archive/14/", "title": "Archive 14", "encrypted_content": "..."},
        {"type": "web_search_result", "url": "https://example.net/notes#top", "title": "Notes", "encrypted_content": "..."}]},
    {"type": "server_tool_use", "id": "t2", "name": "web_fetch", "input": {"url": "https://www.example.org/archive/14/"}},
    {"type": "web_fetch_tool_result", "tool_use_id": "t2", "content": {
        "type": "web_fetch_result", "url": "https://www.example.org/archive/14/",
        "content": {"type": "document", "title": "Archive 14",
                    "source": {"type": "text", "media_type": "text/plain", "data": "Problem 2. " + DISGUISED}}}},
    {"type": "server_tool_use", "id": "t3", "name": "web_search", "input": {"query": "second angle"}},
    {"type": "web_search_tool_result", "tool_use_id": "t3",
     "content": {"type": "web_search_tool_result_error", "error_code": "max_uses_exceeded"}},
    {"type": "text", "text": "Found it.", "citations": [
        {"type": "web_search_result_location", "url": "https://example.net/notes", "title": "Notes", "cited_text": "..."}]},
]


def test_evidence_is_read_from_what_the_tools_returned():
    ev = extract(BLOCKS)
    assert ev["queries"] == ["least value |y/x - z/y| integers", "second angle"]
    assert [r["url"] for r in ev["results"]] == ["https://www.example.org/archive/14/", "https://example.net/notes#top"]
    assert ev["fetched"][0]["title"] == "Archive 14" and DISGUISED in ev["fetched"][0]["text"]
    assert ev["errors"] == ["max_uses_exceeded"] and ev["cited"][0]["url"] == "https://example.net/notes"
    assert norm_url("https://www.Example.org/archive/14/") == norm_url("http://example.org/archive/14")
    assert all_urls(ev) == {"example.org/archive/14", "example.net/notes"}


def test_tool_definitions_follow_configuration():
    cfg = {"max_searches": 5, "max_fetches": 2, "tool_version": "20260209", "blocked_domains": ["spam.example"]}
    search, fetch = online.tools(cfg)
    assert search == {"type": "web_search_20260209", "name": "web_search", "max_uses": 5, "blocked_domains": ["spam.example"]}
    assert fetch["type"] == "web_fetch_20260209" and fetch["max_uses"] == 2 and fetch["max_content_tokens"] == 5000
    basic = online.tools({"max_searches": 3, "max_fetches": 0})
    assert basic == [{"type": "web_search_20250305", "name": "web_search", "max_uses": 3}]      # the default search tool
    defaults = load_config(__import__("pathlib").Path(__file__).resolve().parents[1]).data["review"]["online"]
    assert [t["type"] for t in online.tools(defaults)] == ["web_search_20250305", "web_fetch_20260209"]
    assert defaults["max_searches"] >= 2 * defaults["min_searches"]            # room to reach the minimum comfortably


def test_search_reservation_grows_faster_than_linearly_and_can_be_pinned():
    small = online.reserve({"max_searches": 4, "max_fetches": 2, "fetch_max_tokens": 5000})
    large = online.reserve({"max_searches": 12, "max_fetches": 6, "fetch_max_tokens": 5000})
    assert large["searches"] == 12 and large["input_tokens"] > 6 * small["input_tokens"]
    # The first live search used about 170k input tokens for 8 searches and 6 fetches.
    assert online.reserve({"max_searches": 8, "max_fetches": 6, "fetch_max_tokens": 5000})["input_tokens"] >= 170_000
    assert online.reserve({"max_searches": 12, "max_fetches": 6, "reserve_input_tokens": 99})["input_tokens"] == 99


def test_repeated_queries_count_once():
    ev = {"queries": ["a+b+c=0 power sums", "a+b+c=0  power sums", "A+B+C=0 power sums", "second angle"], "searches_billed": 4}
    assert online.distinct_queries(ev) == ["a+b+c=0 power sums", "second angle"]
    assert online.searches_executed(ev) == 2                    # three of the four billed searches were one query
    assert online.searches_executed({"queries": [], "searches_billed": 7}) == 7     # queries hidden: trust the bill
    assert online.searches_executed({"queries": ["x", "y"]}) == 2


def test_page_text_is_compared_deterministically_and_never_kept():
    fp = fingerprint(STATEMENT)
    page = ("Weekly archive\n\nProblem 1. Show that the sum of two odd squares is never a perfect square.\n\n"
            "Problem 2. " + DISGUISED + "\n\nProblem 3. Find all primes $p$ such that $p^2+2$ is prime.")
    assert online.best_window_similarity(fp, page)["score"] >= 0.8
    assert online.best_window_similarity(fp, "A page about gardening.\n\nNothing mathematical is discussed here at all, only tulips.")["score"] < 0.3
    clean = online.evidence_sanitizer(fp)({"queries": ["q"], "results": [], "errors": [],
                                           "fetched": [{"url": "https://e.org/p", "title": "T", "text": page}]})
    assert "text" not in clean["fetched"][0] and clean["fetched"][0]["text_chars"] == len(page)
    assert clean["fetched"][0]["similarity"]["score"] >= 0.8
    assert online.evidence_sanitizer(fp)(clean) == clean          # idempotent: reused results keep their scores


@pytest.fixture(scope="module")
def passing(tmp_path_factory):
    import shutil
    from pathlib import Path
    root = Path(__file__).resolve().parents[1]
    work = tmp_path_factory.mktemp("online")
    shutil.copy(root / "forge.toml", work / "forge.toml")
    for name in ("config", "fixtures"):
        shutil.copytree(root / name, work / name)
    res = run_demo(work, work / "out", ["dev-combo"], log=lambda s: None)
    return {"cand": res["candidates"]["dev-combo"], "cfg": load_config(work), "work": work}


@pytest.fixture
def cand(passing):
    return copy.deepcopy(passing["cand"])


def decide(cand, cfg):
    d = gates.evaluate(cand, cfg)
    return d["outcome"], " | ".join(d["reasons"]), d["gates"]["originality"]


def test_clean_search_is_recorded_with_its_scope(cand, passing):
    out, _, gate = decide(cand, passing["cfg"])
    assert out == "accepted"
    assert any("no close match found in 6 web searches" in n and "1 pages read" in n for n in gate["notes"])
    meta = json.loads((passing["work"] / "out" / "problems" / "regional" / cand["id"] / "metadata.json").read_text())
    web = meta["originality"]["online_search"]
    assert web["performed"] and web["searches_executed"] == 6 and len(web["queries"]) == 6 and web["verdict"] == "related_work_only"
    assert web["related_public_problems"][0]["relation"] == "shares_technique"
    assert "quoted_statement" not in json.dumps(web)              # text from other sites is not published


def test_missing_or_thin_search_is_not_a_pass(cand, passing):
    cfg = passing["cfg"]
    thin = copy.deepcopy(cand)
    thin["artifacts"]["prior_art"]["assessment"]["searches_executed"] = 1
    out, why, _ = decide(thin, cfg)
    assert out == "quarantined" and "online search incomplete: 1 search(es) ran" in why
    gaps = copy.deepcopy(cand)
    gaps["artifacts"]["prior_art"]["judgment"].update({"searched_adequately": False, "search_gaps": "the answer was never searched"})
    assert decide(gaps, cfg)[0] == "quarantined"
    cand["artifacts"].pop("prior_art")
    out, why, _ = decide(cand, cfg)
    assert out == "quarantined" and "online prior-art search has not been run" in why


@pytest.mark.parametrize("relation, translatable, strict, expected", [
    ("same_problem", True, True, "rejected"),
    ("disguised_copy", False, True, "rejected"),
    ("close_variant", False, True, "rejected"),       # originals only
    ("close_variant", False, False, "accepted"),      # relaxed policy: recorded as a note
    ("shares_technique", False, True, "accepted"),
    ("shares_technique", True, True, "rejected"),     # "a proof would carry over" outweighs the label
])
def test_public_matches_decide_by_relation(cand, passing, relation, translatable, strict, expected):
    cfg = load_config(passing["cfg"].root, overrides={"review": {"strict_originality": strict}})
    m = cand["artifacts"]["prior_art"]["assessment"]["matches"][0]
    m.update({"relation": relation, "translatable": translatable})
    out, why, gate = decide(cand, cfg)
    assert out == expected
    if expected == "rejected":
        assert "already public at fixture://search/square-product-lemma" in why
    if relation == "close_variant" and not strict:
        assert any("close public variant" in n for n in gate["notes"])


def test_unconfirmed_source_is_held_for_a_human_not_trusted_either_way(cand, passing):
    m = cand["artifacts"]["prior_art"]["assessment"]["matches"][0]
    m.update({"relation": "same_problem", "url": "https://nowhere.example/invented", "url_retrieved": False})
    out, why, _ = decide(cand, passing["cfg"])
    assert out == "quarantined" and "could not be confirmed among the retrieved pages" in why
    cand["artifacts"]["prior_art"]["assessment"]["matches"] = []
    cand["artifacts"]["prior_art"]["judgment"]["verdict"] = "already_public"
    assert decide(cand, passing["cfg"])[0] == "quarantined"


def test_deterministic_similarity_overrules_the_judge(cand, passing):
    a = cand["artifacts"]["prior_art"]["assessment"]
    assert cand["artifacts"]["prior_art"]["judgment"]["verdict"] == "related_work_only"
    a["page_similarity"] = [{"url": "https://e.org/p", "title": "T", "similarity": 0.91}]
    out, why, _ = decide(cand, passing["cfg"])
    assert out == "rejected" and "a public page contains this problem after normalisation: https://e.org/p" in why
    a["page_similarity"] = []
    a["matches"][0]["quote_similarity"] = 0.88
    out, why, _ = decide(cand, passing["cfg"])
    assert out == "rejected" and "matches after normalisation" in why


def test_search_can_be_switched_off_and_the_claim_says_so(workdir):
    cfg = fixture_config(workdir, workdir / "out")
    cfg.data["review"]["online"]["enabled"] = False
    provider = ReplayProvider(workdir)
    run = Run(cfg, kind="test", max_cost_usd=25.0, provider=provider, log=lambda s: None)
    cand = run.process(new_fixture_dev(run, "dev-combo", prepare(run)))
    run.close("completed")
    assert cand["status"] == "accepted" and not any(c.role in ("searcher", "online_judge") for c in provider.calls)
    meta = json.loads((workdir / "out" / "problems" / "regional" / cand["id"] / "metadata.json").read_text())
    assert meta["originality"]["claim"] == "no close match found in the searched corpus (no online search was run)"
    assert meta["originality"]["online_search"] == {"performed": False}
    assert any("online prior-art search is disabled" in n for n in meta["originality"]["notes"])


def test_public_problem_is_rejected_remembered_and_blocks_later_repeats(workdir):
    cfg = fixture_config(workdir, workdir / "out")
    provider = ReplayProvider(workdir)
    run = Run(cfg, kind="test", max_cost_usd=25.0, provider=provider, log=lambda s: None)
    prepare(run)
    cand = run.process(new_review_only(run, workdir / "fixtures" / "candidates" / "online-known.json"))
    assert cand["status"] == "rejected"
    reasons = " | ".join(cand["decision"]["reasons"])
    assert "a public page contains this problem after normalisation: fixture://forum/weekly-archive-14" in reasons
    assert "the statement quoted from fixture://forum/weekly-archive-14" in reasons
    pa = cand["artifacts"]["prior_art"]
    assert pa["judgment"]["verdict"] == "related_work_only"        # the scripted judge was too lenient
    assert pa["assessment"]["page_similarity"][0]["similarity"] >= 0.8 and pa["assessment"]["matches"][0]["url_retrieved"]
    assert [h["stage"] for h in cand["history"]][-2:] == ["prior_art", "decide"]      # no later reviewer was paid
    assert not any(c.role in ("ablation", "calibrator") for c in provider.calls)

    # The searcher worked with tools and leads; the judge had no tools and saw the retrieved pages.
    searcher = next(c for c in provider.calls if c.role == "searcher")
    judge = next(c for c in provider.calls if c.role == "online_judge")
    assert [t["name"] for t in searcher.tools] == ["web_search", "web_fetch"] and searcher.schema is None
    assert "Leads to check" in searcher.user and "Standard fact: two distinct fractions" in searcher.user
    assert judge.tools == [] and "fixture://forum/weekly-archive-14 | Weekly problem archive, set 14" in judge.user
    assert "Distinct searches executed by the tools: 5 (minimum required: 5; allowance: 12)" in judge.user
    assert "Tool allowance: at most 12 searches and 6 page fetches" in searcher.user

    # Page text never reaches committed state; only its similarity does.
    committed = "".join(p.read_text() for p in (workdir / "out" / "state").rglob("*.json*"))
    assert "Find all primes $p$ such that $p^2+2$ is also prime" not in committed
    assert "sum of two odd squares" not in committed

    # The public relative is now part of the corpus index (fingerprint and link only) ...
    web_rows = [r for r in run.ctx.corpus.rows.values() if r["provenance"][0]["source"] == "web-search"]
    assert len(web_rows) == 1 and web_rows[0]["provenance"][0]["url"] == "fixture://forum/weekly-archive-14"
    assert pa["registered_relatives"] == [web_rows[0]["problem_id"]]
    # ... so a different costume of the same problem is refused later without any model call.
    data = json.loads((workdir / "fixtures" / "candidates" / "online-known.json").read_text())
    data["proposal"]["statement"] = (r"Let $m\ge 3$ be an integer. Over all integers $1\le p<q<r\le m$ with $q^2\ne pr$, "
                                     r"determine the smallest value of $\left|\frac{q}{p}-\frac{r}{q}\right|$.")
    data["proposal"]["solution"] = data["proposal"]["solution"].replace("$a", "$p")
    (workdir / "costume.json").write_text(json.dumps(data))
    calls_before = len(provider.calls)
    again = run.process(new_review_only(run, workdir / "costume.json"))
    run.close("completed")
    assert again["status"] == "rejected" and len(provider.calls) == calls_before
    assert "matches a source problem after normalisation" in " ".join(again["decision"]["reasons"])


def test_search_call_reserves_tool_costs_and_bills_searches(workdir):
    cfg = fixture_config(workdir, workdir / "out")
    run = Run(cfg, kind="test", max_cost_usd=25.0, provider=ReplayProvider(workdir), log=lambda s: None)
    run.process(new_fixture_dev(run, "dev-combo", prepare(run)))
    run.close("completed")
    from forge.util import read_jsonl
    ev = [e for f in sorted((workdir / "out" / "state" / "ledger").glob("*.jsonl")) for e in read_jsonl(f)]
    issued = {e["role"]: e["reserved_usd"] for e in ev if e["event"] == "issued"}
    online_cfg = cfg.data["review"]["online"]
    extra = online.reserve(online_cfg)
    floor = extra["input_tokens"] * 4.0 / 1e6 + extra["searches"] * 0.01 + 16000 * 20.0 / 1e6
    assert issued["searcher"] >= floor > issued["online_judge"]


class FakeBlock(SimpleNamespace):
    def to_dict(self):
        return dict(self.__dict__)


class FakeStream:
    def __init__(self, message):
        self.message = message

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        return False

    def get_final_message(self):
        return self.message


def test_provider_resumes_paused_turns_and_accumulates_evidence():
    """The live provider with a stand-in client: a paused server-tool turn is sent back unchanged,
    usage and searches add up, and free text is joined across citation-split blocks."""
    from forge.llm.anthropic_provider import AnthropicProvider
    usage = lambda i, o, s: SimpleNamespace(to_dict=lambda: {"input_tokens": i, "output_tokens": o,
                                                             "server_tool_use": {"web_search_requests": s}})
    first = SimpleNamespace(stop_reason="pause_turn", model="claude-opus-5-5", _request_id="req_1", usage=usage(1000, 200, 2),
                            content=[FakeBlock(**b) for b in BLOCKS[1:3]])
    second = SimpleNamespace(stop_reason="end_turn", model="claude-opus-5-5", _request_id="req_2", usage=usage(3000, 400, 1),
                             content=[FakeBlock(**b) for b in BLOCKS[3:5]]
                             + [FakeBlock(type="text", text="1. Searches: two. "), FakeBlock(type="text", text="2. Findings: one page.")])
    sent = []

    def stream(**kwargs):
        sent.append(kwargs)
        return FakeStream(first if len(sent) == 1 else second)

    provider = AnthropicProvider.__new__(AnthropicProvider)
    import anthropic
    provider._anthropic = anthropic
    provider.refusal_fallbacks = True
    provider.client = SimpleNamespace(beta=SimpleNamespace(messages=SimpleNamespace(stream=stream)))
    tools = online.tools({"max_searches": 4, "max_fetches": 2, "tool_version": "20260209"})
    resp = provider.complete(LLMRequest(request_id="rq", role="searcher", model="claude-opus-5-5", effort="high",
                                        max_tokens=16000, system="s", user="find it", schema=None, tools=tools))
    assert len(sent) == 2 and sent[0]["tools"] == tools and "format" not in sent[0]["output_config"]
    assert sent[0]["fallbacks"] == "default" and sent[0]["thinking"] == {"type": "adaptive"}
    assert [m["role"] for m in sent[1]["messages"]] == ["user", "assistant"]            # no extra "continue" message
    assert len(sent[1]["messages"][1]["content"]) == 2
    assert resp.text == "1. Searches: two. 2. Findings: one page."
    assert resp.usage == {"input_tokens": 4000, "output_tokens": 600, "web_search_requests": 3}
    assert resp.evidence["searches_billed"] == 3 and resp.evidence["queries"] == ["least value |y/x - z/y| integers"]
    assert resp.evidence["fetched"][0]["url"] == "https://www.example.org/archive/14/"
    from forge.llm.base import cost_usd
    assert cost_usd(resp.usage, {"input": 4.0, "output": 20.0, "web_search": 0.01}) == pytest.approx(0.016 + 0.012 + 0.03)

    # A structured call (no tools) still asks for the JSON schema and reads the single text block.
    sent.clear()
    second.content = [FakeBlock(type="thinking", thinking=""), FakeBlock(type="text", text='{"x": 1}')]
    resp = provider.complete(LLMRequest(request_id="rq2", role="verifier", model="claude-opus-5-5", effort="high",
                                        max_tokens=100, system="s", user="u", schema={"type": "object"}))
    assert "tools" not in sent[1] and sent[1]["output_config"]["format"]["type"] == "json_schema" and resp.text == '{"x": 1}'


def test_judge_is_told_when_pages_cannot_be_opened(workdir):
    """Through OpenRouter, search returns titles and excerpts only. The judge used to call every such
    search inadequate (nothing was 'opened'), which quarantined every candidate."""
    cfg = fixture_config(workdir, workdir / "out")
    provider = ReplayProvider(workdir)
    run = Run(cfg, kind="test", max_cost_usd=25.0, provider=provider, log=lambda s: None)
    run.process(new_fixture_dev(run, "dev-combo", prepare(run)))
    judge = next(c for c in provider.calls if c.role == "online_judge")
    assert "cannot open pages" not in judge.user                            # a provider that can open pages
    run.close("completed")

    cfg2 = fixture_config(workdir, workdir / "out2")
    provider2 = ReplayProvider(workdir)
    provider2.can_open_pages = False
    run2 = Run(cfg2, kind="test", max_cost_usd=25.0, provider=provider2, log=lambda s: None)
    run2.process(new_fixture_dev(run2, "dev-combo", prepare(run2)))
    run2.close("completed")
    judge2 = next(c for c in provider2.calls if c.role == "online_judge")
    assert "it cannot open pages. Judge adequacy on the breadth of the searches and on the excerpts" in judge2.user
    from forge.llm.openrouter_provider import OpenRouterProvider
    assert OpenRouterProvider.can_open_pages is False
