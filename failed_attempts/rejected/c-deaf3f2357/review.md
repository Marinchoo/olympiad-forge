# Why c-deaf3f2357 was not accepted

- **Outcome:** rejected
- **Reason category:** close variant of a known problem
- **Stopped at stage:** originality (stages run: develop, static, originality)
- **Type:** number_theory, route combination; idea family: digit-sum carries under multiplication; form: classify all n for each modulus q
- **Difficulty:** requested national-easy, setter's own rating national-easy, not calibrated
- **Cost of this attempt:** $0.63
- **Seed card** `k-41f6fe2b89` (shift by a power of the base to toggle exactly one carry), mined from IMO Shortlist 2022 A7: https://www.imo-official.org/problems/IMO2022SL.pdf
- **Seed card** `k-e73d6f5dfc` (maximal minors via linear relation of the extra column), mined from Putnam 2023 B6: https://kskedlaya.org/putnam-archive/2023.tex

## Deciding reasons

- originality: originality reviewer: close match with a known problem (originals only). Five of the six neighbours are unrelated, including Putnam 2023 B6, which the card also lists as a source but which shares nothing with the new problem. The only real relative is ISL 2022 A7, the idea
- originality: online prior-art search has not been run

## Gate by gate

- **correctness**: quarantine
  - proof has not been verified
- **originality**: reject
  - originality reviewer: close match with a known problem (originals only). Five of the six neighbours are unrelated, including Putnam 2023 B6, which the card also lists as a source but which shares nothing with the new problem. The only real relative is ISL 2022 A7, the idea
  - online prior-art search has not been run
  - note: possible relative recalled by the reviewer (unverified): IMO Shortlist 2022 A7 (parity of s(k) and s(P(k))) - Same core mechanism: block concatenation plus a single engineered carry giving a defect of 9. This is the source of the idea card.
- **difficulty**: quarantine
  - difficulty has not been calibrated
- **editorial**: quarantine
  - ingredient and hypothesis ablation has not been run

## What the reviewers found

### Originality against the local corpus

Verdict: **close_match**. Five of the six neighbours are unrelated, including Putnam 2023 B6, which the card also lists as a source but which shares nothing with the new problem. The only real relative is ISL 2022 A7, the idea-card source. The new problem keeps A7's decisive observation: concatenated blocks are additive in digit sum, and exactly one forced carry produces a defect of 9, so only q|9 can absorb it. It moves this from a polynomial with parity to a linear multiplier with a general modulus and a full classification. A7's proof does not translate literally. The overlap construction (choosing y so that my has top part t, then fixing mx mod 100 in three cases) and the three-term argument that one of x, y, k fails must be found anew. The key insight is nonetheless the same, so this is a close match rather than an original problem.

- IMO Shortlist 2022 A7 (https://www.imo-official.org/problems/IMO2022SL.pdf): **shares_technique**. ISL 2022 A7 asks about parity (q=2) of s(k) versus s(P(k)) for a monic polynomial of degree at least 2 with positive coefficients. The new problem replaces the polynomial with a fixed multiplier n, replaces parity with an arbitrary modulus q, and asks for a full classification. The decisive idea is the same: concatenated blocks make digit sums additive, and an engineered single carry costs exactly 9. In A7 the carry comes from a leading digit 9 meeting a block ending in 01. Here it must come from the overlap of mx with the top part t of my. So the new problem is neither A7 again nor a special case; it is a variant built on A7's mechanism. A7's proof does not translate directly: it relies on the polynomial's two top terms and on comparing P(10^α X) with P(10^{α-1} X), and it cannot be specialised to degree 1.
- Recalled from memory, unverified (confidence 0.9): IMO Shortlist 2022 A7 (parity of s(k) and s(P(k))). Same core mechanism: block concatenation plus a single engineered carry giving a defect of 9. This is the source of the idea card.
- Recalled from memory, unverified (confidence 0.4): Folklore exercise: find all n with s(nk)=s(k) for all k (answer: powers of 10). The equality version. It is weaker because it only needs a single counterexample k, not control modulo q.

## What the setter was trying

Question: For which positive integers n is the parity of the decimal digit sum preserved under multiplication by n, that is, s(nk) ≡ s(k) (mod 2) for every positive integer k? The conjectured answer is exactly the powers of 10. The proof would combine two ideas. First, the carry lemma s(A+B) = s(A) + s(B) − 9·(#carries); since 9 is odd, each carry flips parity. Second, a construction that fixes nk exactly, for instance a multiple of the form 10^j − 1, or a factor 2^a·5^b completed to a power of 10, together with sliding a block by one decimal place so that exactly one carry is toggled.

Tempting claim: Only powers of 10 preserve digit-sum parity, and a small universal witness such as k ≤ 20 or k ∈ {2, 5, 11, ...} always exists. If tiny k always suffice, the problem is regional-level brute force. If the minimal witnesses are large or irregular, a genuine construction is needed.
