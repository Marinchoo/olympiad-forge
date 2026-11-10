# Why c-d7d689a2b2 was not accepted

- **Outcome:** quarantined (unresolved, not a final rejection)
- **Reason category:** proof not established
- **Stopped at stage:** verify (stages run: develop, static, verify)
- **Type:** algebra, route single_idea; idea family: counting matrix factors through divisibility matrices; form: evaluate a determinant with a parity/period-4 answer
- **Difficulty:** requested national-easy, setter's own rating national-easy, not calibrated
- **Cost of this attempt:** $0.24
- **Seed card** `k-eb5f375481` (clean rows to divisor indicators, then strike unique-1 pivots in paired order), mined from Putnam 2023 B6: https://kskedlaya.org/putnam-archive/2023.tex

## Deciding reasons

- correctness: proof step marked as error: Sanity check for n=3
- originality: originality has not been reviewed
- difficulty: difficulty has not been calibrated
- editorial: ingredient and hypothesis ablation has not been run

## Gate by gate

- **correctness**: quarantine
  - proof step marked as error: Sanity check for n=3
- **originality**: quarantine
  - originality has not been reviewed
- **difficulty**: quarantine
  - difficulty has not been calibrated
- **editorial**: quarantine
  - ingredient and hypothesis ablation has not been run

## What the reviewers found

### Proof verification

Verdict: **verified** (confidence 0.97). The factorization M = D J D^T is correct, D is unitriangular, and J is the permutation matrix of m↦n-m with floor((n-1)/2) transpositions. The answer (-1)^floor((n-1)/2) is therefore proven. The only flaw is a misstated n=3 example matrix, whose determinant is still correct.

- [error] Sanity check for n=3: The solution gives the matrix as [[1,1],[1,0]], but m_11=2, since (1,2) and (2,1) both solve a+b=3. The correct matrix is [[2,1],[1,0]]. Its determinant is still -1. The error is cosmetic and does not affect the proof.
- [minor issue] In the illustrative check for n=3 the matrix is misstated: the (1,1) entry should be 2, not 1. The determinant -1 is unaffected, and the main argument does not depend on this check.
- Verifier's check script: 29 cases, no counterexample

## Reopening

This attempt is unresolved. `forge reopen c-d7d689a2b2` restarts it at stage `originality`.

## What the setter was trying

Question: Let n ≥ 3 and let M_n be the (n−1)×(n−1) symmetric matrix whose (i,j) entry, for 1 ≤ i,j ≤ n−1, is the number of pairs of positive integers (a,b) with ai + bj = n. Is det M_n given by a closed formula, for example a sign times a small product depending on n? If so, can it be proved by noting that every row i > n/2 is exactly the divisor indicator [j | n−i], and then striking unique-1 pivots in the pairs (i, n−i)?

Tempting claim: det M_n = ±1 for all n, with sign (−1)^{⌊(n−1)/2⌋}. The guess is that the pair strikes each contribute −1 and the leftover core (around i = n/2) is unimodular.
