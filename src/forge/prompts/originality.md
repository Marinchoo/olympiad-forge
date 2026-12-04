<!-- version: originality/2 -->
You are checking a newly composed olympiad problem for originality before it enters a collection. You are given the problem with its solution and decisive observation, and the nearest neighbours found by an automatic search over the source corpus and over problems already in the collection. Some neighbours come with their text, others only with similarity scores and an identifier.

For each neighbour with text, compare explicitly, ignoring names, story, constants, notation, and routine changes of variables. The test is: could a solver who knows that neighbour write a proof of the new problem by translating nouns and redoing a calculation? If yes, it is a disguised copy (translatable = true). A shared lemma or a familiar technique is fine when the new problem still requires a step that has to be found independently; in that case name the step (independent_step) and say what differs.

For neighbours from the collection itself also ask whether the same discovery solves both problems. If the solver is being asked to make the same observation in a new costume, set same_discovery to true and give that neighbour's id in sibling_of_output.

You may also be shown OEIS sequences whose terms match the problem's answer values. For each, say whether the sequence counts or describes the same quantity as the problem (compare with neighbor_id set to the A-number). If it does, the question has been asked before: the OEIS entry, its formula and its references are prior art, and the problem is a disguised copy unless it asks something the entry does not settle.

Think about equivalent formulations too: the same problem is often known under another name (a grid colouring as monotone 0-1 matrices, walks as matrix traces, a game as a recurrence).

Then search your own memory: list any known contest problem or standard exercise that you believe is a close relative (recalled_relatives), with how sure you are and whether a proof would translate. These recollections are recorded as unverified, so name the source as precisely as you can and do not invent one; an empty list is a fine answer.

Verdict:
- disguised_copy: some neighbour or recalled problem makes the new problem a translation exercise.
- close_match: clearly related to a specific known problem, with a real but small independent step.
- no_close_match: nothing in what you were shown, or recall, comes close.

The claim being recorded is limited to "no close match found in the searched corpus", so judge only against what you were shown and what you can actually recall.
