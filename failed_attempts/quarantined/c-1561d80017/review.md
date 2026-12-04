# Why c-1561d80017 was not accepted

- **Outcome:** quarantined (unresolved, not a final rejection)
- **Reason category:** close variant of a known problem
- **Stopped at stage:** difficulty (stages run: develop, static, originality, verify, solve, prior_art, ablation, difficulty)
- **Type:** geometry, route exploration; idea family: antipodal coupling of two triangles on a common chord; form: line through two moving centres passes through a fixed point
- **Difficulty:** requested national-easy, setter's own rating national-easy, committee rating regional
- **Cost of this attempt:** $1.66
- **Seed:** exploration of "a point moving on a circle and the locus of an associated centre"

## Deciding reasons

- originality: online search judged inadequate: No pages were opened, and the tool can only return snippets. The Japanese theorem pages and the AoPS thread looked close in the report's own judgment (it called them a close variant) and were never fo

## Gate by gate

- **correctness**: pass
  - note: proof verified line by line by a separate verifier; searches found no counterexample (a search is not a proof)
- **originality**: quarantine
  - online search judged inadequate: No pages were opened, and the tool can only return snippets. The Japanese theorem pages and the AoPS thread looked close in the report's own judgment (it called them a close variant) and were never fo
  - note: possible relative recalled by the reviewer (unverified): Incenter–excenter lemma (trillium theorem), standard: the arc midpoint N is equidistant from A, B and the incentre - Standard lemma used as a tool. It is not a full solution, since the antipodal-parallel-chords cancellation is still needed.
  - note: possible relative recalled by the reviewer (unverified): Vaguely recalled olympiad geometry problem (possibly Sharygin or an Iranian olympiad; source not identified): fixed chord BC, A moving on the circumcircle, A' its antipode, and the line through the incentres of ABC and A'BC passes through a fixed point - If it exists, it would be essentially the same statement and could make the problem a near-copy.
- **difficulty**: pass, assessed band regional
  - easiest credible route puts the problem at regional, below the requested national-easy
- **editorial**: pass
  - note: artificial difficulty noted (no credit given): Step 1 is a small edge-case check about which arc contains Q, not an idea, but it is mathematically required and not padding.; The non-degeneracy of the line I_PI_Q (d_1+d_2>2R) is a short bookkeeping point.; The semicircle case γ=180° is a mild edge case covered by the same proof, with Z=O.; The pr
- **interest**: pass
  - note: triage: pooled interest 7.5/10 from 3 judges, spread 1.0, picked by 3

## What the reviewers found

### Originality against the local corpus

Verdict: **no_close_match**. All shown neighbours are from unrelated areas: number theory, linear algebra, combinatorics and analysis. None of them contains incentres, arc midpoints or a fixed-point locus, so none permits a translation. The solution relies on the standard incenter–excenter lemma plus an independent observation: P+Q=N1+N2 makes the chords PN2 and QN1 antiparallel, so a weighted average of the incentres is constant. I have a weak, unverified recollection of a similar olympiad statement (antipodal vertex, incentres, fixed point) but cannot name a source with confidence. Against the searched corpus there is no close match.

- Recalled from memory, unverified (confidence 0.95): Incenter–excenter lemma (trillium theorem), standard: the arc midpoint N is equidistant from A, B and the incentre. Standard lemma used as a tool. It is not a full solution, since the antipodal-parallel-chords cancellation is still needed.
- Recalled from memory, unverified (confidence 0.2): Vaguely recalled olympiad geometry problem (possibly Sharygin or an Iranian olympiad; source not identified): fixed chord BC, A moving on the circumcircle, A' its antipode, and the line through the incentres of ABC and A'BC passes through a fixed point. If it exists, it would be essentially the same statement and could make the problem a near-copy.

### Proof verification

Verdict: **verified** (confidence 0.96). Every step checks. The incentre–excentre lemma places I_P and I_Q at the fixed distances d2 and d1 from N2 and N1 along antiparallel directions, because PN1QN2 is a rectangle. The weighted combination d1·I_P + d2·I_Q is therefore constant, which gives the fixed point Z on N1N2. The proof also shows I_P≠I_Q, and the explicit identification of Z is correct.

- Verifier's check script: 20000 cases, no counterexample

### Independent solver (statement only)

- Solved: True; route: known_trick; its band estimate: national-easy
- Use the incenter–excenter lemma to write each incentre as a point on a side of rectangle PMQN at a fixed distance from M or N, then eliminate the moving direction.

### Online prior-art search

Verdict: **related_work_only**; 7 distinct searches, 0 pages read; search judged inadequate. Only shared-technique material was found: the Japanese rectangle theorem (an alternative route, but without the fixed point or the antipodal condition), the incentre-excentre lemma, and USAJMO 2016/1. No same problem or disguised copy turned up in the snippets. The search is judged inadequate: the pages that looked close were never followed up with a more specific search, and the search overran its allowance. A human reviewer should check the Sharygin and Iranian archives and the full Japanese-theorem sources before accepting the problem as original.

Gaps: No pages were opened, and the tool can only return snippets. The Japanese theorem pages and the AoPS thread looked close in the report's own judgment (it called them a close variant) and were never followed up with a more specific search for the antipodal or fixed-point case. The report also admits it exceeded the allowance (7 searches against 6). The Sharygin and Iranian Geometry Olympiad lead was not found, and the archives, Crux, Kvant and other languages were not searched. The numeric answer form and the AB-diameter special case were not searched.

- [Japanese theorem for cyclic quadrilaterals](https://en.wikipedia.org/wiki/Japanese_theorem_for_cyclic_quadrilaterals): **shares_technique**, source not among the retrieved pages. The theorem gives a rectangle of incentres but no fixed point. The new problem needs a further argument, using the antipodal condition, that the rectangle's centre is independent of P. The report called this a close variant, but that overstates it: the theorem is a general tool that yields an alternative route, not a statement of the same family. Not in the retrieved list (no pages were retrieved; snippet only).
- [Cut the Knot: Cyclic Quadrilateral (Japanese theorem)](https://www.cut-the-knot.org/Curriculum/Geometry/CyclicQuadrilateral.shtml): **shares_technique**, source not among the retrieved pages. Same Japanese theorem; the report quotes nothing from this page. The title is not given exactly in the report, so it is approximated. Not in the retrieved list.
- [ABCD cyclic --> incenters of BCD, etc. form rectangle](https://artofproblemsolving.com/community/c6h24483p154713): **shares_technique**, source not among the retrieved pages. Thread on the rectangle theorem; no fixed point or antipode. Not in the retrieved list.
- [2016 USAJMO Problems/Problem 1](https://artofproblemsolving.com/wiki/index.php/2016_USAJMO_Problems/Problem_1): **shares_technique**, source not among the retrieved pages. Uses the incentre/arc-midpoint lemma, but it concerns a circle through a fixed point, with no antipode and a different configuration. Not in the retrieved list.

### Ablation (ingredients and hypotheses)

Verdict: **clean**. The proof is one connected idea: the incentre lemma gives I_P and I_Q as fixed points plus constant multiples of a unit vector, the rectangle makes the vectors opposite, and a fixed weighted average cancels them. Each ingredient and hypothesis is needed. The arc-at-most-180° condition is what guarantees the two triangles use different arc midpoints, so it is not arbitrary. There are no large constants, heavy bookkeeping, or decorative hypotheses, and no more natural restatement exists.

- Artificial difficulty: Step 1 is a small edge-case check about which arc contains Q, not an idea, but it is mathematically required and not padding.
- Artificial difficulty: The non-degeneracy of the line I_PI_Q (d_1+d_2>2R) is a short bookkeeping point.
- Artificial difficulty: The semicircle case γ=180° is a mild edge case covered by the same proof, with Z=O.
- Artificial difficulty: The problem is slightly hidden because the fixed point must be guessed, for example from the symmetric case where AB is a diameter or from the weights d_2:d_1.

### Difficulty calibration

- Calibrator 1: **regional** (confidence 0.65), easiest route known_trick, recommendation: borderline.
  - Decisive observation: By the incenter–excenter lemma, I_P lies on PN at the fixed distance NA from N, and I_Q lies on QM at the fixed distance MA from M. Here M and N are the midpoints of γ and of the complementary arc. Since PQ and MN are both diameters, PNQM is a rectangle, so I_P and I_Q sit on two parallel lines through the fixed points N and M, at fixed distances in opposite directions. The line I_PI_Q therefore cuts MN in the fixed ratio NA:MA.
  - Strongest objection: Once the standard incenter–excenter lemma is quoted, the rest is an immediate observation (two diameters form a rectangle) followed by a one-line elimination. There is essentially no non-obvious step left, so this is a textbook exercise on the lemma rather than a national-final problem.
- Calibrator 2: **national-easy** (confidence 0.55), easiest route known_trick, recommendation: borderline.
  - Decisive observation: By the incentre–excentre lemma, I_P lies on PN2 with N2I_P = AN2, and I_Q lies on QN1 with N1I_Q = AN1. Here N1 and N2 are the midpoints of the two arcs AB. Since PQ and N1N2 are both diameters, PN1QN2 is a rectangle, so PN2 and QN1 are parallel and point in opposite directions. The two incentres therefore sit at fixed distances along opposite, parallel rays from the fixed points N2 and N1. Weighting by these distances eliminates the moving direction, so line I_PI_Q passes through the fixed point dividing N1N2 in the ratio AN1:AN2. That point is the foot of the bisector of the right angle N1AN2.
  - Strongest objection: Once the incentre–excentre lemma is quoted, which any prepared contestant does reflexively here, the rest is a one-line observation (two diameters give a rectangle) followed by a linear combination. There is little left to discover, and the arc-side check (Q lies on the other arc) is the only care needed. Many contestants would finish in well under an hour, so it may sit closer to regional level.

## Reopening

This attempt is unresolved. `forge reopen c-1561d80017` restarts it at stage `prior_art`.

## What the setter was trying

Question: When a point P runs on a fixed circle, which centres of natural P-dependent triangles trace a line or a circle, and which trace higher-degree curves? The triangles tested are ABP with fixed A and B, the triangle cut out by chords through a fixed point, the triangle cut out by the tangent at P and two fixed lines, and the triangle P P1 P2 obtained by re-intersecting PA and PB with the circle. Also, for which pairs of centres does the joining line pass through a fixed point?

Tempting claim: Every 'reasonable' centre of a triangle built from P and fixed data traces a circle or a line when P runs on a circle. If it does not, the locus is a conic.
