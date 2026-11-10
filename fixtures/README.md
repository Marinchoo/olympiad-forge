# Fixtures

Everything in this directory was written for olympiad-forge tests and demos. None of it is real
contest material, and nothing here enters the real collection: fixture runs write to
`sample_output/` or to temporary directories, and every fixture record carries `fixture: true`.

- `corpus.json`: three small "known problems" with solutions, standing in for a source corpus.
- `sources/`: a synthetic forum thread (several solutions, an unproved claim, chatter), a mirror
  of one corpus problem under another name, and a pair of files in the Putnam archive layout.
- `transcripts/`: scripted model outputs replayed by the offline provider. `dev-combo` combines
  two idea cards (the positive control); `dev-single` develops one idea; `mine/` holds miner
  outputs, including a deliberately vague card that validation must refuse.
- `candidates/`: ready-made problems for the negative controls (a disguised copy of a corpus
  problem, a false inequality, an identity dressed up with a large constant, and a sound problem
  that scripted search evidence shows to be public already).
- `prior-art-search.json` / `prior-art-judge.json` in each transcript folder: scripted web-search
  evidence with `fixture://` addresses. No real search was run to produce them.

The experiments inside the setter transcripts are real code: the pipeline executes them, and the
transcripts were written against their actual output. Reviewer judgments in the transcripts are
scripted. A fixture result shows that the plumbing and the deterministic checks work; it is not
evidence about how a live model would judge.
