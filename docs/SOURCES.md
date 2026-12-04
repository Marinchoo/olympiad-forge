# Sources and their access rules

Checked on 2026-11-10. Re-check before enabling anything new; the rules below are encoded in
`forge.toml` and in the adapters, not just written here.

| Source | What | Access | Reuse position taken |
|---|---|---|---|
| `putnam-archive` (kskedlaya.org/putnam-archive) | Putnam problems and solutions as TeX, one pair of files per year | `robots.txt` allows these paths. Fetched at most once per 3 s, cached, revalidated only with `--refresh`. | Statements are MAA copyright and redistribution is restricted; the solution authors ask for links instead of reproduction and that the solutions not be called official. Text stays in `.cache/`, solutions are labelled `compiled`, and published material only links to the archive. |
| `imo-shortlist` (imo-official.org) | Shortlist booklets with official solutions, one PDF per year | `robots.txt` states no restrictions. One PDF per year, 5 s spacing, cached. | Text stays in `.cache/`. Extraction loses notation, so records are flagged `pdf-text`; geometry and any text mentioning a figure is flagged `diagram_missing`. |
| `aops` (artofproblemsolving.com) | Forum threads with many user solutions | `robots.txt` allows general crawling, disallows AI crawlers (ClaudeBot, anthropic-ai, GPTBot and others) and reserves AI-training use. **Direct fetching is off** (`direct_fetch = false`). | Use `forge import-aops` on threads you saved yourself, if your use is permitted. User posts are kept as `alternative` (a written proof, vetted by nobody) or `forum-unverified` (a claim); unverified claims are never mined. |
| `web-search` (found by the online prior-art check) | Public problems that a candidate turned out to match or closely resemble | Reached through the model provider's web search and fetch tools during review, never crawled by this project. `[review.online] blocked_domains` excludes sites. | Only the link and a fingerprint are committed. Page text is compared in memory and discarded; a short quotation of the matched statement is kept with the rejected candidate as the reason for rejection and is never published. |
| OEIS (oeis.org) | Terms and names of every sequence (`stripped.gz`, `names.gz`, about 42 MB), and individual entries | `robots.txt` disallows `/search` for automated clients, so forge never uses it. The two data files are downloaded once into `.cache/oeis/`; entry pages `/Annnnnn?fmt=json` (allowed, 10 s crawl delay) are fetched for at most two matches per problem. | CC BY-SA 4.0. Only A-numbers, names and links are kept in state; nothing is published. |
| `owner-report` | Prior art the owner found by hand (e.g. IBM Ponder This, March 2004, for the grid-colouring problem) | Recorded with `merge_into` from the owner's report. | Link and fingerprint only. |
| `local-import` | Your own notes or licensed collections in the neutral JSON format (`src/forge/sources/local.py`) | Local files only. | Whatever your licence allows. |

## What is stored where

- `.cache/` (git-ignored): fetched pages and the full text of statements and solutions. On GitHub
  runners it is restored with `actions/cache`; if it is empty, `forge scheduled` refetches a few
  source files per run for indexed problems that lack text.
- `state/corpus/index.jsonl` (committed): identifiers, URLs, retrieval dates, content hashes,
  solution kinds and authors, and fingerprints (formula skeletons with renamed variables and
  hashed word pairs). No statement or solution text.
- `state/ideas/cards.jsonl` (committed): idea cards in our own words, with a locator (offset and
  hash) for the step of the source solution they came from. The verbatim quote is not stored.
- `problems/`: never contains source statements or solutions; provenance is by link.

## Merging and deduplication

A problem is identified by contest, year and label (with a few contest aliases such as
ISL = IMO Shortlist), and failing that by statement similarity of at least 0.90 after
normalisation, so a contest problem mirrored on two sites becomes one record with two provenance
entries. Solutions are compared by proof fingerprint: a repost of a solution already held is
folded into it as a mirror (the most authoritative copy is kept), a genuinely different proof is
kept as a separate solution. Re-ingesting unchanged material is a no-op.

## Not yet checked against live data

- The AoPS saved-page and site-JSON layouts are implemented from the documented structure
  (`cmty-post` elements, LaTeX in image `alt`, `post_canonical` fields). Verify on one thread you
  saved yourself before relying on them.
- Only Putnam 2023 and IMO Shortlist 2022 have been fetched and parsed so far. Older booklets may
  use different section headings.
