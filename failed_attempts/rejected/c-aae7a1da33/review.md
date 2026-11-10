# Why c-aae7a1da33 was not accepted

- **Outcome:** rejected
- **Reason category:** already public online
- **Stopped at stage:** prior_art (stages run: develop, static, originality, verify, solve, prior_art)
- **Type:** algebra, route exploration; idea family: integer polynomial values at consecutive integers, forced root structure; form: find all n with exceptional small cases
- **Difficulty:** requested national-easy, setter's own rating national-easy, not calibrated
- **Cost of this attempt:** $1.82
- **Seed:** exploration of "polynomials with integer coefficients evaluated at consecutive integers"

## Deciding reasons

- originality: the problem is already public at https://prase.cz/kalva/short/soln/sh9710.html (IMO shortlist 1997/10 solution): Set N = k+2, shift x→x−1 and subtract the minimum value. 'Values in [0,k] at k+2 points' becomes 'spread ≤ N−2 at N points forces all values equal', which is th
- originality: the problem is already public at https://yufeizhao.com/olympiad/intpoly.pdf: The same ISL 1997 problem, reproduced as a training exercise in Zhao's MOP handout. It differs from the new problem only by the reparametrisation n = k+2, a shi
- originality: the problem is already public at https://artofproblemsolving.com/downloads/printable_post_collections/3948 (AoPS Community 1997 IMO Shortlist IMO Shortlist 1997): The report says the search snippet shows the same ISL 1997/10 statement, but the page was not fetched or read. The relation rests on the snippet and on the conf
- originality: the problem is already public at https://prase.cz/kalva/short/sh97.html (38th IMO 1997 shortlist): This is the Kalva index page listing the ISL 1997 problems. The report saw only a snippet with the same statement and did not fetch the page.
- originality: online search incomplete: 3 search(es) ran, at least 5 are required
- originality: online search judged inadequate: Only 3 distinct searches were executed, below the required minimum of 5. The AoPS collection and the Kalva index were not fetched. No AoPS discussion thread was checked, and later contests that may ha

## Gate by gate

- **correctness**: pass
  - note: proof verified line by line by a separate verifier; searches found no counterexample (a search is not a proof)
- **originality**: reject
  - the problem is already public at https://prase.cz/kalva/short/soln/sh9710.html (IMO shortlist 1997/10 solution): Set N = k+2, shift x→x−1 and subtract the minimum value. 'Values in [0,k] at k+2 points' becomes 'spread ≤ N−2 at N points forces all values equal', which is th
  - the problem is already public at https://yufeizhao.com/olympiad/intpoly.pdf: The same ISL 1997 problem, reproduced as a training exercise in Zhao's MOP handout. It differs from the new problem only by the reparametrisation n = k+2, a shi
  - the problem is already public at https://artofproblemsolving.com/downloads/printable_post_collections/3948 (AoPS Community 1997 IMO Shortlist IMO Shortlist 1997): The report says the search snippet shows the same ISL 1997/10 statement, but the page was not fetched or read. The relation rests on the snippet and on the conf
  - the problem is already public at https://prase.cz/kalva/short/sh97.html (38th IMO 1997 shortlist): This is the Kalva index page listing the ISL 1997 problems. The report saw only a snippet with the same statement and did not fetch the page.
  - online search incomplete: 3 search(es) ran, at least 5 are required
  - online search judged inadequate: Only 3 distinct searches were executed, below the required minimum of 5. The AoPS collection and the Kalva index were not fetched. No AoPS discussion thread was checked, and later contests that may ha
- **difficulty**: quarantine
  - difficulty has not been calibrated
- **editorial**: quarantine
  - ingredient and hypothesis ablation has not been run

## What the reviewers found

### Originality against the local corpus

Verdict: **no_close_match**. None of the shown neighbours, all Putnam problems with low similarity scores, shares content or technique with the new problem. The new problem uses standard integer-polynomial tools: a-b | P(a)-P(b) and factorisation over Z. These are combined with a specific crushing argument, (i-1)(n-i)|Q(i) ≤ n-2, and a second factorisation that forces Q(2)=Q(n-1)=0 through (n-4)!. The answer also has a classification feature, with n=3,4,5 failing. Folklore problems with this flavour exist, but I cannot recall a specific problem whose proof translates directly. The collection was empty, so there is no sibling.

- Recalled from memory, unverified (confidence 0.3): Generic olympiad exercises of the form: an integer-coefficient polynomial whose values at consecutive integers lie in a short range must be constant there (proved via a-b | P(a)-P(b) and factoring out integer roots); no specific source can be named with confidence. Same toolkit: the divisibility fact and repeated factorisation by monic linear factors. The specific threshold n-1 and the exceptional cases n=3,4,5 are not recalled from any particular source.

### Proof verification

Verdict: **verified** (confidence 0.96). Every step checks and the claimed answer {2}∪{n≥6} is correct. The counterexamples for n=3,4,5 are correct, and the divisibility/factorization argument for n≥6 is complete and rigorous.

- A repair pass was run (proof rewritten). Removed the second solution entirely. It was a non-rigorous sketch appealing to an unshown exhaustive search, and the first proof does not use it. In the first proof, no step was weakened. Small clarifications only: (b) now states explicitly how it iterates over several distinct integer roots, which Steps 1 and 3 use. The sign in Q(2) is written as (-1)^{n-4}. The integrality argument forcing Q(i)=0, S(2)=0 and S(n-1)=0 is spelled out. The remark about sharpness via P(x)=x was dropped as unnecessary.
- Verifier's check script: 240000 cases, no counterexample

### Independent solver (statement only)

- Solved: True; route: known_trick; its band estimate: national-easy
- Force P(1) = P(n) using (a−b) | P(a)−P(b), factor out (x−1)(x−n) over Z, then bound the values by sizes of products.

### Online prior-art search

Verdict: **already_public**; 3 distinct searches, 2 pages read; search judged inadequate. The new problem is ISL 1997 Problem 10 reparametrised: n = k+2, the points shifted, and the minimum value subtracted. The answer n≥6 (plus the trivial n=2) and the proof structure are the same, and the n=5 counterexample is identical after the shift. Kalva's solution page and Yufei Zhao's MOP handout were both read and both contain the problem. The search fell short of the 5-search minimum, but the match is decisive, so the problem is already public.

Gaps: Only 3 distinct searches were executed, below the required minimum of 5. The AoPS collection and the Kalva index were not fetched. No AoPS discussion thread was checked, and later contests that may have reused the problem were not searched. The match itself is nonetheless confirmed by two pages that were read.

- [IMO shortlist 1997/10 solution](https://prase.cz/kalva/short/soln/sh9710.html): **disguised_copy**, a proof would translate. Set N = k+2, shift x→x−1 and subtract the minimum value. 'Values in [0,k] at k+2 points' becomes 'spread ≤ N−2 at N points forces all values equal', which is the new problem. The answer k≥4 maps to N≥6, and the failures k=1,2,3 map to N=3,4,5. The only addition is N=2 (k=0), which is trivial. The proof on the page (divisibility gives p(0)=p(n+1), interior factor bound, second factorisation near the endpoints) is the same as the new solution. Its k=3 counterexample is the new n=5 example after the shift.
- [https://yufeizhao.com/olympiad/intpoly.pdf](https://yufeizhao.com/olympiad/intpoly.pdf): **disguised_copy**, a proof would translate. The same ISL 1997 problem, reproduced as a training exercise in Zhao's MOP handout. It differs from the new problem only by the reparametrisation n = k+2, a shift, and the trivial added case n=2. The page is in the retrieved list but has an empty title.
- [AoPS Community 1997 IMO Shortlist IMO Shortlist 1997](https://artofproblemsolving.com/downloads/printable_post_collections/3948): **disguised_copy**, a proof would translate. The report says the search snippet shows the same ISL 1997/10 statement, but the page was not fetched or read. The relation rests on the snippet and on the confirmed Kalva page.
- [38th IMO 1997 shortlist](https://prase.cz/kalva/short/sh97.html): **disguised_copy**, a proof would translate. This is the Kalva index page listing the ISL 1997 problems. The report saw only a snippet with the same statement and did not fetch the page.

Queries run:
- `polynomial integer coefficients P(1),...,P(n) max minus min at least n-1 not all equal`
- `integer polynomial values P(1),P(2),...,P(n) lie in interval of length n-2 then all equal olympiad`
- `IMO Shortlist 1997 "0 ≤ P(c) ≤ k" c = 0, 1, ..., k+1 P(0)=P(1)=...=P(k+1) solution k ≥ 4`

## What the setter was trying

Question: Let P be a polynomial with integer coefficients, and suppose the values P(1), P(2), ..., P(k) are not all equal. How small can their spread max P(i) − min P(i) be, as a function of k? What do the extremal value patterns look like? A symmetric version asks for the smallest possible max |P(i)| when the values are not all zero.

Tempting claim: If P(1),...,P(k) are not all equal, then max − min ≥ k−1, with P(x)=x optimal. A weaker tempting claim is that the pairwise rule alone settles the bound, giving about (k−1)/2.
