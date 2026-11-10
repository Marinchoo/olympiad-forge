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

Last full run on the build machine: `pytest` 110 passed; `forge controls` 6/6.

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

## Verified only on fixtures, or not at all

- **Live model calls.** The request shape was accepted by the SDK and reached the API (an
  invalid key produced a clean `provider_unavailable` outcome). No successful call has been made,
  so structured-output schemas, token limits, and the `fallbacks="default"` beta are untested. If
  the first live run ends with `error: three consecutive request failures`, read the message; if
  it names the fallback beta, set `refusal_fallbacks = false` in `forge.toml`.
- **Online prior-art search** (`src/forge/review/online.py`, stage `prior_art`). Built against the
  documented web search and fetch tools and tested with synthetic response blocks and a stand-in
  client; never run live. To check on the first live run: that `evidence` in the saved searcher
  response lists queries, result URLs and fetched pages (with the `20260209` tool versions results
  may be filtered before they reach the response; if evidence comes back empty set
  `tool_version = "20250305"`), that `searches_billed` is populated, and that the per-search price
  in `forge.toml` matches the provider's price list. A candidate whose search ran fewer than
  `min_searches` searches is quarantined, so a broken tool setup shows up as quarantines with the
  reason "online search incomplete", not as silent acceptance.
- **Model judgment quality** (proof verification, originality comparison, ablation, calibration)
  has not been measured. The prompts are first drafts.
- **GitHub Actions.** The workflows are on GitHub but their results have not been inspected from the
  build machine (no API access). Until the `ANTHROPIC_API_KEY` secret exists, each scheduled run of
  `forge.yml` (daily, 05:17 UTC) fails with a clear message unless paused. Checkpoint commits, the fresh-clone resume and a
  remote that refuses rewrites are tested against local bare repositories only.
- **AoPS layouts.** The saved-page and site-JSON parsers follow the documented structure and were
  tested on a synthetic thread only. Direct fetching is off by default (see `docs/SOURCES.md`).
- **Older source years.** Only Putnam 2023 and IMO Shortlist 2022 have been parsed.
- **The real collection is empty.** `sample_output/` holds two fixture problems for illustration.

## Live pilot (run once credentials exist)

```bash
export ANTHROPIC_API_KEY=...                      # in your own shell
.venv/bin/forge ingest --source putnam-archive --years 2022,2023
.venv/bin/forge ingest --source imo-shortlist --years 2022
.venv/bin/forge mine --limit 6 --max-cost-usd 2
.venv/bin/forge generate --difficulty national-easy --count 1 --max-cost-usd 6
.venv/bin/forge status
```

Then read the accepted problem's `statement.md`, `solution.md` and `motivation.md` critically,
record the outcome and the Actions run link here, and tune prompts where the reviews were weak.
Expect roughly twelve model calls per candidate that reaches the last stage, one of them with web searches.

## Next action

Owner: step 2 of "Outstanding setup" (the API key secret), and check that the `tests` workflow passed
on GitHub. Then a coding agent runs the live pilot above, fixes
whatever the first real calls expose (start with `src/forge/llm/anthropic_provider.py` and the
schemas in `src/forge/roles.py`), triggers the workflow once with
`gh workflow run forge.yml -f command=status`, and records the results in this file.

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
