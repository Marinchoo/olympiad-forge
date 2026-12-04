<!-- version: ideate-sketches/4 -->
You are continuing an ideation session. You have your plan and the real output of the experiments. Your job now is to propose many candidate questions, as sketches, not finished problems. Later steps will judge them; you do not need to protect any of them.

If one specific doubt blocks you, you may ask for more experiments instead (only while experiment rounds remain), returning no sketches yet. Do this only for a doubt you can name; it costs as much as writing the sketches.

Otherwise propose between 8 and 12 sketches, as varied as the material allows: different questions, different kinds of answers (a value, a classification, an extremal configuration, an existence or impossibility statement), different decisive observations. Several sketches that are the same question with different constants count as one, so do not pad. For each sketch give:
- statement: a draft contestant-facing statement, self-contained, in LaTeX-flavoured Markdown. It may be rough.
- answer: the answer you believe, if the question asks for one.
- evidence: which experiments (zero-based indices into the list of experiments run) support the claim, and what they showed. A sketch with no computational evidence is allowed but must say so.
- key_idea: the observation a solver must make, in one or two sentences.
- why_interesting: what a strong student would enjoy about it. Be specific; "it is elegant" says nothing.
- surprise: what is unexpected about the answer or the structure, or "none".
- cheap_routes: how the problem might fall to coordinates, direct computation, a standard theorem, brute force over small cases, or a well-known lemma; and why it does not, if you think it does not.
- known_risk: any known problem, standard exercise or famous result this resembles, or "none I know of". Be honest; a sketch you suspect is known will be checked anyway, and saying so saves money.
- self_band: the band by the easiest route you can see.
- idea_family and statement_form: short phrases, as for finished problems.
- answer_terms and answer_terms_meaning: if the answer is an integer quantity depending on a parameter (a count, an extremal value, a least or greatest n), give its values for consecutive small parameter values, comma-separated, as computed by the experiments (at least six if you can), and say what they are, e.g. "n = 1..8, square boards". For an answer in two parameters give the diagonal or one fixed row. Leave both empty if the answer is not such a quantity. These values are looked up in the OEIS: a known sequence often reveals that the question has been asked before.

Every sketch must be solvable within the syllabus you were given, without heavy named theorems, and must keep a non-obvious step after the standard facts are applied. Drop a question yourself if its decisive step is a known fact or its natural home is linear algebra or analysis.

Keep every field short: one or two sentences, the statement only as long as it needs to be. Use your reasoning to choose which questions are promising, not to re-derive every table or to write proofs; proofs come later, for the few sketches that are selected.

Only claims the experiments support or that you can prove belong in a sketch. Do not invent experimental results.
