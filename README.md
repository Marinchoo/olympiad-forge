# olympiad-forge

A resumable system for composing original olympiad problems: it ingests solved problems, mines
the specific ideas in their solutions, runs a setter's workshop (questions, small experiments,
failed conjectures, proofs), and passes every candidate through independent review gates before
anything enters the collection.

`PROJECT_BRIEF.md` holds the requirements verbatim. `BUILD_STATUS.md` says what is built, what has
only been verified on fixtures, and the next action. **Read `BUILD_STATUS.md` first.**

## Setup

```bash
python3 -m venv .venv && .venv/bin/pip install -e ".[dev]"
.venv/bin/python -m pytest          # deterministic tests, no network, no model
.venv/bin/forge controls            # negative, recovery and positive controls (offline)
```

For live runs set the model credential in your own shell. The default provider is OpenRouter
(`export OPENROUTER_API_KEY=...`); `[model] provider = "anthropic"` uses `ANTHROPIC_API_KEY` instead.
OpenRouter reports the exact cost of every request, and the ledger records that figure.

Before spending: `forge estimate --budget 25` says what a session is likely to cost (from the real
cost of every call in earlier runs), and `forge check` makes two tiny live calls (a few cents) that
confirm structured output and web search work through the provider. `config/profiles/pilot.toml`
(on by default via `profile = "pilot"`) is a budget profile: it keeps the writing and the
acceptance judgments on Opus and moves sorting and searching to Sonnet; read its header for the
trade-offs. `FORGE_PROFILE=none` switches it off for one command.

## Everyday commands

```bash
forge ingest --source putnam-archive --years 2022,2023     # fetch and parse a source (polite, cached)
forge ingest --source imo-shortlist --years 2022
forge import-aops saved-thread.html                        # threads you saved yourself
forge mine --limit 10 --max-cost-usd 2                     # idea cards from ingested solutions

forge generate --difficulty national-hard --count 20 --max-cost-usd 5
forge resume                                               # finish pending candidates and the open batch
forge status                                               # collection, pending work, spend, why runs ended

forge review my-problem.json --difficulty national-easy    # send your own problem through the gates
forge failures                                             # rebuild failed_attempts/ (also done after every run)
forge rate <id> 4 --note "surprising equality case"        # your verdict; calibrates the triage judges
forge estimate --budget 25                                 # likely cost of a session, from past live runs
forge check                                                # two tiny live calls that test the provider
forge shelve <id> --reason "..."                           # set a pending candidate aside (forge reopen resumes it)
forge reopen <id> [--stage prior_art]                      # send a quarantined candidate back into review
forge reopen --inadequate-search                           # ...all those held only for an incomplete web search
forge redecide <id>                                        # re-apply the gates to saved reviews (free), after a rule change
forge audit --sample 5                                     # pattern statistics, siblings, random reading list
forge retire <id> --reason "weaker sibling of <id>"        # withdraw an accepted problem
forge demo                                                 # offline fixture run into sample_output/
```

Difficulty bands, subject and route weights, models, budgets and the schedule are all in
`forge.toml`. Calibration anchors are in `config/anchors.toml`, exploration objects in
`config/objects.toml`, prompts in `src/forge/prompts/` (each carries a version that is recorded
with every model call).

`generate` chooses the difficulty band before any candidate exists. If a run finds three
acceptable problems out of a requested twenty, it publishes three and reports a shortfall of
seventeen; the batch stays open and `forge resume` or the next scheduled run keeps filling it.

## Ideation sessions: many sketches, few problems

Since December 2026 a run does not ask the setter for one problem at a time. Each **ideation
session** (`src/forge/ideation.py`, configured under `[ideation]`) works like a problem committee:

1. **plan and explore**: the setter plans experiments on a starting object or idea and they run in
   the sandbox; the setter is asked for computations that could surprise it, not confirm it;
2. **sketch**: from the real output it proposes 10-20 rough sketches, each with its evidence,
   key idea, why it might be interesting, how it might fall to cheap routes, and what it resembles;
3. **filter (free)**: sketches that match a known problem, a collection problem, an earlier sketch
   or each other are dropped, as are sketches citing experiments that never ran;
4. **triage**: three judges on a cheaper model score every surviving sketch for interest (1-10)
   and difficulty separately, without seeing ids and in different orders, and say whether they
   recognise it; anything recognised, below `min_interest`, or below the requested band is dropped;
5. **probe**: the best few get a short web search (four searches); anything public is dropped;
6. **select**: the top two (never two from the same idea family) are written up and go through
   the full review below.

Interest is also a gate at the end: a session-born problem is rejected if its pooled triage score
is below `min_interest`, if the calibrators' mean elegance is below `min_elegance`, or if every
calibrator recommends not selecting it. `failed_attempts/SKETCHES.md` lists every sketch of every
session and what happened to it.

**Rate problems.** `forge rate <id> <1-5> --note "..."` records your verdict; the triage judges and
the setter see your most recent ratings and notes as examples of what you find interesting. A few
ratings, high and low, do more for the taste of the system than any prompt change.

Set `[workshop] mode = "single"` to go back to one problem per session.

## What happens to a candidate

- **develop.** The setter gets a band, a subject, a route (one idea, a combination, or exploration
  of an object) and idea cards in our own words. With each card it is told which known problem the
  card was mined from, so that it can stay away from that problem; it is also shown earlier
  attempts from the same seed and how the selection committee rated earlier proposals for the
  band. It never sees anchors. It plans experiments as Python scripts; they are executed in a
  restricted subprocess and their real output is fed back. A failed conjecture that cites an
  experiment is kept only if that experiment actually ran.
- **static (free).** Statement and proof are fingerprinted (names, story, large constants and
  notation normalised away) and compared with the source corpus, the collection and earlier
  rejected candidates. A symbolic claim is attacked by exact search over a grid with boundary and
  equal values; check scripts are run. A counterexample, a normalised match, or a shortcut such as
  "expands to 0 = 0" ends the candidate here, before any reviewer is paid.
- **originality.** The nearest neighbours in the local corpus and the collection are compared
  explicitly: could someone who knows the neighbour translate its proof? The problems the
  candidate's own idea cards came from are always among them. This runs before the proof is
  refereed because it is the commonest reason for rejection and the cheaper check.
- **verify.** A fresh verifier checks the proof line by line and attacks the claim; it may write
  its own check script, which is run. If it finds fixable defects (a gap, a misstated example),
  the setter repairs the write-up once and the repaired proof is refereed again from scratch. A
  claim judged false is never sent for repair.
- **solve.** A solver sees only the statement and looks for the *easiest* proof.
- **prior_art (online).** A searcher with web search and page fetch looks for the same problem
  or a close relative that is already public, from several angles (the condition, the answer or
  extremal example, the key lemma, leads from earlier reviewers). A second reader turns its
  report into a verdict. Independently of both, every fetched page and every quoted statement is
  compared with the candidate by the same normalised similarity as the local corpus, and the
  number of searches actually executed must reach a minimum or the check counts as not done.
  Public relatives that are found are remembered (fingerprint and link), so later candidates
  resembling them are refused for free.
- **ablation.** Each advertised ingredient and each hypothesis is removed in turn. A simpler
  natural statement sends the problem back as a child candidate that is reviewed from scratch.
- **difficulty.** Independent calibrators compare the easiest sound solution with held-out anchor
  problems and must name the decisive observation, how a contestant finds it, and their strongest
  objection.
- **decide.** Correctness, originality and difficulty are separate gates, plus an editorial gate
  (forced combinations, contrived statements, siblings, leaks). Each returns pass, reject or
  quarantine. One failed gate decides; the recorded elegance score is never consulted.

An accepted problem becomes `problems/<difficulty>/<stable-id>/` with `statement.md`,
`solution.md`, `motivation.md` (development history as recorded, kept apart from the reviewers'
retrospective explanation) and `metadata.json` (bands, provenance links, nearest relatives, the
originality comparison and its search scope, verification status). `problems/INDEX.md` is the
browsable index. Originality is only ever claimed as "no close match found in the searched
corpus or in N web searches on DATE" (the queries are recorded in `metadata.json`), and every
problem is marked as awaiting human review.

### What was not accepted, and why

Every candidate that does not enter the collection is written to `failed_attempts/`: the problem
as proposed, the proof as proposed, and a `review.md` that gives the deciding reasons, the status
of each gate, what each reviewer found, and links to anything the problem matched.
`failed_attempts/INDEX.md` groups the attempts by reason (copy of a corpus problem, already public
online, close variant, false claim, too easy, proof not established, search incomplete, and so on)
and by type (subject and route), with the cost of each. The folder is rebuilt from the state after
every run, so a candidate that is reopened or later accepted disappears from it.

### Originals only

`strict_originality = true` (the default) rejects a candidate when any known problem, in the
local corpus or found online, is the same problem, a disguised copy, **or a close variant**, even
if the new problem adds a small step. Sharing a technique with a known problem is allowed. A
reported source that the search tools never actually retrieved is not trusted in either
direction: the candidate is quarantined for a human to check. The online check is configured
under `[review.online]`; it can be turned off, in which case the published claim says that no
online search was run.

Two things to know. A search that finds nothing is not proof that nothing exists: coverage of
non-English sources, books and paywalled journals is poor. And searching means that fragments of
the unpublished statement are sent to the search provider as queries; if a problem must stay
confidential until a contest, review it with `enabled = false` and search by hand.

## Budgets and resuming

- Every model call gets a stable request id derived from its content. The id and a worst-case
  cost reservation are written to `state/ledger/` **before** the request is sent; the result is
  saved to `state/responses/` as soon as it returns and reused ever after.
- `--max-cost-usd` bounds a run and `[budget] monthly_ceiling_usd` bounds a calendar month, across
  retries and parallel calls. A run that cannot afford the next reservation stops with outcome
  `budget_exhausted` and leaves the candidate at its current stage.
- The Messages API has no idempotency key. A request that was issued but has no saved result
  (killed worker, timeout, dropped stream) is recorded as `uncertain`: its reservation stays
  charged and it may be re-issued at most `max_attempts_per_request` times in total.
- `forge resume` or the next run continues every pending candidate from its recorded stage.
  Publishing is keyed by the stable id and is idempotent.

## Scheduled operation

`.github/workflows/forge.yml` runs `forge scheduled` on a cron schedule and on manual dispatch.
**The daily schedule is currently switched off** (`paused = true`); see "Pause" below to turn it back on.
The run resumes pending work, mines a few idea cards, then fills a batch from the `[scheduled]`
profile (band, count, per-run limit), committing state after every step so that a fresh runner
can pick up where a killed one stopped.

Setup, once:

```bash
gh secret set ANTHROPIC_API_KEY --repo Marinchoo/olympiad-forge
```

- **Change what it does:** edit `[scheduled]` and `[budget]` in `forge.toml`; after changing
  `cron` run `forge schedule-sync`.
- **Pause / resume the schedule:** set `paused` under `[scheduled]` in `forge.toml`, run
  `forge schedule-sync` (it removes or restores the workflow's cron trigger), commit and push.
  The repository variable `FORGE_PAUSED=1` also makes scheduled runs exit without doing anything.
- **Run now:** `gh workflow run forge.yml -f command=generate -f difficulty=imo-medium -f count=2 -f max_cost_usd=6`
- **Why was a run quiet?** The run page summary shows `forge status`. Each run record in
  `state/runs/` has an `outcome`: `completed`, `shortfall` (candidates were started and none or
  too few passed; `rejection_summary` counts the reasons), `budget_exhausted`,
  `monthly_ceiling_reached`, `provider_unavailable` (credentials or credit), `interrupted`,
  `killed`, `error`, or `paused`.
- Overlapping writers are prevented by the workflow's concurrency group and by a lock in the state
  directory; a checkpoint push that finds the remote changed stops the run.

## Sources

See `docs/SOURCES.md`. In short: the Putnam archive (TeX) and the IMO Shortlist booklets (PDF
text, flagged as approximate notation) are fetched politely and cached locally; AoPS is imported
from threads you saved yourself, and direct fetching is off by default because the site disallows
AI crawlers. Source text is never committed and never published: the repository keeps
fingerprints, links and idea cards written in our own words.

## What is and is not verified

`BUILD_STATUS.md` keeps the current list. The deterministic parts (ledger, resume, publishing,
normalisation, counterexample search, shortcut attacks, gates) are covered by tests. Judgments
made by a model (is this proof complete, is this a disguised copy, how hard is this) are only as
good as the model and the prompts; the fixtures replay scripted transcripts and therefore say
nothing about live judgment quality. Treat every accepted problem as a draft for human review.

## Layout

```
src/forge/            package (cli, pipeline, review/, sources/, llm/, prompts/)
forge.toml            configuration          config/   anchors and exploration objects
state/                durable state (committed): candidates, responses, ledger, runs, corpus index, idea cards
problems/             the collection         sample_output/  fixture demo output (not the collection)
failed_attempts/      every candidate that was not accepted, with the reviews that explain why
fixtures/             synthetic corpus, transcripts and control candidates for tests
tests/                pytest suite           docs/     sources and operations notes
```
