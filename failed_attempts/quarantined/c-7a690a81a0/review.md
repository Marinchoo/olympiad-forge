# Why c-7a690a81a0 was not accepted

- **Outcome:** quarantined (unresolved, not a final rejection)
- **Reason category:** online search incomplete
- **Stopped at stage:** difficulty (stages run: develop, static, verify, solve, originality, prior_art, ablation, difficulty)
- **Type:** algebra, route exploration; idea family: integrality of power sums under symmetric constraints; form: determine all values of a symmetric function
- **Difficulty:** requested national-easy, setter's own rating national-easy, committee rating regional
- **Cost of this attempt:** $1.16
- **Seed:** exploration of "symmetric expressions in three real variables under a constraint on their sum and sum of squares"

## Deciding reasons

- originality: online search judged inadequate: In effect only one query was run and only its first result was read; the tool limit blocked everything else. The searches never covered the problem's angles: the exact conditions in other letters, the

## Gate by gate

- **correctness**: pass
  - note: proof verified line by line by a separate verifier; searches found no counterexample (a search is not a proof)
- **originality**: quarantine
  - online search judged inadequate: In effect only one query was run and only its first result was read; the tool limit blocked everything else. The searches never covered the problem's angles: the exact conditions in other letters, the
- **difficulty**: pass, assessed band regional
  - easiest credible route puts the problem at regional, below the requested national-easy
- **editorial**: pass
  - note: artificial difficulty noted (no credit given): Computing q_4, q_5, q_6 by the recurrence is mild bookkeeping, but it is short and genuinely needed to reach the m^2/3 term. No large constants or heavy notation are present.

## What the reviewers found

### Originality against the local corpus

Verdict: **no_close_match**. None of the shown neighbours (Putnam 2023 problems) is related beyond superficial polynomial content. The new problem uses a familiar technique: Newton recurrences for power sums and lifting integrality past the factor 3 via a higher power sum. It combines this with passing to squares and a discriminant bound, and I recall no specific known problem it translates from.

- Recalled from memory, unverified (confidence 0.4): Standard exercise (various olympiad training sources): if the power sums of a few numbers are integers for small n then all power sums are integers / the elementary symmetric functions are integers; the classic case is x+y, x^2+y^2, x^3+y^3, x^4+y^4 integers implies x^n+y^n is an integer for all n. Same general technique: Newton identities, plus removing the denominator 3 in p_3 = e_1^3 - 3e_1e_2 + 3e_3 by examining a higher power sum.

### Proof verification

Verdict: **verified** (confidence 0.96). Both proofs are correct. Necessity: q3 integer gives 3t∈Z, q6 integer then forces t∈Z, and the discriminant gives t≤4. Sufficiency follows from the integer recurrence with integer initial values. The answer {0, ±1, ±√2, ±√3, ±2} is correct.


### Independent solver (statement only)

- Solved: True; route: direct_computation; its band estimate: national-easy
- Use Newton's identities for the power sums of a^2, b^2, c^2 (roots of y^3−6y^2+9y−(abc)^2) and compute the first few terms to force (abc)^2 to be an integer.

### Online prior-art search

Verdict: **no_match_found**; 8 distinct searches, 0 pages read; search judged inadequate. The searcher's tool failed after essentially one query. The only page the report discusses (Cuemath, on the identity for a²+b²+c²) is unrelated. No same problem, disguised copy or close variant was found. Because the search was nowhere near adequate, this verdict says little about originality and a full search is still needed. The most likely related item is the classic two-variable power-sum integrality exercise, which at most shares the recurrence technique. The new problem additionally asks for a specific set of values of abc and needs the discriminant bound.

Gaps: In effect only one query was run and only its first result was read; the tool limit blocked everything else. The searches never covered the problem's angles: the exact conditions in other letters, the cubic x³−3x−k or a 2cos form, the answer set {0, ±1, ±√2, ±√3, ±2} or (abc)² ∈ {0,…,4}, the key step of using p₆ to clear the factor 3, generalisations to all power sums or other values of a²+b²+c², and AoPS, StackExchange and olympiad archives. Several possibly relevant retrieved pages were never read or assessed. These include the Medium and Quora pages on the classic 'x+y, x²+y², x³+y³, x⁴+y⁴ integers ⇒ xⁿ+yⁿ integer' exercise, which most likely only shares the technique. They also include the Quora page on a+b+c=0, a²+b²+c²=6, a³+b³+c³=6, which is a routine power-sum computation and probably not this problem.


Queries run:
- `a+b+c=0 a^2+b^2+c^2=6 a^{2n}+b^{2n}+c^{2n} integer abc`
- `a+b+c=0 a^2+b^2+c^2=6 a^{2n}+b^{2n}+c^{2n} integer abc`
- `a+b+c=0 a^2+b^2+c^2=6 a^{2n}+b^{2n}+c^{2n} integer abc`
- `a+b+c=0, a^2+b^2+c^2=6, find all possible values of abc integer power sums`
- `"a^2+b^2+c^2=6" "a+b+c=0" abc integer for all n`
- `real numbers a+b+c=0 a^{2n}+b^{2n}+c^{2n} integer for all n olympiad`
- `x+y, x^2+y^2, x^3+y^3, x^4+y^4 integers then x^n+y^n integer for all n`
- `a^n+b^n+c^n integer for all n a+b+c=0 abc possible values`

### Ablation (ingredients and hypotheses)

Verdict: **clean**. This is a single-idea problem. Passing to squares turns the condition into an integer recurrence with parameter t=(abc)^2. Integrality then forces t∈Z through a short two-step denominator argument, and reality caps t at 4 via the discriminant. Every hypothesis earns its place: dropping reality gives infinitely many answers, dropping a+b+c=0 breaks the reduction, and the even-power condition creates the pleasant twist of irrational values ±√2, ±√3. The constant 6 is a natural normalization. No decoration or forced combination was found.

- Artificial difficulty: Computing q_4, q_5, q_6 by the recurrence is mild bookkeeping, but it is short and genuinely needed to reach the m^2/3 term. No large constants or heavy notation are present.

### Difficulty calibration

- Calibrator 1: **regional** (confidence 0.7), easiest route direct_computation, recommendation: do_not_select.
  - Decisive observation: With ab+bc+ca = -3, the squares a^2, b^2, c^2 are the roots of y^3 - 6y^2 + 9y - t, where t = (abc)^2. So q_n = a^{2n}+b^{2n}+c^{2n} obeys q_n = 6q_{n-1} - 9q_{n-2} + t q_{n-3}, starting from 3, 6, 18. Then q_3 = 54+3t gives 3t ∈ Z. The terms q_4 and q_5 add nothing new, but q_6 = 1458 + 648t + 3t^2 forces t ∈ Z. The cubic discriminant 27(4-t) ≥ 0 caps t ≤ 4.
  - Strongest objection: Essentially the whole problem is a mechanical Newton-identity computation plus a discriminant bound. The only 'difficulty' is that q_3 through q_5 give just 3t ∈ Z and one must compute q_6. That is a hidden trap rather than an idea. Sufficiency is immediate from integer coefficients. There is no genuine insight, so the problem sits below a national final.
- Calibrator 2: **regional** (confidence 0.72), easiest route direct_computation, recommendation: do_not_select.
  - Decisive observation: Since ab+bc+ca=-3, the squares a^2, b^2, c^2 are the roots of X^3-6X^2+9X-t with t=(abc)^2. So q_n=a^{2n}+b^{2n}+c^{2n} obeys an integer-coefficient recurrence apart from t. q_3=54+3t forces 3t to be an integer, and q_6=1458+216m+m^2/3 with m=3t forces t to be an integer. The cubic discriminant 27(4-t)>=0 then caps t at 4. Beyond setting up the recurrence there is no real idea; it is a routine Vieta/Newton computation.
  - Strongest objection: The problem is pure mechanical computation: Vieta, Newton's recurrence, four terms, then the discriminant. There is no decisive insight. The only 'difficulty' is the trap that q_6 is needed rather than q_3, which is a hidden edge case rather than an idea. It is too routine for a national final.

## Reopening

This attempt is unresolved. `forge reopen c-7a690a81a0` restarts it at stage `prior_art`.

## What the setter was trying

Question: Real numbers a, b, c satisfy a+b+c=0 and a^2+b^2+c^2=6. Suppose a^{2k}+b^{2k}+c^{2k} is an integer for every positive integer k, with no condition on odd powers. Which values can abc take? My working conjecture: abc^2 must be an integer in {0,1,2,3,4}, so abc ∈ {0, ±1, ±√2, ±√3, ±2}. That is nine values, several of them irrational.

Tempting claim: Since p3 = 3abc is no longer constrained, a solver might expect either that abc must still be an integer (using p6 = 54+3(abc)^2 carelessly), or that 3(abc)^2 ∈ Z is enough. The first claim misses abc = ±√2, ±√3. The second would allow abc^2 = 1/3, 2/3 and so on, which should fail at p12.
