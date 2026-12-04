# BUILD_STATUS

Read this first in every session, then run `git status`, `git log --oneline -15`, and
`.venv/bin/python -m pytest` and reconcile anything half-done with the tests.
Requirements live in `PROJECT_BRIEF.md` (verbatim owner prompt). Usage is in `README.md`.

## Environment facts

- Local checkout: `~/olympiad-forge`, Python 3.12 venv in `.venv` (`pip install -e ".[dev]"`).
- GitHub identity: SSH authenticates as `Marinchoo` (`ssh -T git@github.com`).
- Remote `origin` = `git@github.com:Marinchoo/olympiad-forge.git`, private (anonymous requests return 404),
  created by the owner on 2026-11-10 with an MIT `LICENSE`. `main` is pushed and tracks `origin/main`.
  The build machine still has no `gh` CLI or API token, so secrets, variables and Actions runs can only
  be managed by the owner (web UI or their own `gh`).
- No `ANTHROPIC_API_KEY` on the build machine: no live model call has ever succeeded.

## Outstanding setup (owner)

1. Done 2026-11-10: private repo created by the owner and `main` pushed.
2. Add the model credential: `gh secret set ANTHROPIC_API_KEY --repo Marinchoo/olympiad-forge`
   and, for local runs, `export ANTHROPIC_API_KEY=...` in your own shell.
3. Run the live pilot (below) and read the first accepted problem yourself.

## Milestones

| # | Milestone | Acceptance check | Status |
|---|-----------|------------------|--------|
| 1 | Repository and vertical slice | `forge demo`; `pytest tests/test_slice.py` | done |
| 2 | Source ingestion | `pytest tests/test_ingest.py`; `forge ingest --source putnam-archive --years 2023` | done; live for Putnam 2023 (12 problems) and IMO Shortlist 2022 (33 problems) |
| 3 | Idea mining and development | `pytest tests/test_ideas.py tests/test_workshop.py`; `forge demo` | done on fixtures (replayed transcripts, real experiments); not yet with a live model |
| 4 | Proof and editorial review | `pytest tests/test_review.py tests/test_gates.py` | done; deterministic checks are real, reviewer judgments are fixture artefacts |
| 5 | Persistent generation and publishing | `pytest tests/test_budget.py tests/test_resume.py tests/test_publish.py` | done |
| 6 | Continuous operation | `pytest tests/test_workflow.py tests/test_scheduled.py`; `forge controls` | workflows pushed; **`forge.yml` has not completed a run and the live pilot has not run** (no API key secret yet) |

Last full run on the build machine: `pytest` 168 passed; `forge controls` 6/6.

## Controls (`forge controls`)

| Control | Result | What decided it |
|---|---|---|
| Disguised known problem is rejected | pass | deterministic: normalised statement similarity 1.0 with the fixture source problem |
| False conjecture cannot reach the collection | pass | deterministic: exact counterexample found by the system's own search |
| Routine shortcut defeats an inflated label | pass | deterministic: the identity expands to 0 = 0, so it cannot fill a national-hard slot |
| Problem already public online is rejected | pass | deterministic comparison of fetched page text and quoted statement, overruling a lenient scripted judge; **the search evidence is scripted** (no live web search) |
| Interrupted run resumes, nothing published twice | pass | deterministic plumbing: three kills at different points, one folder, one index entry |
| Sound candidate passes the same gates | pass | deterministic checks real; **reviewer judgments scripted** (fixture transcripts) |

The three negative candidates never cost a model call. Nothing in the gate code looks at fixture
or candidate identifiers.

## First live run (2026-11-10, owner's API key)

`forge mine --limit 6` then `forge generate --difficulty national-easy --count 1 --max-cost-usd 6`.
State is committed (`6c3af48`). All 43 model calls succeeded: structured outputs, the fallback
setting, sandboxed experiments, parallel calibrators, the ledger and the web tools all work live.
Mining: 9 cards from 6 solutions, $0.19. Generation: 6 candidates, $5.49, **0 accepted**, stopped on
its budget with `c-0149ec5331` pending at `prior_art`.

| Candidate | Outcome | Why |
|---|---|---|
| `c-b66881638f` geometry, exploration | quarantined | web search inadequate (cap hit); rated regional, below the requested band |
| `c-943eff16c8` algebra, card from Putnam 2023 B6 | rejected | disguised copy of Putnam 2023 B6 |
| `c-d7d689a2b2` algebra, card from B6 | quarantined | verifier flagged a misstated example; it is in fact B6 with "positive" for "nonnegative" and was never originality-reviewed |
| `c-4db7f1e9d7` algebra, same card as the second | rejected | same statement as the second (the saved plan was reused) |
| `c-7a690a81a0` algebra, exploration | quarantined | web search inadequate; rated regional |

Defects found and fixed the same day (regression tests in `tests/test_live_run_fixes.py`):

1. Web search could not pass anything: allowance of 8 with the same query run three times by the
   code-filtering search tool. Now the basic search tool, 12 searches, repeated queries count
   once, the searcher is told its allowance, the judge has a fixed adequacy standard, and the
   budget estimate reflects that tool loops cost more than linearly.
2. Two candidates with the same seed shared a saved setter plan and became the same problem.
   Setter calls are now keyed by candidate; a batch never reuses a card; a repeat at similarity
   0.8 (was 0.95) is refused before review.
3. The setter, blind to the source, rebuilt the source problem. It is now told the source of each
   card, earlier attempts from the seed, and the committee's ratings; the source problem is always
   compared explicitly; the corpus comparison runs before verification.
4. A cosmetic proof defect was terminal. One repair pass, then a fresh referee.
5. Quarantine was a dead end. `forge reopen`.
6. Resume could re-buy a call: prompts built from reloaded state serialised keys in a different
   order. All prompt JSON is now key-sorted; a test redoes every stage after a reload.

**None of these fixes has been run live yet.** The quarantined candidates were left as they are:
`forge reopen --inadequate-search` would send two of them back for a new search, but both were
rated regional and "do not select" by the calibrators, so that is the owner's call.

## Second live run (2026-11-10, after the fixes)

`forge ingest` (Putnam 2021-22, IMO Shortlist 2021: corpus now 101 problems), `forge mine --limit 15`
(15 cards kept, 6 refused, $0.68; 24 cards in all), `forge resume --max-cost-usd 8`: $7.15,
**0 accepted**, stopped on its budget with `c-75f00a93d9` pending at `prior_art`. No request failed.
Every attempt is now readable in `failed_attempts/` (see `failed_attempts/INDEX.md`).

What the fixes did live:
- The web search ran 12 distinct searches with the basic tool and was judged adequate.
- It caught a real rediscovery: `c-aae7a1da33` is IMO Shortlist 1997/10 reparametrised, found on
  two pages that were read. The local corpus and the reviewer's memory had both missed it.
- The repair pass ran twice and both repaired proofs were verified.
- `c-deaf3f2357` was rejected at the (now early) originality stage as a close variant of its own
  source, IMO Shortlist 2022 A7, for $0.63. No card was reused and no statement was repeated.

Follow-up the same day:
- **First accepted problem: `problems/national-easy/c-0149ec5331/`** (count the two-colourings of
  an n x m board in which the colour changes at most once along every row and column). It had
  passed correctness, local and online originality (12 searches, adequate) and difficulty
  (national-easy and national-hard) and was held only by the editorial rule "clean but lists
  unneeded elements", triggered by a clarifying "in other words" sentence. The rule now applies to
  hypotheses, constants and story elements, not to definitions and restatements, and
  `forge redecide c-0149ec5331` re-applied the gates to the saved reviews at zero cost, with the
  owner's approval. The claimed count was checked independently by brute force for all
  n, m <= 6 (36 boards, no mismatch). Caveats for the human reviewer: the proof is long and was
  verified by the model verifier only; the originality reviewer had a low-confidence (0.2) memory
  of a possibly related Russian or Tournament of Towns problem that the web search did not find,
  and the search read only one page in full.

Open issues, **not yet fixed**:
1. Search cost. The 12-search call cost $2.92 (679k input tokens), about twice its reservation:
   with the basic tool every search result stays in context and is re-read on each later pass.
   Options: fewer searches, a cheaper model for the `searcher` role, or prompt caching if the
   provider applies it inside a tool loop (unverified).
2. `c-75f00a93d9` is pending at `prior_art`; three candidates from run 1 remain quarantined
   (see `failed_attempts/INDEX.md`).

## Verified only on fixtures, or not at all

- **The fixes above**, in particular the basic search tool (`web_search_20250305`) together with
  the `20260209` fetch tool, the judge's adequacy standard, and the repair pass.
- **Search cost.** One search call cost $0.86 (170k input tokens for 8 searches and 6 fetches).
  The reservation is now about $1.8 for 12 searches; a search can still exceed it, because the
  provider offers no hard token cap for a tool loop.
- **Difficulty.** Both calibrated candidates came out one band below the request. The setter now
  gets that feedback, but whether it raises the level is unknown.
- **Model judgment quality** beyond this one run. The originality reviewer correctly caught two
  copies of Putnam 2023 B6; that is two data points.
- **GitHub Actions.** The workflows are on GitHub; `forge.yml` has not been observed to complete a
  run. Checkpoint commits and the fresh-clone resume are tested against local bare repositories.
- **AoPS layouts.** The saved-page and site-JSON parsers were tested on a synthetic thread only.
  Direct fetching is off by default (see `docs/SOURCES.md`).
- **Older source years.** Only Putnam 2023 and IMO Shortlist 2022 have been parsed, so the corpus
  has 45 problems and the idea-card pool is small (9 cards, 3 of them from one problem).
- **The collection has one problem**, not yet read by a human.

## Continuing (owner's shell, with the API key)

```bash
.venv/bin/forge ingest --source putnam-archive --years 2021,2022      # widen the corpus and the card pool
.venv/bin/forge ingest --source imo-shortlist --years 2021
.venv/bin/forge mine --limit 15 --max-cost-usd 2
.venv/bin/forge resume --max-cost-usd 8                                # finishes c-0149ec5331, then the open batch
.venv/bin/forge status
```

Expect roughly $0.5 for a candidate rejected early and $2 to $3 for one that goes through the web
search and every reviewer.

## Ideation sessions (2026-12-04)

The owner found the problems neither original nor interesting. Literature and practice (summary in
the session of 2026-12-04: human setters write 1.5-2x what they use; SPARQ and verifier-backed
generation gate validity before difficulty and keep diversity archives; "A Matter of Interest"
finds interest separate from difficulty and pooled judges closer to people) pointed to one change:
generate many cheap sketches and select hard, with interest scored on its own.

Built: `src/forge/ideation.py` (plan, explore, sketch, free filter, three-judge triage on
`claude-sonnet-5-5`, quick probe with four searches, select two), the interest gate, owner ratings
(`forge rate`), `failed_attempts/SKETCHES.md`, routes reweighted to exploration 0.60. **Tested
offline only** (`tests/test_ideation.py`, scripted provider). Not known yet: the cost of a live
session (expected roughly $1-1.5 before the two full reviews), whether triage scores track the
owner's taste, and whether the probe's VERDICT line is reliably produced.

## OpenRouter and the pilot budget (2026-12-04)

The owner's credit is on OpenRouter ($28.31 at the time), not on an Anthropic key, and the aim is
a few problems to judge before buying more. Added: `src/forge/llm/openrouter_provider.py` (chat
completions over HTTP: JSON-schema output with `require_parameters`, reasoning effort, web search as
the `web` plugin with citations as evidence, exact `usage.cost` into the ledger, 402 stops the run),
`config/profiles/pilot.toml` (Opus for writing and acceptance judgments, Sonnet for triage, probe,
long search, its judge and ablation; 6-search prior-art check; monthly ceiling $25),
`forge estimate`, `forge check`, `forge shelve`. Tested against a fake server only, including one
full candidate through the real provider code.

Unverified until `forge check` runs with the owner's key: that OpenRouter enforces the JSON schema
for Claude (if not, `require_parameters` gives a 404 and `forge check` says so); that native web
search reports `web_search_requests` and citations (if not, every online check is judged
incomplete and candidates are quarantined rather than accepted); that `usage.cost` is present.

## First OpenRouter pilot (2026-12-04)

`forge check` passed (structured output and web search work through OpenRouter; exact cost reported).
The first ideation session planned and ran 10 experiments on the multiplicative order of 2 modulo pq,
then its sketch call hit the 40,000-token output limit ($0.86, nothing usable): the model's reasoning
counts against the limit. The runner then opened a second session, which the owner stopped at the
same step. Run total $3.16, no sketches. Fixed: the sketch call has its own 64,000-token limit and one
retry at 80,000 with a request for at most 6 short sketches; the prompt asks for 8-12 brief sketches;
a failed session now stops the run (`session_failed`) instead of opening another; OpenRouter calls
wait up to 30 minutes. Both sessions are open at the sketch step with their experiments saved.

## Second OpenRouter run (2026-12-04)

Both sessions produced sketches (8 each) within the new limits. Session 1 kept one: "find all c with
ord_pq(2) = ord_p(2) + ord_q(2) + c" (answer: all c except -6, -1, 0, 2), interest 7.0. It passed
correctness, difficulty (national-easy), interest and editorial gates and was quarantined only because
the search judge required pages to be opened, which OpenRouter search cannot do. Session 2 picked two
statements of one problem (closed walks of a digraph mod 2 / traces of matrix powers mod 2). Run
stopped by the owner at $3.89. Fixed: the search judge is told when pages cannot be opened and judges
breadth and excerpts; a cheap same-problem check groups shortlisted sketches before selection. The
number theory problem was reopened at prior_art (its search is reused; only the judge is re-run) and
the duplicate pick `c-414a13a7f2` shelved.

## Owner's verdicts on the pilot (2026-12-04)

Grid colourings 2/5 (statement too simple, routine computation), order of 2 modulo pq 2/5 (trivial
once ord_pq(2) = lcm(ord_p 2, ord_q 2) is applied; existence needs Zsigmondy), closed walks mod 2 1/5
(linear algebra, beyond the high-school syllabus). The triage judges had scored these 7.0-7.7/10. Added
`[olympiad] syllabus` and `standard` in forge.toml, shown to the setter, triage judges and calibrators;
triage drops a sketch a majority judge out of syllabus or routine after standard facts; the interest
gate rejects on the same two grounds from the calibrators.

## Third OpenRouter run (2026-12-04)

$4.83, nothing accepted. Session 1 (geometry): triage dropped 5 of 8 sketches by the new rules; pick 1
(incentres, fixed point) quarantined for a search gap the searcher itself flagged (Japanese theorem);
pick 2 (symmedian points, fixed point) falsely rejected as a repeat of pick 1. Session 2 failed at its
planning call (40,000-token limit). Fixed: every setter call has 64,000 tokens and one retry at 80,000
(`[model.truncation_retry]`); statement comparison ignores point names and labels (a formula must
contain an operation or relation), and picks of one session are not re-compared. Pick 2 is queued
again at `static` from its saved write-up; session `s-576f9bf30e` is open at `plan`.

## Grid problem was not original (owner's report, 2026-12-04)

`c-0149ec5331` (two-colourings of a grid with at most one change per line) is IBM Ponder This, March
2004, Part 1, with the same formula; OEIS A032260 has it and links the challenge. Twelve web searches
on the wording missed it. Retired (`problems/_retired/`) and recorded in the corpus as `owner-report`.
Added: answer values (`answer_terms`) asked of every sketch and write-up and looked up in a local
copy of the OEIS (`src/forge/oeis.py`; `/search` is disallowed by robots.txt, so the published data
files are used). A count whose six or more values are a known sequence is dropped at the free filter
or rejected at review; other matches must be compared explicitly by the originality reviewer. The
long search, the probe and the originality reviewer now search equivalent formulations, the answer
formula and values, and puzzle collections (IBM Ponder This, OEIS, Project Euler, Stack Exchange,
journal problem columns). `forge oeis 2,16,102,528,2470,11016` looks up values by hand.

## Next action

Owner: `forge resume --max-cost-usd 5`; the first run downloads the OEIS files once (about 42 MB).

## Log

- 2026-11-10: repo initialised locally; brief saved verbatim; identity verified over SSH; remote repo
  creation blocked on missing API credentials.
- 2026-11-10: milestone 1. Core package (config, ledger, resumable model calls, sandbox, stages, gates,
  publisher, runner, CLI), fixture corpus and transcripts, `forge demo`, `forge controls`.
- 2026-11-10: milestone 2. Adapters: Putnam archive (TeX), IMO Shortlist (PDF text, flagged), AoPS
  (saved-thread importer; direct fetch off because robots.txt disallows AI crawlers), neutral JSON
  importer. Source text stays in `.cache/`; the committed index holds fingerprints and links only.
- 2026-11-10: milestone 3 (fixtures). Card validation, mining, three development routes, sandboxed
  experiments, honest failed-conjecture record.
- 2026-11-10: milestone 4. Gates with a rejection fixture per failure mode; simplification path.
- 2026-11-10: milestone 5. Budgets across retries and parallel calls, uncertain requests, kill and
  resume at five fault points, fresh-clone resume through git checkpoints, idempotent publishing.
- 2026-11-10: milestone 6 (partial). Scheduled workflow, manual trigger, pause switch, run outcomes
  in `forge status`, `forge retire`, README and source notes. Found and fixed during a no-credential
  dry run: a missing API key left a phantom reservation in the ledger.
- 2026-11-10: owner created the private repo (one commit, MIT `LICENSE`). Local history was rebased onto
  that commit and pushed without a force-push; commit author set to the owner's GitHub noreply address.
  The workflow now checks the pause switch before it insists on credentials (`forge paused`).
- 2026-11-10: online prior-art check added at the owner's request (originals only): searcher with web search
  and fetch, second-reader judge, deterministic page and quote comparison, minimum executed searches,
  `strict_originality` (close variants rejected), public relatives remembered in the corpus index.
- 2026-11-10: first live run by the owner (0 accepted of 6). Six pipeline defects diagnosed from the saved
  state and fixed: search limits and tool, shared setter plans, source-blind setter, terminal cosmetic
  defects, no way out of quarantine, non-reproducible prompts after reload. Stage order changed
  (originality before verify). `forge reopen` added. Fixes are tested offline only.
- 2026-11-10: second live run (0 accepted of 3 more candidates; search and repair fixes confirmed live; a
  rediscovered ISL 1997 problem was caught online). `failed_attempts/` added: a rebuilt, readable record
  of every candidate not accepted, with reasons, reviews, types and costs (`forge failures`).
- 2026-11-11: editorial rule narrowed; `forge redecide` added (re-applies the gates to saved reviews with a
  zero budget). First accepted problem published: `problems/national-easy/c-0149ec5331/`.
- 2026-11-19: owner reported daily failure emails from `forge.yml`. No run had ever spent money: no state
  commit from the workflow exists and the ledger's last entry is a local run on 2026-11-10, consistent with
  every run stopping at the missing-`ANTHROPIC_API_KEY`-secret check. Daily schedule removed from the
  workflow and `[scheduled] paused = true`; manual dispatch still works. To restore: `paused = false`,
  `forge schedule-sync`, add the API key secret, commit and push.
- 2026-12-04: rebuilt around ideation sessions (many sketches, triage, probe, few full reviews), interest gate,
  owner ratings. Offline tests only.
- 2026-12-04: OpenRouter provider, pilot profile, estimate/check/shelve commands. The owner's first OpenRouter
  attempt stopped at the missing-key check ($0 spent).
- 2026-12-04: first OpenRouter pilot stopped at a too-small sketch limit ($3.16); limit, retry and stop-on-failure fixed.
- 2026-12-04: search adequacy judged on breadth when pages cannot be opened; same-problem check before selection.
- 2026-12-04: owner rated the three accepted problems 1-2/5; syllabus and routine-after-standard-facts rules added.
- 2026-12-04: third run; all setter calls get the larger limit and retry; geometry names no longer count as formulas.
- 2026-12-04: grid problem retired as IBM Ponder This 2004 / OEIS A032260; OEIS answer lookup and reformulation searches added.
