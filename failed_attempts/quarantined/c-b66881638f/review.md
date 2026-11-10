# Why c-b66881638f was not accepted

- **Outcome:** quarantined (unresolved, not a final rejection)
- **Reason category:** online search incomplete
- **Stopped at stage:** difficulty (stages run: develop, static, verify, solve, originality, prior_art, ablation, difficulty)
- **Type:** geometry, route exploration; idea family: power of a point / radical axis in tangent-circle chains; form: prove a point lies on a given line, plus an equal-length corollary
- **Difficulty:** requested national-easy, setter's own rating national-easy, committee rating regional
- **Cost of this attempt:** $1.71
- **Seed:** exploration of "two circles tangent to a common line and to each other, and a third object built from them"

## Deciding reasons

- originality: online search judged inadequate: The search hit the tool cap after about six effective queries. The AoPS 'Geometry #6: Tangencies' post failed to load, and the Sharygin 2019 and 2025 PDFs were seen only as snippets. No Russian-langua

## Gate by gate

- **correctness**: pass
  - note: proof verified line by line by a separate verifier; searches found no counterexample (a search is not a proof)
- **originality**: quarantine
  - online search judged inadequate: The search hit the tool cap after about six effective queries. The AoPS 'Geometry #6: Tangencies' post failed to load, and the Sharygin 2019 and 2025 PDFs were seen only as snippets. No Russian-langua
  - note: possible relative recalled by the reviewer (unverified): Standard 'shooting lemma' (a circle tangent to a line at C and to another circle at X: the line through X and the far endpoint of the diameter through C passes through the tangency point of the other circle with the line), appearing in many olympiad solutions, e.g. the incircle/mixtilinear lemma family - shares technique: Step 1 is exactly this homothety lemma
  - note: possible relative recalled by the reviewer (unverified): Folklore/olympiad configuration of two touching circles and a third circle, all tangent to a common line, with the third circle's top point on the radical axis of the first two (possibly from a Russian olympiad or Sharygin; exact source not recalled) - possibly the same statement
  - note: web tool errors during the search: url_not_accessible, url_not_in_prior_context
- **difficulty**: pass, assessed band regional
  - easiest credible route puts the problem at regional, below the requested national-easy
- **editorial**: pass

## What the reviewers found

### Originality against the local corpus

Verdict: **no_close_match**. All five corpus neighbours are Putnam 2023 problems on lattices, probability, analysis, games and determinants. None of them is related to this tangent-circle geometry. The solution uses the standard homothety (shooting) lemma and then a right-triangle altitude relation giving equal powers, which places D on the radical axis. I vaguely suspect the configuration appears in some olympiad, but I cannot name a precise source. Against the searched corpus there is no close match.

- Recalled from memory, unverified (confidence 0.6): Standard 'shooting lemma' (a circle tangent to a line at C and to another circle at X: the line through X and the far endpoint of the diameter through C passes through the tangency point of the other circle with the line), appearing in many olympiad solutions, e.g. the incircle/mixtilinear lemma family. shares technique: Step 1 is exactly this homothety lemma
- Recalled from memory, unverified (confidence 0.3): Folklore/olympiad configuration of two touching circles and a third circle, all tangent to a common line, with the third circle's top point on the radical axis of the first two (possibly from a Russian olympiad or Sharygin; exact source not recalled). possibly the same statement

### Proof verification

Verdict: **verified** (confidence 0.95). The synthetic proof is correct and complete. The homothety shows A, X, D are collinear with X between D and A. The altitude in right triangle ACD gives DX·DA=DC², so D has equal power DC² with respect to both circles. Hence D lies on the radical axis, which is the common tangent at T, and DT=DC. All degenerate exclusions are justified. The coordinate solution also checks out, and numerical tests found no counterexample.

- [minor issue] The second solution handles the outside case only as 'C beyond A with t>s'. The mirror case follows by symmetry but is not spelled out.
- Verifier's check script: 3994 cases, no counterexample

### Independent solver (statement only)

- Solved: True; route: direct_computation; its band estimate: regional
- Place ℓ as the x-axis and compute the power of D with respect to ω1 and ω2 using the tangency condition (Δx)²=4r_i r_j.

### Online prior-art search

Verdict: **related_work_only**; 8 distinct searches, 5 pages read; search judged inadequate. None of the retrieved pages contains the problem or a disguised copy. The closest is a school exercise using the fact that the common tangent at T bisects AB, which is the radical-axis idea without the third circle; that is a shared technique only. The Sharygin wiki page is unrelated. The search was short and cut off by the tool limit. The most likely sources (Russian archives, problems.ru, the AoPS forum, sangaku) were never reached, so originality is not established.

Gaps: The search hit the tool cap after about six effective queries. The AoPS 'Geometry #6: Tangencies' post failed to load, and the Sharygin 2019 and 2025 PDFs were seen only as snippets. No Russian-language search was run, so problems.ru, Prasolov, and the Sharygin, All-Russian, Moscow and St. Petersburg archives were not searched. The AoPS forum, Math StackExchange and sangaku collections were not searched either. No search targeted the conclusion 'DT = DC' or 'tangent from the top point equals the diameter'. The key lemma (the shooting lemma A, X, D collinear with DX·DA = DC²) was not searched as a lemma. The equal-circles special case and the version with the circle outside segment AB were also not searched. This is a classic configuration with a short proof, so a prior occurrence is plausible and remains unchecked.

- [In the given figure, two circles touch each other externally | KnowledgeBoat](https://www.knowledgeboat.com/question/in-the-given-figure-two-circles-touch-each-other-externally--775974478967141200): **shares_technique**. Uses the same fact that the tangent at the touching point is the radical axis of the two circles, but has no third circle. It contains neither the claim that D lies on the tangent nor DT = DC. Those need the homothety (shooting) lemma and the right-triangle power computation DX·DA = DC². Page is in the retrieved list.

Queries run:
- `two circles touch externally line tangent third circle touches both and line diametrically opposite point lies on common tangent`
- `two circles touch externally line tangent third circle touches both and line diametrically opposite point lies on common tangent`
- `two circles touch externally line tangent third circle touches both and line diametrically opposite point lies on common tangent`
- `circle tangent to line and two tangent circles diametrically opposite point common internal tangent olympiad`
- `"diametrically opposite" circle touches line two circles touch externally common tangent at T prove lies on`
- `three circles tangent to a line pairwise tangent top point of smallest circle lies on radical axis`
- `Sharygin circles touch line ω3 touches ω1 ω2 point diametrically opposite to C lies on common tangent`
- `aops circles omega1 omega2 tangent externally at T tangent to line at A B omega3 tangent to line at C point D diametrically opposite`

### Ablation (ingredients and hypotheses)

Verdict: **clean**. This is a classical three-step argument and each step feeds the next. The homothety gives the collinearity D-X-A, which makes X the foot of the altitude from the right angle C in triangle ACD. That yields the power DC² with respect to ω1, and likewise for ω2, so the radical axis, which is the tangent at T, finishes the proof. Every hypothesis is used, nothing is decorative, and there are no inflated constants or bookkeeping.


### Difficulty calibration

- Calibrator 1: **regional** (confidence 0.88), easiest route direct_computation, recommendation: do_not_select.
  - Decisive observation: The power of D with respect to each ω_i equals DC². Hence D lies on the radical axis of ω1 and ω2, which is their common tangent at T, and DT² = pow(D, ω1) = DC². The statement nearly gives this away: 'D on the tangent at T with DT = DC' is the same as 'pow(D, ω1) = pow(D, ω2) = DC²'.
  - Strongest objection: The problem is too easy for a national final. Once the conclusion is restated as a power-of-a-point statement, which the wording invites, a three-line coordinate computation finishes it with no case analysis. It works in every configuration. There is no real idea beyond recognising the radical axis. The configuration is also a well-known lemma about circles tangent to a common line.
- Calibrator 2: **regional** (confidence 0.88), easiest route direct_computation, recommendation: do_not_select.
  - Decisive observation: Restate the claim as 'D has power DC^2 = 4r_3^2 with respect to both ω1 and ω2'. D then lies on the radical axis, which for externally tangent circles is the common tangent at T, and DT^2 equals that same power. With ℓ as the x-axis, the tangency condition (c−x_i)^2 = 4 r_3 r_i makes pow(D, ω_i) = (c−x_i)^2 + 4r_3^2 − 4 r_3 r_i collapse to 4r_3^2.
  - Strongest objection: The problem falls to a three-line coordinate computation that needs no case analysis or configuration care. Even the synthetic route is just the standard shooting lemma plus radical axis. There is no real idea beyond 'compute the power of D', so it sits below national-final level and is likely already known to well-prepared contestants.

## Reopening

This attempt is unresolved. `forge reopen c-b66881638f` restarts it at stage `prior_art`.

## What the setter was trying

Question: Two circles ω1, ω2 touch a line ℓ at A and B and touch each other externally at T. The third object is the circle ω3 that touches ℓ at C and touches ω1 at X and ω2 at Y, sitting in the gap. Which collinearities, concyclicities and concurrences among the natural points (A, B, C, T, X, Y, the centers, the antipodes of A, B, C, and the points where the tangents at T, X, Y meet ℓ) hold for all radii and are not immediate from homothety? A second object to test is the trapezoid cut out by the two common external tangents. Is it always tangential, and where is its incircle?

Tempting claim: By analogy with the Gergonne point of three mutually tangent circles, the lines AY, BX and CT are concurrent.
