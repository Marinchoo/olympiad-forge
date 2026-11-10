# BUILD_STATUS

Read this first in every session, then run `git status`, `git log --oneline -15`, and
`.venv/bin/python -m pytest` and reconcile anything half-done with the tests.
Requirements live in `PROJECT_BRIEF.md` (verbatim owner prompt). Usage is in `README.md`.

## Environment facts

- Local checkout: `~/olympiad-forge`, Python 3.12 venv in `.venv` (`pip install -e ".[dev]"`).
- GitHub identity: SSH authenticates as `Marinchoo` (`ssh -T git@github.com`).
- Remote `origin` = `git@github.com:Marinchoo/olympiad-forge.git`. **The repo does not exist yet**:
  the build machine has no `gh` CLI or API token and the browser session was not signed in, so it
  could not be created automatically. All work is committed locally on `main`.
- No `ANTHROPIC_API_KEY` on the build machine: no live model call has ever succeeded.

## Outstanding setup (owner)

1. Create the private repo and push (never a public fallback):
   `gh repo create Marinchoo/olympiad-forge --private --source . --remote origin --push`
   or create an empty **private** repo named `olympiad-forge` at https://github.com/new and run
   `git push -u origin main`.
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
| 6 | Continuous operation | `pytest tests/test_workflow.py tests/test_scheduled.py`; `forge controls` | workflow written and statically checked; **never run on GitHub; live pilot not run** |

Last full run on the build machine: `pytest` 93 passed; `forge controls` 5/5.

## Controls (`forge controls`)

| Control | Result | What decided it |
|---|---|---|
| Disguised known problem is rejected | pass | deterministic: normalised statement similarity 1.0 with the fixture source problem |
| False conjecture cannot reach the collection | pass | deterministic: exact counterexample found by the system's own search |
| Routine shortcut defeats an inflated label | pass | deterministic: the identity expands to 0 = 0, so it cannot fill a national-hard slot |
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
- **Model judgment quality** (proof verification, originality comparison, ablation, calibration)
  has not been measured. The prompts are first drafts.
- **GitHub Actions.** `forge.yml` has not run. Checkpoint commits, the fresh-clone resume and a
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
Expect roughly ten model calls per candidate that reaches the last stage.

## Next action

Owner: steps 1 and 2 of "Outstanding setup". Then a coding agent runs the live pilot above, fixes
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
