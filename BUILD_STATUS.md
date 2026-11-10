# BUILD_STATUS

Read this first in every session, then run `git status`, `git log --oneline -15`, and
`.venv/bin/python -m pytest -q` and reconcile anything half-done with the tests.
Requirements live in `PROJECT_BRIEF.md` (verbatim owner prompt).

## Environment facts

- Local checkout: `~/olympiad-forge`, Python 3.12 venv in `.venv` (`pip install -e ".[dev]"`).
- GitHub identity: SSH authenticates as `Marinchoo` (`ssh -T git@github.com`).
- Remote `origin` = `git@github.com:Marinchoo/olympiad-forge.git`. **The repo does not exist yet**
  (no `gh` CLI or API token on the build machine, so it could not be created automatically).
- No `ANTHROPIC_API_KEY` on the build machine: live model stages are unverified until one is set.

## Outstanding setup (owner)

1. Create the private repo, then push:
   `gh repo create Marinchoo/olympiad-forge --private --source . --remote origin --push`
   (or create an empty **private** repo named `olympiad-forge` at https://github.com/new and run
   `git push -u origin main`). Never use a public fallback.
2. Add the model credential: `gh secret set ANTHROPIC_API_KEY --repo Marinchoo/olympiad-forge`
   and, for local runs, `export ANTHROPIC_API_KEY=...` in your own shell.

## Milestones

| # | Milestone | Acceptance check | Status |
|---|-----------|------------------|--------|
| 1 | Repository and vertical slice | `forge demo` sends the offline fixture through every stage into `sample_output/`; `pytest tests/test_slice.py` | **done** (2 tests pass; `forge controls` 5/5) |
| 2 | Source ingestion | `pytest tests/test_ingest.py` (multi-solution thread, mirrored contest problem, incremental refresh); `forge ingest --source putnam-archive --years 2023` live | **done** (8 tests; live: Putnam 2023 = 12 problems, IMO Shortlist 2022 = 33 problems) |
| 3 | Idea mining and development | `pytest tests/test_ideas.py tests/test_workshop.py`; `forge demo --name dev-single` and `--name dev-combo` | **done** (fixture-only: both developments run end to end on replayed transcripts with real experiments; no live model yet) |
| 4 | Proof and editorial review | `pytest tests/test_review.py tests/test_gates.py` (rejection fixtures per failure mode) | **done** (36 tests; deterministic checks are real, reviewer judgments are fixture artefacts) |
| 5 | Persistent generation and publishing | `pytest tests/test_resume.py tests/test_budget.py tests/test_publish.py` (kill and restart) | pending |
| 6 | Continuous operation | `.github/workflows/forge.yml` valid; `forge controls` passes; live pilot recorded below | pending |

## Next action

Milestone 5: `tests/test_budget.py` (run and monthly limits, retries and parallel reservations,
uncertain requests), `tests/test_resume.py` (kill at every fault point and resume, SIGTERM, lock,
fresh-clone resume through git checkpoints), `tests/test_publish.py` (idempotent folders and index,
shortfall reporting). Also make a fresh machine re-materialise source text when `.cache/` is empty.

## Log

- 2026-11-10: repo initialised locally; brief saved verbatim; identity verified over SSH; remote repo
  creation blocked on missing API credentials (see Outstanding setup).
- 2026-11-10: milestone 1 done. Core package (config, ledger, resumable model calls, sandbox, stages,
  gates, publisher, runner, CLI), fixture corpus and transcripts, `forge demo`, `forge controls`.
- 2026-11-10: milestone 2 done. Adapters: Putnam archive (TeX), IMO Shortlist (PDF text, flagged), AoPS
  (saved-thread importer; direct fetch off by default because robots.txt disallows AI crawlers), neutral
  JSON importer. Source text stays in `.cache/`; `state/corpus/index.jsonl` holds fingerprints and links only.
  AoPS HTML/JSON layouts are implemented from the documented structure and not yet checked on a real saved thread.
- 2026-11-10: milestone 3 done (fixture-only). Idea-card validation, mining, three development routes,
  sandboxed experiments, honest failed-conjecture record; `sample_output/` holds two fixture problems.
- 2026-11-10: milestone 4 done. Gates for correctness, originality, difficulty and editorial failures, with a
  rejection fixture per failure mode and the simplification (revise) path.
