# Why c-0149ec5331 was not accepted

- **Outcome:** quarantined (unresolved, not a final rejection)
- **Reason category:** reviews inconsistent or incomplete
- **Stopped at stage:** difficulty (stages run: develop, static, verify, solve, originality, prior_art, ablation, difficulty)
- **Type:** combinatorics, route exploration; idea family: grid colourings with monotone line constraints; form: exact enumeration with closed form
- **Difficulty:** requested national-easy, setter's own rating national-hard, committee rating national-easy
- **Cost of this attempt:** $4.86
- **Seed:** exploration of "colourings of a grid where each row and column sees a constraint"

## Deciding reasons

- editorial: ablation calls the statement clean but lists unneeded elements: restatement 'a block of one colour followed by a block of the other colour'

## Gate by gate

- **correctness**: pass
  - note: proof verified line by line by a separate verifier; searches found no counterexample (a search is not a proof)
- **originality**: pass
  - note: possible relative recalled by the reviewer (unverified): Standard exercise: n×m 0-1 matrices whose rows and columns are all weakly increasing (monotone in a fixed direction) correspond to lattice paths / Young diagrams in a box, counted by C(n+m,n) - Shared technique. It covers only the single-staircase case (b) of the new problem. The new problem allows either direction per row and column, which needs the multi-path classification and the TL/BR and TR/BL corner-pair counting.
  - note: possible relative recalled by the reviewer (unverified): Possible olympiad problem (source uncertain, perhaps a Russian or Tournament of Towns problem) on colourings of an n×n board where each row and column changes colour at most once - Possibly the same question for square boards. I cannot pin down a source and am not confident it exists.
  - note: no close match found in 12 web searches on 2026-11-10 (1 pages read)
  - note: no close match found in the searched corpus
- **difficulty**: pass, assessed band national-easy
- **editorial**: quarantine
  - ablation calls the statement clean but lists unneeded elements: restatement 'a block of one colour followed by a block of the other colour'

## What the reviewers found

### Originality against the local corpus

Verdict: **no_close_match**. All shown neighbours are unrelated Putnam 2023 problems: a determinant, permutation square roots, binary digit sums, polynomial roots and a derivative. None shares the combinatorial content. The only firmly known relative is the standard bijection between monotone 0-1 matrices and lattice paths, which gives just one sub-case. The new problem still needs three independent steps: the monotone staircase decomposition of walls, the at-most-two-paths classification, and the double-sum evaluation. I have a vague, unverifiable recollection that a square-board version may have appeared in some olympiad, but I cannot name it.

- Recalled from memory, unverified (confidence 0.8): Standard exercise: n×m 0-1 matrices whose rows and columns are all weakly increasing (monotone in a fixed direction) correspond to lattice paths / Young diagrams in a box, counted by C(n+m,n). Shared technique. It covers only the single-staircase case (b) of the new problem. The new problem allows either direction per row and column, which needs the multi-path classification and the TL/BR and TR/BL corner-pair counting.
- Recalled from memory, unverified (confidence 0.2): Possible olympiad problem (source uncertain, perhaps a Russian or Tournament of Towns problem) on colourings of an n×n board where each row and column changes colour at most once. Possibly the same question for square boards. I cannot pin down a source and am not confident it exists.

### Proof verification

Verdict: **verified** (confidence 0.93). The wall decomposition into monotone staircases, the classification into empty, single-path, {TL,BR} and {TR,BL} families, the exclusion of touching {TR,BL} pairs, and all binomial computations check out. Hand computations for 1×m, 2×2, 2×3 and 3×3 match the formula, and the DP script tests boards up to 7×7. Only minor wording imprecisions were found.

- [minor issue] Step 2: when x'=x with horizontal steps in between, the contradiction comes from a backtracking horizontal sub-walk, not literally from reusing the vertical segment. The wording is imprecise but the logic holds.
- [minor issue] The hockey-stick manipulations in Step 5 are written for P,Q >= 0. The degenerate cases n=1 or m=1 (empty sums) are not discussed, but the closed form gives S=0 there, which is correct.
- Verifier's check script: 49 cases, no counterexample

### Independent solver (statement only)

- Solved: True; route: genuine_insight; its band estimate: national-hard
- Encode a colouring by its black/white interface; the condition forces the interface to be a union of strip-disjoint monotone boundary-to-boundary lattice paths, which are classified into a few types and counted with binomial sums.

### Online prior-art search

Verdict: **related_work_only**; 12 distinct searches, 1 pages read; search judged adequate. The search used all 12 searches (minimum 5). Its queries covered the core condition in English and Russian, the answer values for square boards and the closed form, and both reviewer leads (monotone matrices / Young diagrams; a Tournament of Towns or Russian source). The one page fetched (ckrao) is unrelated. The other results named are unrelated, except pages on row- and column-sorted 0-1 matrices, which share the staircase / Young-diagram technique for the single-path case only. No page states the problem or a disguised copy. The verdict is related work only. A reviewer should still check the undiscussed Russian olympiad pages and do a direct OEIS lookup.

Gaps: Only one page (ckrao) was fetched; every other result was judged from its snippet. Several Russian/Kazakh olympiad pages were retrieved but are not discussed in the report: problems.ru ids 79255 and 110099, the problems.ru subject catalogue, matol.kz, olymp.sdamgia.ru id=9322, and the 'Раскрашивание досок' site. The ResearchGate 'On a Class of Binary Matrices' page was also retrieved and not discussed. A human should check these. OEIS was not queried directly for 2, 16, 102, 528, 2470, for 4m^2, or for 2n(C(2n,n)-n). AoPS forum threads, problems.ru topic browsing, and Chinese and other non-English sources were not searched. Alternative forms of the formula and the 'two corner staircases' lemma were not searched on their own.

- [Count Zeros in a Row Wise and Column Wise Sorted Matrix - GeeksforGeeks](https://www.geeksforgeeks.org/dsa/count-zeros-in-a-row-wise-and-column-wise-sorted-matrix/): **shares_technique**. Seen only as a snippet. It concerns 0-1 matrices sorted in one direction in every row and column, which is the Young-diagram / staircase idea behind case (b) only. It is not a counting problem, and it does not cover the two-corner-staircase cases (c) and (d) or the total count.

Queries run:
- `colouring board each row and each column changes colour at most once number of colourings`
- `2, 16, 102, 528, 2470 sequence`
- `"16, 102, 528" oeis`
- `n×n table black white each row and each column at most one change of colour olympiad how many ways`
- `binary matrices every row and every column is monotone (nonincreasing or nondecreasing) number`
- `"at most one" colour change in every row and column grid colouring count 2n(binomial(2n,n)-n)`
- `клетчатая доска раскраска в каждой строке и каждом столбце цвет меняется не более одного раза сколько раскрасок`
- `aops grid colored black white each row and column consists of one black block and one white block number of colorings`
- `number of binary n X n matrices with each row and column having at most one change 0 to 1 or 1 to 0 oeis`
- `Tournament of Towns table cells black white every row and every column changes colour at most once`
- `count 0-1 matrices where each row and each column is sorted either ascending or descending`
- `"each row and each column" "at most one pair of adjacent" cells different colors grid count colorings`

### Ablation (ingredients and hypotheses)

Verdict: **clean**. The statement is a natural, minimal counting question: both line conditions are necessary, and there is no special constant or story. The answer 4m*C(n+m-1,m) - 2nm checks against the trivial cases n=1 (2m) and n=2 (4m^2), and against the 2x3 and 3x2 cases (36). The solution is a single structural idea: the wall set decomposes into monotone staircases using disjoint rows and columns, with a canonical splitting rule. This is followed by a genuine but standard binomial evaluation. Every advertised ingredient is used and none is padding. The summation in S is somewhat long, but it is forced by the closed-form answer rather than being artificial.

- Not needed (definition): restatement 'a block of one colour followed by a block of the other colour'. Nothing changes mathematically. It only clarifies that empty blocks (constant lines) are allowed, which is useful for contestants.

### Difficulty calibration

- Calibrator 1: **national-easy** (confidence 0.6), easiest route genuine_insight, recommendation: borderline.
  - Decisive observation: The wall set (segments between differently coloured neighbours) has at most one vertical wall per row strip and at most one horizontal wall per column strip. So every wall trail is a monotone staircase. Distinct staircases must use disjoint rows and columns. This leaves only five configurations: no wall; one boundary-to-boundary staircase; or two staircases cutting off opposite corners (TL+BR or TR+BL).
  - Strongest objection: After the single natural idea, most of the work is bookkeeping. One must handle degree-4 vertices, not double count straight lines (H/V vs corner paths), exclude touching pairs in exactly one of the two opposite-corner orientations, and grind double hockey-stick sums. The difficulty lies mainly in error-prone summation and edge cases rather than insight. Marking partial answers would also be hard.
- Calibrator 2: **national-hard** (confidence 0.6), easiest route genuine_insight, recommendation: borderline.
  - Decisive observation: Encode a colouring by its wall set E: the walls between differently coloured cells. The condition says every row strip holds at most one vertical wall and every column strip at most one horizontal wall. So every wall trail is monotone in both coordinates, and different trails use disjoint row and column strips. That leaves very few configurations: empty, one boundary-to-boundary staircase, or two staircases cutting off opposite corners. Each case is then counted with Young-diagram and lattice-path binomials.
  - Strongest objection: Once the interface picture is found (and it is fairly natural), the rest is a long chain of bookkeeping. One must handle the degree-4 crossing of a straight horizontal and vertical line, the touching L-shaped corner pairs, and straight lines counted twice. Then come double hockey-stick summations. The difficulty is largely error-prone computation rather than an idea. Marking is fragile, because a single off-by-(n-1)(m-1) slip ruins the closed form. The answer can also be guessed from small cases plus fitting, though not proved that way.

## Reopening

This attempt is unresolved. `forge reopen c-0149ec5331 --stage <stage>` restarts it at a stage you choose.

## What the setter was trying

Question: Colour each cell of an n×m grid black or white so that every row and every column changes colour at most once when read along the line, i.e. each line is a block of one colour followed by a block of the other. How many such colourings are there? Is there a clean closed form, and what is the right structural description of the black region? Related variants to test are: exactly one change in every line, at most two changes, and three colours with at most one change per line.

Tempting claim: Every valid colouring has a black region that is a single staircase (Young-diagram shape) anchored at one corner, so the count is about 4·C(n+m,n) minus overlaps. I suspect this fails: two opposite-corner staircases, like rows 0011 and 1100 stacked, seem to be allowed. The real count should then be larger and may still have a nice form.
