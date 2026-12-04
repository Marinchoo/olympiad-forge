"""Ideation sessions: many sketches, free filters, pooled triage, quick probe, few sent to review."""
import json

from conftest import replay_response
from forge.config import load_config
from forge.demo import prepare
from forge.ideation import SessionStore, _parse_probe
from forge.llm.base import LLMResponse
from forge.llm.replay import ReplayProvider
from forge.ratings import add_rating, load_ratings, rating_examples
from forge.review import gates
from forge.runner import Run, execute, generate_body
from forge.util import read_jsonl

KNOWN = (r"Let $M$ be a positive integer and let $a<b$ be positive integers with $a\le M$. Prove that "
         r"$\frac{a}{a+b}\le\frac{M}{2M+1}$, and determine when equality holds.")
GOOD = (r"Let $k\ge 2$ be an integer, and let $a<b$ be positive integers such that $a^{k-1}b$ is a perfect $k$-th "
        r"power. Prove that $$\sqrt[k]{b}-\sqrt[k]{a}\ \ge\ 1,$$ and determine all pairs $(a,b)$ for which equality holds.")
SECOND = r"For which $n$ can the cells of an $n\times n$ board be tiled by L-trominoes so that no two share a full side with the same orientation?"
DULL = r"Find all real $x$ with $x^2-5x+6=0$."
RECOG = r"Prove that among any $2n-1$ integers one can choose $n$ whose sum is divisible by $n$."
PUBLIC = r"Determine the number of ordered pairs $(x,y)$ of positive integers with $\frac1x+\frac1y=\frac1{2026}$."
NEAR_TWIN = (r"Let $k\geq 2$ be an integer and let $a<b$ be positive integers for which $a^{k-1}b$ is a perfect $k$-th power. "
             r"Show that $\sqrt[k]{b}-\sqrt[k]{a}\geq 1$, and find all $(a,b)$ with equality.")
BAD_EVIDENCE = r"Show that every prime $p>3$ satisfies $24\mid p^2-1$, and find the analogous modulus for cubes."


def sketch(statement, family, *, answer="", known="none I know of", ev=(0,)):
    return {"statement": statement, "answer": answer, "evidence": "see the experiments", "evidence_experiments": list(ev),
            "key_idea": "a structural observation", "why_interesting": "short statement, surprising answer",
            "surprise": "the bound is attained only at consecutive powers", "cheap_routes": "none found",
            "known_risk": known, "self_band": "regional", "idea_family": family, "statement_form": "classification",
            "answer_terms": "", "answer_terms_meaning": ""}


SKETCHES = [
    sketch(KNOWN, "unit gap"),                               # K01 copy of the fixture corpus problem -> filter
    sketch(GOOD, "k-th power ratio"),                        # K02 the best -> selected
    sketch(NEAR_TWIN, "k-th power ratio again"),             # K03 same question as K02 -> filter
    sketch(DULL, "quadratic"),                               # K04 low interest -> triage
    sketch(RECOG, "zero-sum"),                               # K05 a judge recognises it (EGZ) -> triage
    sketch(PUBLIC, "egyptian fractions"),                    # K06 high interest but public -> probe
    sketch(SECOND, "tromino tilings"),                       # K07 second pick -> selected
    sketch(BAD_EVIDENCE, "primes mod 24", ev=(7,)),          # K08 cites an experiment that never ran -> filter
]
INTEREST = {"K02": 8.5, "K04": 2.0, "K05": 7.5, "K06": 8.0, "K07": 7.0}


dedupe_groups: dict = {}


def scripted(workdir, calls):
    tdir = workdir / "fixtures" / "transcripts" / "dev-combo"
    plan = json.loads((tdir / "setter-plan.json").read_text())["output"]

    def reply(obj, evidence=None):
        text = obj if isinstance(obj, str) else json.dumps(obj)
        return LLMResponse(text=text, usage={"input_tokens": 400, "output_tokens": 400}, evidence=evidence or {})

    def script(req, n):
        step = req.meta.get("step", "")
        calls.append((req.role, step, req.user))
        if req.role == "miner":
            return None
        if step == "ideate-plan":
            return reply(plan)
        if step.startswith("ideate-sketches"):
            return reply({"more_experiments": [], "notes": ["Proposed eight sketches."], "sketches": SKETCHES})
        if step.startswith("triage-"):
            aliases = {}
            for block in req.user.split("Sketch S")[1:]:
                alias, rest = "S" + block[:2], block[3:].strip()
                aliases[alias] = next(i for i, sk in enumerate(SKETCHES) if rest.startswith(sk["statement"][:40]))
            ratings = []
            for alias, idx in aliases.items():
                sid = f"K{idx + 1:02d}"
                ratings.append({"sketch_id": alias, "interest": INTEREST.get(sid, 6.5), "band": "regional",
                                "recognized": "Erdos-Ginzburg-Ziv theorem" if sid == "K05" else "",
                                "recognized_confidence": 0.9 if sid == "K05" else 0.0,
                                "reason": f"reason for {sid}", "objection": f"objection to {sid}",
                                "out_of_syllabus": "", "after_standard_facts": "an idea remains",
                                "routine_after_standard_facts": False})
            best = sorted(aliases, key=lambda a: -INTEREST.get(f"K{aliases[a] + 1:02d}", 6.5))[:2]
            return reply({"ratings": ratings, "top_picks": best})
        if step == "dedupe":
            return reply(dedupe_groups.get("groups", {"groups": []}))
        if step.startswith("probe-"):
            if "2026" in req.user:
                return reply("Searched three angles.\nVERDICT: known | https://example.org/divisor-pairs",
                             evidence={"queries": ["1/x+1/y=1/n count", "divisor pairs", "egyptian fraction pairs"],
                                       "results": [{"url": "https://example.org/divisor-pairs", "title": "Divisor pairs"}],
                                       "fetched": [], "cited": [], "errors": [], "searches_billed": 3})
            return reply("Searched three angles; nothing close.\nVERDICT: none",
                         evidence={"queries": ["a", "b", "c"], "results": [], "fetched": [], "cited": [], "errors": [],
                                   "searches_billed": 3})
        if step.startswith("setter-final"):
            return replay_response(tdir, req, override=json.loads((tdir / "setter-final-2.json").read_text())["output"])
        return replay_response(tdir, req)
    return script


def session_run(workdir, calls, limit=25.0, count=1):
    cfg = load_config(workdir, overrides={
        "paths": {"state": "live/state", "collection": "live/problems", "cache": "live/.cache", "failed": "live/failed_attempts"},
        "model": {"provider": "replay"},
        "subjects": {"algebra": 0, "combinatorics": 0, "geometry": 0, "number_theory": 1.0},
        "routes": {"single_idea": 0, "combination": 0, "exploration": 1.0},
        "ideation": {"select": 2, "max_sessions_per_slot": 1},
    })
    assert cfg.data["workshop"]["mode"] == "sessions"
    provider = ReplayProvider(workdir, script=scripted(workdir, calls))
    run = Run(cfg, kind="generate", max_cost_usd=limit, provider=provider, log=lambda s: None)

    def body(r):
        prepare(r)
        return generate_body("regional", count)(r)

    return run, execute(run, body)


def test_session_keeps_few_and_records_why_the_rest_went(workdir):
    calls = []
    run, rec = session_run(workdir, calls)
    [session] = SessionStore(workdir / "live" / "state").all()
    assert session["status"] == "done" and len(session["sketches"]) == 8
    why = {d["sketch_id"]: (d["step"], d["reason"]) for d in session["dropped"]}
    assert why["K01"][0] == "filter" and "matches a known problem after normalisation" in why["K01"][1]
    assert why["K03"] == ("filter", "same question as K02 in this session")
    assert why["K08"] == ("filter", "cites experiments that did not run")
    assert why["K04"][0] == "triage" and "pooled interest 2.0" in why["K04"][1]
    assert why["K05"][0] == "triage" and "Erdos-Ginzburg-Ziv" in why["K05"][1]
    assert why["K06"] == ("probe", "already public: https://example.org/divisor-pairs")
    assert session["selected"] == ["K02", "K07"] and len(session["candidates"]) == 2

    # Judges are cheap-model calls that never see the setter's sketch ids, in a different order each.
    triage = [c for c in calls if c[0] == "triage" and c[1].startswith("triage-")]
    assert len(triage) == 3 and all("K0" not in u for _, _, u in triage)
    orders = {tuple(line for line in u.split("Sketches:")[1].splitlines() if line.startswith("Sketch S") or line[:4] in ("Let ", "Find", "Dete", "For ", "Prov"))
              for _, _, u in triage}
    assert len(orders) > 1                                   # the full order differs between judges
    assert run.cfg.role_settings("triage")["model"] == "claude-sonnet-5-5"
    # Only surviving sketches were judged, and only the best few were probed (K06 and the two kept).
    assert all(KNOWN not in u and NEAR_TWIN not in u for _, _, u in triage)
    assert sorted(s.split("-")[1] for _, s, _ in calls if s.startswith("probe-")) == ["K02", "K06", "K07"]

    # The selected sketch reached the write-up, with the committee's reasons and objections.
    writeups = [u for r, s, u in calls if r == "setter" and s.startswith("setter-final")]
    assert any("Selected sketch:" in u and GOOD in u and "objection to K02" in u for u in writeups)
    first = run.store.load_candidate(session["candidates"][0])
    assert first["artifacts"]["triage"]["interest"] == 8.5 and first["artifacts"]["triage"]["judges"] == 3
    assert first["status"] == "accepted"
    assert rec["outcome"] == "completed" and rec["accepted"] == [first["id"]]
    assert rec["pending_left"] == [session["candidates"][1]]       # the second pick waits for the next run
    assert rec["sessions"][0]["sketches"] == 8 and rec["sketches_dropped_by"] == {"filter": 3, "triage": 2, "probe": 1}

    meta = json.loads((workdir / "live" / "problems" / "regional" / first["id"] / "metadata.json").read_text())
    assert meta["interest"]["interest"] == 8.5 and any("pooled interest 8.5" in n for n in meta["interest_gate_notes"])
    motivation = (workdir / "live" / "problems" / "regional" / first["id"] / "motivation.md").read_text()
    assert f"Chosen from ideation session {session['id']} as sketch K02" in motivation
    sketches_md = (workdir / "live" / "failed_attempts" / "SKETCHES.md").read_text()
    assert "already public: https://example.org/divisor-pairs" in sketches_md and "sent to full review" in sketches_md


def test_session_resumes_without_paying_twice(workdir):
    calls = []
    cfg_calls = []

    class Stop(BaseException):
        pass

    def killer(req, n):
        if req.meta.get("step") == "triage-2" and not cfg_calls:
            cfg_calls.append(1)
            from forge.runner import Interrupted
            raise Interrupted("killed during triage")
        return None

    cfg = load_config(workdir, overrides={
        "paths": {"state": "live/state", "collection": "live/problems", "cache": "live/.cache", "failed": "live/failed_attempts"},
        "model": {"provider": "replay"},
        "subjects": {"algebra": 0, "combinatorics": 0, "geometry": 0, "number_theory": 1.0},
        "routes": {"single_idea": 0, "combination": 0, "exploration": 1.0},
        "ideation": {"max_sessions_per_slot": 1}})
    inner = scripted(workdir, calls)

    def script(req, n):
        return killer(req, n) or inner(req, n)

    run = Run(cfg, kind="generate", max_cost_usd=25.0, provider=ReplayProvider(workdir, script=script), log=lambda s: None)

    def body(r):
        prepare(r)
        return generate_body("regional", 1)(r)

    rec = execute(run, body)
    assert rec["outcome"] == "interrupted"
    [session] = SessionStore(workdir / "live" / "state").all()
    assert session["status"] == "triage" and list(session["triage"]) == ["1"]
    before = len(calls)
    run2 = Run(cfg, kind="resume", max_cost_usd=25.0, provider=ReplayProvider(workdir, script=script), log=lambda s: None)
    from forge.runner import resume_body
    rec2 = execute(run2, resume_body())
    steps = [s for _, s, _ in calls[before:]]
    assert "ideate-plan" not in steps and not any(s.startswith("ideate-sketches") for s in steps)
    assert [s for s in steps if s.startswith("triage")] == ["triage-2", "triage-3"]
    assert rec2["outcome"] == "completed"
    ledger = [e for f in sorted((workdir / "live" / "state" / "ledger").glob("*.jsonl")) for e in read_jsonl(f)]
    done = [e["request_id"] for e in ledger if e["event"] == "completed"]
    assert len(done) == len(set(done))


def test_interest_gate():
    import copy
    cfg = load_config(__import__("pathlib").Path(__file__).resolve().parents[1])
    base = {"triage": {"interest": 7.5, "judges": 3, "interest_spread": 1, "picks": 2},
            "difficulty": {"reports": [{"elegance": 4, "select_recommendation": "select"},
                                       {"elegance": 3, "select_recommendation": "borderline"}]}}
    assert gates.interest_gate(base, cfg.data["ideation"])["status"] == "pass"
    low = copy.deepcopy(base)
    low["triage"]["interest"] = 5.0
    assert "pooled interest 5.0 below 6.0" in gates.interest_gate(low, cfg.data["ideation"])["reasons"][0]
    dull = copy.deepcopy(base)
    for r in dull["difficulty"]["reports"]:
        r["elegance"] = 2
    assert "unremarkable" in gates.interest_gate(dull, cfg.data["ideation"])["reasons"][0]
    nobody = copy.deepcopy(base)
    for r in nobody["difficulty"]["reports"]:
        r.update({"select_recommendation": "do_not_select", "strongest_objection": "routine"})
    assert gates.interest_gate(nobody, cfg.data["ideation"])["status"] == "reject"
    # Problems submitted directly were never triaged: the gate only takes notes.
    direct = {"difficulty": {"reports": [{"elegance": 2, "select_recommendation": "do_not_select"}]}}
    g = gates.interest_gate(direct, cfg.data["ideation"])
    assert g["status"] == "pass" and "not triaged" in g["notes"][0]


def test_owner_ratings_reach_the_judges(workdir, capsys):
    calls = []
    add_rating(workdir / "live" / "state", "c-old", 5, "loved the surprise at consecutive powers", "A problem about roots.")
    add_rating(workdir / "live" / "state", "c-old2", 1, "a routine computation", "A dull identity.")
    add_rating(workdir / "live" / "state", "c-old2", 2, "routine but clean", "A dull identity.")      # latest wins
    rows = load_ratings(workdir / "live" / "state")
    assert rows["c-old2"]["rating"] == 2
    assert [e["rating"] for e in rating_examples(rows)] == [5, 2]
    session_run(workdir, calls)
    for role, step, user in calls:
        if (role == "triage" and step != "dedupe") or step == "ideate-plan":
            assert "[5/5] A problem about roots. Owner's note: loved the surprise" in user
            assert "[2/5] A dull identity. Owner's note: routine but clean" in user


def test_rate_command(workdir, capsys):
    from forge import cli
    calls = []
    run, rec = session_run(workdir, calls)
    toml = (workdir / "forge.toml").read_text().replace('state = "state"', 'state = "live/state"') \
        .replace('collection = "problems"', 'collection = "live/problems"')
    (workdir / "forge.toml").write_text(toml)
    cid = rec["accepted"][0]
    assert cli.main(["rate", cid, "4", "--note", "nice equality case"]) == 0
    assert f"rated {cid}: 4/5 (nice equality case)" in capsys.readouterr().out
    assert load_ratings(workdir / "live" / "state")[cid]["statement"].startswith("Let $k\\ge 2$")
    assert cli.main(["rate", cid, "9"]) == 2


def test_probe_verdict_parsing():
    assert _parse_probe("notes\nVERDICT: known | https://a.org/x\n") == ("known", "https://a.org/x")
    assert _parse_probe("VERDICT: none") == ("none", "")
    assert _parse_probe("VERDICT: close|https://b.org") == ("close", "https://b.org")
    assert _parse_probe("no verdict line at all") == ("unclear", "")


def test_cut_off_sketch_call_is_retried_once_with_more_room(workdir):
    calls = []
    inner = scripted(workdir, calls)
    first = {"done": False}

    def script(req, n):
        if req.meta.get("step", "").startswith("ideate-sketches") and not first["done"]:
            first["done"] = True
            calls.append((req.role, req.meta["step"], req.user, req.max_tokens))
            return LLMResponse(text='{"more_experiments": [], "notes": [], "sket', stop_reason="max_tokens",
                               usage={"input_tokens": 9000, "output_tokens": req.max_tokens})
        if req.meta.get("step", "").startswith("ideate-sketches"):
            calls.append((req.role, req.meta["step"], req.user, req.max_tokens))
        return inner(req, n)

    cfg = load_config(workdir, overrides={
        "paths": {"state": "live/state", "collection": "live/problems", "cache": "live/.cache", "failed": "live/failed_attempts"},
        "model": {"provider": "replay"}, "subjects": {"algebra": 0, "combinatorics": 0, "geometry": 0, "number_theory": 1.0},
        "routes": {"single_idea": 0, "combination": 0, "exploration": 1.0}, "ideation": {"max_sessions_per_slot": 1}})
    run = Run(cfg, kind="generate", max_cost_usd=25.0, provider=ReplayProvider(workdir, script=script), log=lambda s: None)

    def body(r):
        prepare(r)
        return generate_body("regional", 1)(r)

    rec = execute(run, body)
    sketch_calls = [c for c in calls if len(c) == 4]
    assert [(s, m) for _, s, _, m in sketch_calls] == [("ideate-sketches-1", 64000), ("ideate-sketches-1-retry", 80000)]
    assert "ran out of room" in sketch_calls[1][2] and "at most 6 sketches" in sketch_calls[1][2]
    [session] = SessionStore(workdir / "live" / "state").all()
    assert session["status"] == "done"
    assert rec["outcome"] == "completed"
    ledger = [e for f in sorted((workdir / "live" / "state" / "ledger").glob("*.jsonl")) for e in read_jsonl(f)]
    assert any(e["event"] == "failed" and "truncated" in e.get("reason", "") for e in ledger)


def test_a_failed_session_stops_the_run_instead_of_opening_another(workdir):
    calls = []
    inner = scripted(workdir, calls)

    def script(req, n):
        if req.meta.get("step", "").startswith("ideate-sketches"):
            return LLMResponse(text='{"cut', stop_reason="max_tokens", usage={"input_tokens": 9000, "output_tokens": 10})
        return inner(req, n)

    cfg = load_config(workdir, overrides={
        "paths": {"state": "live/state", "collection": "live/problems", "cache": "live/.cache", "failed": "live/failed_attempts"},
        "model": {"provider": "replay"}, "subjects": {"algebra": 0, "combinatorics": 0, "geometry": 0, "number_theory": 1.0},
        "routes": {"single_idea": 0, "combination": 0, "exploration": 1.0}, "ideation": {"max_sessions_per_slot": 3}})
    run = Run(cfg, kind="generate", max_cost_usd=25.0, provider=ReplayProvider(workdir, script=script), log=lambda s: None)

    def body(r):
        prepare(r)
        return generate_body("regional", 1)(r)

    rec = execute(run, body)
    assert rec["outcome"] == "session_failed" and "failed at sketch" in rec["detail"]
    sessions = SessionStore(workdir / "live" / "state").all()
    assert len(sessions) == 1 and sessions[0]["status"] == "sketch"           # open, resumable, no second session
    assert len([c for c in calls if c[1] == "ideate-plan"]) == 1



def test_same_problem_in_disguise_is_not_selected_twice(workdir):
    """First OpenRouter pilot: 'closed walks of a digraph mod 2' and 'traces of matrix powers mod 2'
    were both selected. A cheap check now groups shortlisted sketches that are the same problem."""
    calls = []
    dedupe_groups["groups"] = {"groups": [{"sketch_ids": ["K02", "K07"], "why": "the same statement in disguise"}]}
    try:
        run, rec = session_run(workdir, calls)
    finally:
        dedupe_groups.clear()
    [session] = SessionStore(workdir / "live" / "state").all()
    assert session["dupe_groups"] == [["K02", "K07"]]
    why = {d["sketch_id"]: d["reason"] for d in session["dropped"]}
    assert why["K07"].startswith("same problem as") and session["selected"] == ["K02"]
    assert "probe-K07" not in [s for _, s, _ in calls]                        # not probed: no money spent on it
    dedupe = [u for r, s, u in calls if s == "dedupe"]
    assert len(dedupe) == 1 and "Sketch K02" in dedupe[0] and "Sketch K07" in dedupe[0]


def test_syllabus_and_routine_rules(workdir):
    """Owner's verdicts after the first pilot: a problem that needs Cayley-Hamilton or Zsigmondy, or
    that is routine once a standard fact is applied, is not acceptable however surprising its answer."""
    calls = []
    inner = scripted(workdir, calls)

    def script(req, n):
        out = inner(req, n)
        if req.meta.get("step", "").startswith("triage-") and out is not None:
            data = json.loads(out.text)
            for r in data["ratings"]:
                idx = data["ratings"].index(r)
            for r in data["ratings"]:
                if "tromino" in req.user.split("Sketch " + r["sketch_id"])[1][:400]:
                    r["routine_after_standard_facts"] = True
                    r["after_standard_facts"] = "a colouring argument finishes it at once"
            return LLMResponse(text=json.dumps(data), usage=out.usage)
        return out

    cfg = load_config(workdir, overrides={
        "paths": {"state": "live/state", "collection": "live/problems", "cache": "live/.cache", "failed": "live/failed_attempts"},
        "model": {"provider": "replay"}, "subjects": {"algebra": 0, "combinatorics": 0, "geometry": 0, "number_theory": 1.0},
        "routes": {"single_idea": 0, "combination": 0, "exploration": 1.0}, "ideation": {"max_sessions_per_slot": 1}})
    run = Run(cfg, kind="generate", max_cost_usd=25.0, provider=ReplayProvider(workdir, script=script), log=lambda s: None)

    def body(r):
        prepare(r)
        return generate_body("regional", 1)(r)

    execute(run, body)
    [session] = SessionStore(workdir / "live" / "state").all()
    why = {d["sketch_id"]: d["reason"] for d in session["dropped"]}
    assert why["K07"].startswith("routine once standard facts are applied: a colouring argument")
    # The syllabus and standard reach the setter, the triage judges and the calibrators.
    for role, step, user in calls:
        if step in ("ideate-plan", "triage-1") or step.startswith("ideate-sketches") or step.startswith("calibrator"):
            assert "Out of scope: linear algebra" in user and "non-obvious step after every standard fact" in user, step

    base = {"difficulty": {"reports": [
        {"elegance": 4, "select_recommendation": "select", "out_of_syllabus": "Cayley-Hamilton", "routine_after_standard_facts": False},
        {"elegance": 4, "select_recommendation": "select", "out_of_syllabus": "", "routine_after_standard_facts": False}]}}
    g = gates.interest_gate(base, cfg.data["ideation"])
    assert g["status"] == "reject" and "outside the olympiad syllabus: Cayley-Hamilton" in g["reasons"][0]
    base["difficulty"]["reports"][0]["out_of_syllabus"] = ""
    for r in base["difficulty"]["reports"]:
        r.update({"routine_after_standard_facts": True, "after_standard_facts": "the lcm formula makes it casework"})
    g = gates.interest_gate(base, cfg.data["ideation"])
    assert g["status"] == "reject" and "routine once standard facts are applied" in g["reasons"][0]
    base["difficulty"]["reports"][0]["routine_after_standard_facts"] = False
    assert gates.interest_gate(base, cfg.data["ideation"])["status"] == "pass"       # one judge alone does not decide



def test_any_cut_off_setter_call_is_retried_once(workdir):
    """Second pilot: the planning call (not only the sketch call) ran out of room at 40,000 tokens.
    Every setter call now has a 64,000 limit and one retry at 80,000."""
    calls = []
    inner = scripted(workdir, calls)
    cut = {"done": False}

    def script(req, n):
        if req.meta.get("step") == "ideate-plan" and not cut["done"]:
            cut["done"] = True
            calls.append(("setter", "cut", req.max_tokens))
            return LLMResponse(text='{"question": "', stop_reason="max_tokens",
                               usage={"input_tokens": 3000, "output_tokens": req.max_tokens})
        if req.meta.get("step") == "ideate-plan-retry":
            calls.append(("setter", "retry", req.max_tokens, "ran out of room" in req.user))
            req.meta["step"] = "ideate-plan"          # answer with the ordinary plan
        return inner(req, n)

    cfg = load_config(workdir, overrides={
        "paths": {"state": "live/state", "collection": "live/problems", "cache": "live/.cache", "failed": "live/failed_attempts"},
        "model": {"provider": "replay"}, "subjects": {"algebra": 0, "combinatorics": 0, "geometry": 0, "number_theory": 1.0},
        "routes": {"single_idea": 0, "combination": 0, "exploration": 1.0}, "ideation": {"max_sessions_per_slot": 1}})
    assert cfg.role_settings("setter")["max_output_tokens"] == 64000
    run = Run(cfg, kind="generate", max_cost_usd=25.0, provider=ReplayProvider(workdir, script=script), log=lambda s: None)

    def body(r):
        prepare(r)
        return generate_body("regional", 1)(r)

    rec = execute(run, body)
    assert ("setter", "cut", 64000) in calls and ("setter", "retry", 80000, True) in calls
    assert rec["outcome"] == "completed"
