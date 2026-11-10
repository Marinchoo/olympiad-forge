# Why c-943eff16c8 was not accepted

- **Outcome:** rejected
- **Reason category:** copy of a problem in the local corpus
- **Stopped at stage:** originality (stages run: develop, static, verify, solve, originality)
- **Type:** algebra, route single_idea; idea family: divisibility Gram matrix with one extra column; form: evaluate an arithmetic determinant
- **Difficulty:** requested national-easy, setter's own rating national-easy, not calibrated
- **Cost of this attempt:** $0.44
- **Seed card** `k-5e69df1853` (counting matrix as product through intermediate split, then Cauchy–Binet), mined from Putnam 2023 B6: https://kskedlaya.org/putnam-archive/2023.tex

## Deciding reasons

- originality: a solver who knows p-0a50a89a7093 could translate its proof: B6 has entries s(i,j), the number of representations ai+bj=n. It factors as A·B, where A is the n×(n+1) divisibility matrix on columns 0..n and B is its column-
- originality: originality reviewer: disguised copy. The decisive mechanism of the new problem is the second official solution of Putnam 2023 B6, which is in the searched corpus. B6 writes the arithmetic matrix as a product of n×(n+1) divisibility matri
- originality: independent solver recognised the problem: Resembles classical Smith-determinant / Putnam-style lcm-floor determinant problems; exact source not identified.
- originality: online prior-art search has not been run

## Gate by gate

- **correctness**: pass
  - note: proof verified line by line by a separate verifier; searches found no counterexample (a search is not a proof)
- **originality**: reject
  - a solver who knows p-0a50a89a7093 could translate its proof: B6 has entries s(i,j), the number of representations ai+bj=n. It factors as A·B, where A is the n×(n+1) divisibility matrix on columns 0..n and B is its column-
  - originality reviewer: disguised copy. The decisive mechanism of the new problem is the second official solution of Putnam 2023 B6, which is in the searched corpus. B6 writes the arithmetic matrix as a product of n×(n+1) divisibility matri
  - independent solver recognised the problem: Resembles classical Smith-determinant / Putnam-style lcm-floor determinant problems; exact source not identified.
  - online prior-art search has not been run
  - note: possible relative recalled by the reviewer (unverified): Smith's determinant (H. J. S. Smith, 1875–76): det[gcd(i,j)] = ∏φ(k), proved by factoring the gcd matrix through the divisibility matrix - Same factorization-through-divisibility-matrix technique for arithmetic matrices
  - note: possible relative recalled by the reviewer (unverified): Folklore exercise: the n×n matrix [floor(n/lcm(i,j))] equals AA^T with A unitriangular, hence has determinant 1 - The n-column special case; the new problem adds one extra column
- **difficulty**: quarantine
  - difficulty has not been calibrated
- **editorial**: quarantine
  - ingredient and hypothesis ablation has not been run

## What the reviewers found

### Originality against the local corpus

Verdict: **disguised_copy**. The decisive mechanism of the new problem is the second official solution of Putnam 2023 B6, which is in the searched corpus. B6 writes the arithmetic matrix as a product of n×(n+1) divisibility matrices with a unitriangular square part. It then applies Cauchy–Binet to the n+1 maximal minors and computes the extra column's coefficients by Möbius inversion. A solver who knows that solution only needs to see the (standard) fact that floor(N/lcm) counts common multiples, giving M=AA^T. After that the proof translates directly, with an easier calculation: 1+Σμ(N/k)^2 = 2^{ω(N)}. The other neighbours are unrelated. The collection is empty, so there is no sibling.

- Putnam 2023 B6 (https://kskedlaya.org/putnam-archive/2023.tex): **disguised_copy**, a proof would translate. B6 has entries s(i,j), the number of representations ai+bj=n. It factors as A·B, where A is the n×(n+1) divisibility matrix on columns 0..n and B is its column-reversal. The new problem has entries floor((n+1)/lcm(i,j)), the number of common multiples up to N. It factors as A·A^T, with A the n×(n+1) divisibility matrix on columns 1..N. In both, the square part is unitriangular. In both, the single extra column is written in terms of the others by Möbius inversion, and Cauchy–Binet over the n+1 maximal minors gives the answer. The new problem's version is a symmetric sum of squares, 1+|x|^2, rather than the cross sum ΣC_kC_{n-k}. The extra column is v_N here instead of v_0 (all ones), so x_k=-μ(N/k) for k|N.
- Recalled from memory, unverified (confidence 0.85): Smith's determinant (H. J. S. Smith, 1875–76): det[gcd(i,j)] = ∏φ(k), proved by factoring the gcd matrix through the divisibility matrix. Same factorization-through-divisibility-matrix technique for arithmetic matrices
- Recalled from memory, unverified (confidence 0.4): Folklore exercise: the n×n matrix [floor(n/lcm(i,j))] equals AA^T with A unitriangular, hence has determinant 1. The n-column special case; the new problem adds one extra column

### Proof verification

Verdict: **verified** (confidence 0.97). Every step of both proofs checks. Writing M = A_0(I + x x^T)A_0^T reduces the determinant to 1 + |x|^2. The Möbius solution of A_0 x = v is correct, and counting squarefree divisors of N greater than 1 gives 2^{ω(n+1)}. The Cauchy–Binet route reaches the same result. Small cases (n=1, 2) agree by hand, and the script checks n up to 80.

- Verifier's check script: 80 cases, no counterexample

### Independent solver (statement only)

- Solved: True; route: known_trick; its band estimate: national-hard
- Write $M=AA^T$ with $A$ the divisibility incidence matrix on $\{1,\dots,n\}\times\{1,\dots,n+1\}$, apply Cauchy–Binet, and evaluate the maximal minors by Cramer's rule and Möbius inversion.
- Recognised: Resembles classical Smith-determinant / Putnam-style lcm-floor determinant problems; exact source not identified.

## What the setter was trying

Question: For positive integers n and m ≥ n, let M(n,m) be the n×n matrix whose (i,j) entry is the number of integers k with 1 ≤ k ≤ m divisible by both i and j, i.e. ⌊m/lcm(i,j)⌋. When m = n we have M = A·Aᵀ with A_{ik} = [i|k] unitriangular, so det = 1. What is det M(n, n+1)? More generally, is there a clean formula for det M(n,m) when m is slightly larger than n? Heuristic: write M = A·Aᵀ, where A is now n×(n+1). Cauchy–Binet, or the matrix determinant lemma applied to M = A₀A₀ᵀ + vvᵀ, together with Möbius inversion over multiples, predicts det M(n,n+1) = 1 + Σ_{c | n+1, c ≤ n} μ((n+1)/c)² = 2^{ω(n+1)}.

Tempting claim: det of [⌊(n+1)/lcm(i,j)⌋]_{i,j=1..n} equals 2^{ω(n+1)}, where ω is the number of distinct prime factors. A possible further hope is that det M(n,m) stays small and is arithmetic for m = n+2, n+3.
