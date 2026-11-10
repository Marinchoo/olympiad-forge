# Why c-4db7f1e9d7 was not accepted

- **Outcome:** rejected
- **Reason category:** copy of a problem in the local corpus
- **Stopped at stage:** originality (stages run: develop, static, verify, solve, originality)
- **Type:** algebra, route single_idea; idea family: divisibility matrix factorization with one extra column; form: evaluate a determinant with floor/lcm entries
- **Difficulty:** requested national-easy, setter's own rating national-easy, not calibrated
- **Cost of this attempt:** $0.33
- **Seed card** `k-5e69df1853` (counting matrix as product through intermediate split, then Cauchy–Binet), mined from Putnam 2023 B6: https://kskedlaya.org/putnam-archive/2023.tex

## Deciding reasons

- originality: a solver who knows p-0a50a89a7093 could translate its proof: Putnam 2023 B6's second solution writes S=AB. Here A is the n×(n+1) divisibility matrix (A_ik=[i|k]) and B^T is A with its columns reversed. It then applies Cau
- originality: originality reviewer: disguised copy. The new problem's decisive observation and solution reproduce the second official solution of Putnam 2023 B6, which is in the searched corpus. That solution factors the matrix through the n×(n+1) divi
- originality: reviewer recalls a known problem whose proof translates: Putnam 2023 B6 (determinant of s(i,j) matrix; second official solution via Cauchy–Binet and Möbius inversion)
- originality: independent solver recognised the problem: Resembles a known olympiad/Putnam-style problem (floor of $n/\operatorname{lcm}$ determinant); close relative of Smith's determinant.
- originality: online prior-art search has not been run

## Gate by gate

- **correctness**: pass
  - note: proof verified line by line by a separate verifier; searches found no counterexample (a search is not a proof)
- **originality**: reject
  - a solver who knows p-0a50a89a7093 could translate its proof: Putnam 2023 B6's second solution writes S=AB. Here A is the n×(n+1) divisibility matrix (A_ik=[i|k]) and B^T is A with its columns reversed. It then applies Cau
  - originality reviewer: disguised copy. The new problem's decisive observation and solution reproduce the second official solution of Putnam 2023 B6, which is in the searched corpus. That solution factors the matrix through the n×(n+1) divi
  - reviewer recalls a known problem whose proof translates: Putnam 2023 B6 (determinant of s(i,j) matrix; second official solution via Cauchy–Binet and Möbius inversion)
  - independent solver recognised the problem: Resembles a known olympiad/Putnam-style problem (floor of $n/\operatorname{lcm}$ determinant); close relative of Smith's determinant.
  - online prior-art search has not been run
  - note: possible relative recalled by the reviewer (unverified): H.J.S. Smith (1875), determinant of the GCD matrix det[gcd(i,j)] = ∏φ(k) - Classical factorisation of arithmetic matrices as A·D·A^T with the divisibility matrix A; shares the technique only
- **difficulty**: quarantine
  - difficulty has not been calibrated
- **editorial**: quarantine
  - ingredient and hypothesis ablation has not been run

## What the reviewers found

### Originality against the local corpus

Verdict: **disguised_copy**. The new problem's decisive observation and solution reproduce the second official solution of Putnam 2023 B6, which is in the searched corpus. That solution factors the matrix through the n×(n+1) divisibility matrix, applies Cauchy–Binet with a unitriangular n×n block plus one extra column, and computes the extra column's coefficients by Möbius inversion. Here only the second factor (A^T instead of the reversed copy B) and the extra column (index n+1 instead of 0) change, giving a sum of squares and a squarefree-divisor count. A solver who knows B6 can translate the proof directly. The other neighbours are unrelated.

- Putnam 2023 B6 (https://kskedlaya.org/putnam-archive/2023.tex): **disguised_copy**, a proof would translate. Putnam 2023 B6's second solution writes S=AB. Here A is the n×(n+1) divisibility matrix (A_ik=[i|k]) and B^T is A with its columns reversed. It then applies Cauchy–Binet, notes that the square block is unipotent with determinant 1, and expresses the single extra column in that basis by Möbius inversion. The minors become ± the coefficients, and det is a sum of their products. The new problem uses the same divisibility matrix, with columns 1..n+1 instead of 0..n, and the symmetric product AA^T. The entry floor((n+1)/lcm(i,j)) plays the role of the count s(i,j). The Cauchy–Binet sum becomes a sum of squares, and the extra column v=[i|n+1] is expanded by Möbius inversion. The coefficients are -μ((n+1)/k) instead of the Mertens-type sums C_k. The final count is the number of squarefree divisors instead of a Mertens telescoping.
- Recalled from memory, unverified (confidence 0.95): Putnam 2023 B6 (determinant of s(i,j) matrix; second official solution via Cauchy–Binet and Möbius inversion). Same factorisation through the n×(n+1) divisibility matrix, same Cauchy–Binet with one extra column, same Möbius inversion
- Recalled from memory, unverified (confidence 0.8): H.J.S. Smith (1875), determinant of the GCD matrix det[gcd(i,j)] = ∏φ(k). Classical factorisation of arithmetic matrices as A·D·A^T with the divisibility matrix A; shares the technique only

### Proof verification

Verdict: **verified** (confidence 0.97). Both proofs are correct. The factorization M = AA^T holds, the Cauchy–Binet/Cramer reduction is valid, the Möbius solution of A_0x = v checks in every equation, and counting the nonzero entries gives det M = 2^{ω(n+1)}. Hand checks for n = 1, 2, 3 agree with the formula.

- Verifier's check script: 40 cases, no counterexample

### Independent solver (statement only)

- Solved: True; route: known_trick; its band estimate: national-hard
- Write the floor as a count of multiples to factor $A=BB^T$ with $B$ of size $n\times(n+1)$, then apply Cauchy–Binet and Möbius inversion.
- Recognised: Resembles a known olympiad/Putnam-style problem (floor of $n/\operatorname{lcm}$ determinant); close relative of Smith's determinant.

## What the setter was trying

Question: For positive integers n and m ≥ n, let M(n,m) be the n×n matrix whose (i,j) entry is the number of integers k with 1 ≤ k ≤ m divisible by both i and j, i.e. ⌊m/lcm(i,j)⌋. When m = n we have M = A·Aᵀ with A_{ik} = [i|k] unitriangular, so det = 1. What is det M(n, n+1)? More generally, is there a clean formula for det M(n,m) when m is slightly larger than n? Heuristic: write M = A·Aᵀ, where A is now n×(n+1). Cauchy–Binet, or the matrix determinant lemma applied to M = A₀A₀ᵀ + vvᵀ, together with Möbius inversion over multiples, predicts det M(n,n+1) = 1 + Σ_{c | n+1, c ≤ n} μ((n+1)/c)² = 2^{ω(n+1)}.

Tempting claim: det of [⌊(n+1)/lcm(i,j)⌋]_{i,j=1..n} equals 2^{ω(n+1)}, where ω is the number of distinct prime factors. A possible further hope is that det M(n,m) stays small and is arithmetic for m = n+2, n+3.
