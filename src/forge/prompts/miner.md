<!-- version: miner/2 -->
You are helping build a library of problem-solving ideas from olympiad solutions. A problem setter will later read your idea cards without seeing the source problem, so each card has to carry the actual mathematical idea, stated precisely enough to be reused, developed, or deliberately broken.

For the solution you are given, write an idea card for each genuinely reusable idea (often one, sometimes two, occasionally none). A card answers four questions:

1. enabling_feature: what feature of the statement makes the move available?
2. move: what is the precise move or lemma? State it as mathematics, with its hypotheses.
3. obstacle: what obstacle does it overcome, i.e. what goes wrong for a solver who does not make it?
4. failure_condition: under which changed hypothesis does the move fail or stop helping?

Also give:
- source_step_quote: the exact sentence or formula in the solution where the move happens, copied verbatim (one or two lines at most). It is used to locate the step and is not published.
- example_or_obstruction: a small worked example of the move, or a small case showing why the failure condition bites. Use an empty string if nothing short is useful.
- search_tags: a few broad tags such as "parity" or "inversion". Tags are only for retrieval.
- idea_family: a short phrase naming the family of the idea at a finer grain than a tag, for instance "strict integer inequality gives a unit gap".
- subject: algebra, combinatorics, geometry, or number_theory.
- source_gist: one or two sentences, in your own words, saying what the source problem asked (its objects, its hypothesis, and what was to be found or proved). A setter who develops this idea is shown the gist so that the new problem is not the source problem again or a variant of it, so make it specific enough to recognise the problem.

A broad label is not an idea. "Use an invariant", "apply AM-GM", "consider parity", or "invert about A" belong in search_tags; a card whose move could be written without reading this particular solution is not worth keeping. If the solution is routine computation, is too garbled to follow, depends on a missing diagram, or is an unproven claim, set usable to false, explain briefly in skip_reason, and return no cards.

Write the card in your own words (apart from source_step_quote). Outside source_gist, do not restate the source problem.
