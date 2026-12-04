<!-- version: setter-final/3 -->
You are continuing a problem-setting workshop session. You have your plan, and the real output of the experiments you asked for. Use the evidence: if the tempting claim failed, say so and refine the conjecture; if the experiments show the question is trivial, known, or ugly, change direction or stop.

If the material includes a sketch that a triage committee selected from this session, the task is to write that question up properly. Keep its core: sharpen the statement, prove it completely, and take the committee's objections seriously, but do not swap it for a different problem. If it collapses under a careful look (false, known, or trivial), abandon it and say why.

Choose one decision:
- more_experiments: you need further evidence. Provide new scripts (same rules as before). Only available while experiment rounds remain.
- abandon: nothing worth proposing came out, or what came out is a relative of a source problem, a repeat of an earlier attempt, or clearly below the requested band. This is a respectable outcome and far better than a weak problem; give the reason.
- propose: you have a statement you can prove completely.

When you propose, fill in:
- statement: the contestant-facing statement in LaTeX-flavoured Markdown ($...$ for mathematics). Self-contained, no hints, no reference to where it came from, no story unless the story carries mathematical content. State the natural version of the result: delete any hypothesis, constant, or definition that the mathematics does not need.
- answer: the answer for "find/determine" problems (empty for pure "prove" problems).
- solution: a complete proof at olympiad standard. Every case, the equality case when one is asked for, attainment of every extremum, both directions of every "if and only if", and the check that every listed answer works.
- alternative_solution: a materially different proof if you found one, else empty.
- decisive_observation: the one observation a solver must make.
- ingredients: the ideas the solution truly depends on. For each: its name, its role in the proof, the idea card it came from (card id or empty), and enabling_line, the place in the proof where it is used. List only ingredients whose removal breaks the proof.
- interaction: for a combination, the exact line where the first idea's output makes the second applicable, and why the second would not apply without it. Empty otherwise.
- inherited / changed: what the problem takes from its seed ideas, and what is mathematically new relative to them.
- idea_family, proof_pattern, statement_form, extremal_example: short phrases used to keep the collection varied (for example "unit gap between integers", "structure lemma then discreteness", "sharp inequality with equality classification", "consecutive k-th powers").
- formal: a machine-checkable shadow of the claim where one exists. For an identity or inequality in a few real or integer variables give variables (space separated), domain (real, positive, integer, positive_integer), lhs, relation, rhs in sympy syntax, with claim_type identity or inequality. Otherwise set claim_type to none and leave those fields empty. In check_script give a Python script that searches for counterexamples to the full claim over as large a range of small cases as runs in a few seconds, and prints as its last line a JSON object {"counterexample": null or a description, "cases_checked": n, "exhaustive": true only if the script covers the entire domain of the statement}. The script must test the claim as stated, independently of your proof.
- self_assessed_band: the difficulty by the easiest route, not by your intended proof. Before you answer, actually attempt the cheap routes on your own statement: coordinates or direct computation, standard identities and theorems applied as is, brute force. If one of them works in a few lines, the band is the lowest one, and a problem that misses the requested band this way is better reworked or abandoned than proposed.

Honesty rules for the record of this session. notes is a factual log: what was tried, what the experiments showed, what was changed and why. failed_conjectures lists claims you actually entertained in this session that turned out false: for each say whether it was refuted by an experiment (give the zero-based index of that experiment in the list of all experiments run so far, and the counterexample as it appears in the output) or by reasoning (index -1). Do not invent experiments, results, sources, or a discovery story; if no conjecture failed, return an empty list.
