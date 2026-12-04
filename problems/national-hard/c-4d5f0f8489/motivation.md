# Motivation for c-4d5f0f8489

## Seed

- Idea card `k-46129a0c87` (vanishing odd power sums iff vanishing odd elementary symmetric functions), mined from Putnam 2022 A6 (compiled; https://kskedlaya.org/putnam-archive/2022.tex).
  - Move: Turn the signed alternating sums into ordinary power sums of one multiset. Use the multiset {x_1, -x_2, x_3, -x_4, ..., x_{2n-1}, -x_{2n}, 1}, i.e. p(x)=∏(x-x_{2i-1})(x+x_{2i})·(x+1). The interval-length conditions for k=1..m are then exactly s_{2k-1}=0, where s_j are the power sums of the roots of p. Newton's identities give (2k-1)e_{2k-1} as a combination of products s_j·e_{2k-1-j}. In each product one of j and 2k-1-j is odd. So by induction the odd power sums s_1,...,s_{2m-1} vanish if and only if the odd elementary symmetric functions e_1,...,e_{2m-1} vanish. If the polynomial has degree 2n+1, then e_1=e_3=...=e_{2n-1}=0 says p(x) = x q(x^2) + const. Having all odd e's vanish up to e_{2n+1} makes p an odd polynomial, so its roots are symmetric about 0.
  - It works because: Each interval's length in odd-power form is x_{2i}^{2k-1} - x_{2i-1}^{2k-1}, and a fixed total of 1 equals 1^{2k-1} - (-1)^{2k-1} halved... more precisely the condition sum(x_{2i}^{odd} - x_{2i-1}^{odd}) = 1 can be absorbed by adding a root at -1, since (-1)^{odd} = -1. Odd powers satisfy (-y)^{2k-1} = -y^{2k-1}, so signs can be moved onto the points themselves.
  - It fails when: The move depends on odd exponents, so that the sign of a point can be flipped into the root. With even exponents the alternating signs cannot be absorbed into roots. It also relies on consecutive odd indices 1,3,...,2m-1 all vanishing; the Newton induction needs every lower odd sum. If the target sum is not of the form c^{odd} - (-c)^{odd}, the extra root trick breaks.
- Idea card `k-2fefd95e8e` (all principal minors nonzero mod 2 iff the adjacency digraph is acyclic), mined from Putnam 2021 B5 (compiled; https://kskedlaya.org/putnam-archive/2021.tex).
  - Move: Characterise the hypothesis structurally. A 0/1 matrix over F_2 has all principal minors equal to 1 if and only if some simultaneous permutation of rows and columns makes it upper unitriangular. Equivalently, its diagonal is all 1s and the directed graph with an edge i→j whenever a_ij=1 (i≠j) is acyclic. The forward direction goes as follows. Take a shortest directed cycle i_1,…,i_m. By minimality, the principal submatrix on its vertices is exactly I + (cyclic shift). Every row of this submatrix has exactly two 1s, so the row sums vanish mod 2 and the submatrix is singular. Once the graph is known to be acyclic, a topological order gives the triangular form. That form is closed under products and powers, so the property passes to A^k.
  - It works because: The hypothesis is about every principal submatrix over F_2. A condition on all principal minors is invariant under simultaneous permutation of rows and columns, and it is inherited by every principal submatrix.
  - It fails when: The argument relies on the field being F_2, where a row with two 1s sums to 0. Over other fields, or for conditions like 'all principal minors nonzero mod p' with p odd, the cycle submatrix I+C need not be singular. For example, det(I+C) for an m-cycle is 1-(-1)^m, which is nonzero for odd m. The characterisation and the power-closure conclusion then fail.

## What was inherited

From card k-46129a0c87: merging two families into one multiset (adding the second as a 'signed' part) so that a comparison condition becomes vanishing of the power sums of one polynomial, and the special role of odd indices in characteristic 2. From card k-2fefd95e8e: working with digraphs over F_2, where principal minors and traces correspond to cycle covers and closed walks.

## What changed mathematically

The question becomes how many parity checks determine all closed-walk parities of a pair of digraphs. The answer 2n-1 exceeds the n that suffices over the integers, because Newton's identities lose the even-indexed information mod 2. The new content is the sharp pair (an odd cycle against a cycle with one chord creating an (n-1)-cycle), verified by elementary walk counting. Neither card has an extremal construction of this kind.

## How the ideas interact

In Part 1, translating walks into traces (card 2's link between digraphs and matrices) is what makes card 1's idea applicable: replacing the two point sets by one combined multiset of 2n eigenvalues, here the roots of f·g. Cayley–Hamilton for F=fg then yields a single recurrence for w_k(G)-w_k(H). Without the trace translation, the walk counts of two unrelated graphs share no common recurrence. Without combining the two spectra, each sequence separately only has its own order-n recurrence, which says nothing about their difference.

## Development history

_Recorded during the workshop session, before review. Experiment output is quoted as produced._

Question asked: Combine the two cards through the facts that tr(A^k) is the k-th power sum of the eigenvalues and the sum of k×k principal minors is e_k. Over F_2, (2k-1) is invertible, so the odd-index Newton identities still work. Does this give a clean parity statement for digraphs? For example: 'the number of closed walks of every odd length is even' iff 'for every odd k, the number of vertex-disjoint cycle collections covering exactly k vertices is even'. How many odd lengths must one check? Separately: what do the digraphs look like in which only the ODD-order principal minors are odd, the odd-order analogue of the very-odd / acyclic card?

Tempting claim at the outset: For a digraph on n vertices (loops allowed), the following hold. If the number of closed walks of length k is even for k=1,3,...,2⌈n/2⌉-1, it is even for all k. Fewer conditions do not suffice. Also, 'all odd-order principal minors odd' forces the same acyclic structure as 'all principal minors odd'.

Session notes:

- Chosen combination: card 1's odd-index Newton induction, run over F_2 where 2k-1 is invertible. Card 2's link between principal minors and digraph structure turns e_k mod 2 into counts of cycle covers and tr(A^k) into counts of closed walks.
- Observed while planning: tr(B^2)=tr(B)^2 over F_2, so even-length closed-walk parities follow from shorter ones. The statement 'odd traces even implies all traces even' is therefore trivial and is not the problem. The content must lie in the odd-k threshold or in the cycle-cover reformulation.
- Added the odd-order-only principal-minor condition (C4) as a separate possibly-new question beside card 2's acyclicity characterisation. Its n<=4 counts will be compared against the DAG numbers 1,3,25,543.
- Added a mod-3 experiment to see whether the char-p Frobenius phenomenon (char poly becoming x^r times a p-th power) generalises. If it does, that might be the more surprising statement.
- Proven so far, to be checked computationally: (i) mod p, if p | tr(A^k) for every k<=n with p∤k, then p | tr(A^k) for all k. The proof is a Newton induction that skips multiples of p, followed by Cayley–Hamilton (or the log-derivative f'≡0). Sharpness comes from the directed L-cycle, where L is the largest integer <=n coprime to p.
- New idea from card 1's 'add a root at 1' trick. With target 'all closed-walk counts odd', the threshold should be n+1 when n is even, which exceeds the number of vertices. The n=2 Fibonacci digraph (loop at 1, edges 1<->2) has w_1 and w_2 odd and w_3=4 even.
- Two-digraph version: if A and A' have equal walk parities for k<=m, then A⊕A' has all even walk parities, so m=2n-1 suffices. Sharpness needs a splitting of a degree-2n polynomial over F_2. Testing whether 2n-1 is always attained.
- Classification idea: for which primes p does checking only odd k suffice? Conjecture: only p=2. The counterexample is the companion of x^p-x-1, whose root set is invariant under +1, so s_{2p-1} = -1 mod p. Also testing composite moduli such as 9 and 15.
- Core mechanism found: if every odd k is invertible modulo M, the odd-index Newton induction runs mod M. It does so mod 2^a (exp 5: M=4,8 never fail). It fails for every odd prime p because k=p is not invertible; the Artin–Schreier polynomial x^p-x-1 has s_1,...,s_p ≡ 0 but s_{2p-1} ≢ 0 (exp 5 output). The coprime-index analogue holds exactly for prime moduli: the characteristic polynomial becomes x^r h(x)^p mod p, which exp 3 confirms over F_3.
- Over F_2, subtraction is addition. So 'same parities for A and B' is the same as 'all parities zero for A⊕B'. Likewise 'all traces odd' is 'all traces of A⊕[1] even', the add-a-root trick of card 1. This explains the thresholds in exp 4: largest odd ≤ a+b, and largest odd ≤ n+1.
- Explicit sharp pair for the 2n-1 threshold (checked by hand for n=2,3): take H = the directed n-cycle plus the chord n→2, with char poly x^n+x+1 mod 2. Pair it with C_n (char poly x^n+1) when n is odd, or with C_{n-1} plus an isolated vertex (char poly x^n+x) when n is even. The product of the two characteristic polynomials is r(x^2)+x.
- Tournament data (exp 6) gave no clean statement beyond the trivial w_3 = 3·c_3, so it was dropped. Counts for odd-order principal-minor parity (1,4,34,634 and 1,4,50,1778) showed no visible structure, so they were dropped too.
- Sketches 2 and 7 are special or general cases of sketch 1's mechanism; the judges may merge them.
- Chosen from ideation session s-585bc848de as sketch K01, with pooled interest 7.67/10 from 3 judges.
- Exp 0 confirmed the mod-2 odd-index Newton equivalence on 920 random checks with 0 mismatches.
- Exp 2 refuted the side conjecture that 'all odd-order principal minors odd' forces the acyclic/unitriangular structure. That line was dropped.
- Exp 4 is the evidence for the selected sketch. For n<=8, over all pairs of monic degree-n polynomials mod 2 (all of them are characteristic polynomials of digraphs via companion matrices), the largest first index at which the parity sequences differ is exactly 2n-1.
- Write-up decisions. The upper bound does not need Newton identities. Cayley–Hamilton applied to the degree-2n product f·g gives an order-2n linear recurrence for d_k = w_k(G) - w_k(H), and d_0 = n - n = 0 is free. This argument works for any modulus, so the content specific to mod 2 lies entirely in sharpness.
- Committee objection (the sharpness construction is heavy). The pair is C_l plus isolated vertices, with l in {n-1,n} odd, against C_n plus the chord n->2. It can be verified by elementary closed-walk counting with no polynomials. For k<=2n-1 every closed walk of H decomposes into at most two returns to vertex n, so only k in {n-1,n,2n-2,2n-1} contribute, with counts n-1, n, n-1, 2n-1. n=1 and n=2 are handled separately.
- The disjoint-union / generating-function view of the sketch (sum of w_k t^k ≡ odd(D)/D mod 2 with D = det(I - tA)) is kept as the alternative solution. It also shows that the parities agree for all k iff the product of the characteristic polynomials is a square in F_2[x].
- Cheap routes tried. Brute force covers only small n. The upper bound is quick once one thinks of Cayley–Hamilton plus k=0. The real difficulty is believing that the answer exceeds n (over Z, n values suffice) and finding the sharp pair. I rate it national-easy.

Experiments run:

0. Sanity-check the mod-2 odd Newton equivalence on random 0/1 and integer matrices: the prefix tr(A^1),tr(A^3),...,tr(A^{2m-1}) all even iff e_1,e_3,...,e_{2m-1} all even. Count how often the hypothesis is non-trivially satisfied. (completed)

   ```
   checks 920 lhs true 330 mismatches 0
   ```

1. Exhaust digraphs over F_2 (loopless, and with loops) for n<=4. For each, find the first odd k with tr(A^k) odd. The histogram shows how many odd-length conditions are really needed before 'all odd traces even' is forced, and how many digraphs have all odd traces even. (completed)

   ```
   n 1 loops False firstOddK->count [(None, 1)]
   n 1 loops True firstOddK->count [(1, 1), (None, 1)]
   n 2 loops False firstOddK->count [(None, 4)]
   n 2 loops True firstOddK->count [(1, 8), (None, 8)]
   n 3 loops False firstOddK->count [(3, 14), (None, 50)]
   n 3 loops True firstOddK->count [(1, 256), (3, 80), (None, 176)]
   n 4 loops False firstOddK->count [(3, 1584), (None, 2512)]
   n 4 loops True firstOddK->count [(1, 32768), (3, 13824), (None, 18944)]
   ```

2. Compare principal-minor parity conditions over F_2 for n<=4: C1 = all odd-order principal minors even; C2 = all odd e_k even (equivalently all odd traces even); C4 = all odd-order principal minors odd; C5 = all principal minors odd (should be the DAG-with-unit-diagonal count 1,3,25,543). The point is to see whether C4 is strictly bigger than C5 and by how much. (completed)

   ```
   n 1 C1 oddMinorsEven 1 C2 oddSumsEven 1 C4 oddMinorsOdd 1 C5 allMinorsOdd 1
   n 2 C1 oddMinorsEven 4 C2 oddSumsEven 8 C4 oddMinorsOdd 4 C5 allMinorsOdd 3
   n 3 C1 oddMinorsEven 50 C2 oddSumsEven 176 C4 oddMinorsOdd 34 C5 allMinorsOdd 25
   n 4 C1 oddMinorsEven 1778 C2 oddSumsEven 18944 C4 oddMinorsOdd 634 C5 allMinorsOdd 543
   ```

3. Test the mod-p analogue. Over F_3, take matrices with tr(A^k)=0 for all k not divisible by 3, up to some bound. Tabulate their characteristic polynomials to see whether they are forced to be x^r·(cube), mirroring q(x^2)=q~(x)^2 in characteristic 2. This checks whether a mod-p statement is the more surprising one. (completed)

   ```
   n 2 count 9 charpolys (coeffs x^n..x^0): {(1, 0, 0): 9}
   n 3 count 2187 charpolys (coeffs x^n..x^0): {(1, 0, 0, 0): 729, (1, 0, 0, 2): 729, (1, 0, 0, 1): 729}
   ```

4. Over F_2, using Newton's identities on all monic polynomials of degree n (each is the characteristic polynomial of a 0/1 companion matrix, i.e. of a digraph). Three thresholds: (A) the largest first index where s_k is odd, given s not all even (expect the largest odd number <= n); (B) the largest first index where s_k is even, given s not all odd (expect n for odd n, n+1 for even n); (C) for pairs of polynomials with different parity sequences, the largest first index of difference (conjecture 2n-1, and a+b-1 for degrees a,b). (completed)

   ```
   n 1 maxFirstOddIdx(zero target) 1 maxFirstEvenIdx(one target) 1 example e for one-target [(0,)]
   n 2 maxFirstOddIdx(zero target) 1 maxFirstEvenIdx(one target) 3 example e for one-target [(1, 1)]
   n 3 maxFirstOddIdx(zero target) 3 maxFirstEvenIdx(one target) 3 example e for one-target [(1, 0, 1), (1, 1, 0)]
   n 4 maxFirstOddIdx(zero target) 3 maxFirstEvenIdx(one target) 5 example e for one-target [(1, 0, 0, 1), (1, 1, 1, 1)]
   n 5 maxFirstOddIdx(zero target) 5 maxFirstEvenIdx(one target) 5 example e for one-target [(1, 0, 0, 0, 1), (1, 0, 0, 1, 0)]
   n 6 maxFirstOddIdx(zero target) 5 maxFirstEvenIdx(one target) 7 example e for one-target [(1, 0, 0, 0, 0, 1), (1, 0, 0, 1, 1, 1)]
   n 7 maxFirstOddIdx(zero target) 7 maxFirstEvenIdx(one target) 7 example e for one-target [(1, 0, 0, 0, 0, 0, 1), (1, 0, 0, 0, 0, 1, 0)]
   n 8 maxFirstOddIdx(zero target) 7 maxFirstEvenIdx(one target) 9 example e for one-target [(1, 0, 0, 0, 0, 0, 0, 1), (1, 0, 0, 0, 0, 1, 1, 1)]
   n 9 maxFirstOddIdx(zero target) 9 maxFirstEvenIdx(one target) 9 example e for one-target [(1, 0, 0, 0, 0, 0, 0, 0, 1), (1, 0, 0, 0, 0, 0, 0, 1, 0)]
   n 10 maxFirstOddIdx(zero target) 9 maxFirstEvenIdx(one target) 11 example e for one-target [(1, 0, 0, 0, 0, 0, 0, 0, 0, 1), (1, 0, 0, 0, 0, 0, 0, 1, 1, 1)]
   pairs same degree n 1 max first diff 1
   pairs same degree n 2 max first diff 3
   ```

5. Mod M analogues. For each M and n, over all monic polynomials mod M of degree n: (odd version) does M | s_k for all odd k <= n force M | s_k for all odd k? (coprime version) the maximum first index with s_k nonzero mod M, to compare with the largest integer <= n coprime to p. Also check the Artin–Schreier counterexample x^p - x - 1 for odd p. (completed)

   ```
   M 3 n 1 oddVersionFailures 0 ex None maxFirstNonzero 1 coprimeVersionFailures 0
   M 3 n 2 oddVersionFailures 0 ex None maxFirstNonzero 2 coprimeVersionFailures 0
   M 3 n 3 oddVersionFailures 4 ex ((0, 1, 1), [5]) maxFirstNonzero 2 coprimeVersionFailures 0
   M 3 n 4 oddVersionFailures 16 ex ((0, 0, 1, 1), [7]) maxFirstNonzero 4 coprimeVersionFailures 0
   M 3 n 5 oddVersionFailures 12 ex ((0, 0, 1, 1, 0), [7]) maxFirstNonzero 5 coprimeVersionFailures 0
   M 3 n 6 oddVersionFailures 44 ex ((0, 0, 1, 1, 0, 0), [7]) maxFirstNonzero 5 coprimeVersionFailures 0
   M 3 n 7 oddVersionFailures 32 ex ((0, 0, 1, 1, 0, 1, 1), [13]) maxFirstNonzero 7 coprimeVersionFailures 0
   M 5 n 1 oddVersionFailures 0 ex None maxFirstNonzero 1 coprimeVersionFailures 0
   M 5 n 2 oddVersionFailures 0 ex None maxFirstNonzero 2 coprimeVersionFailures 0
   M 5 n 3 oddVersionFailures 0 ex None maxFirstNonzero 3 coprimeVersionFailures 0
   M 5 n 4 oddVersionFailures 0 ex None maxFirstNonzero 4 coprimeVersionFailures 0
   M 5 n 5 oddVersionFailures 96 ex ((0, 0, 0, 1, 1), [9]) maxFirstNonzero 4 coprimeVersionFailures 0
   ```

6. Tournaments: for n<=6, tabulate the parity sequence of closed-walk counts w_1..w_{2n+3} jointly with the parity of the number of cyclic triangles. The aim is to see whether the parity of all closed walks in a tournament is determined by a simple invariant. (completed)

   ```
   n 3
     c3 parity 0 seq 000000000 6
     c3 parity 1 seq 001001001 2
   n 4
     c3 parity 0 seq 00000000000 48
     c3 parity 1 seq 00100100100 16
   n 5
     c3 parity 0 seq 0000000000000 480
     c3 parity 0 seq 0000100001000 120
     c3 parity 0 seq 0000100011001 40
     c3 parity 1 seq 0010010010010 120
     c3 parity 1 seq 0010011010111 24
   ```

Conjectures that failed along the way:

- For a 0/1 matrix over F_2, all odd-order principal minors being odd already forces all principal minors odd (the acyclic, permutation-unitriangular structure). (refuted by experiment 2: n 2: C4 oddMinorsOdd 4 vs C5 allMinorsOdd 3 (n 3: 34 vs 25; n 4: 634 vs 543))

## From the statement to the decisive move

_Retrospective explanation written by reviewers after the problem existed. It is not a record of how the problem was found._

Decisive observation: The difference $d_k=w_k(G)-w_k(H)$ obeys a linear recurrence of order $2n$, from Cayley–Hamilton for the product of the two characteristic polynomials, and $d_0=n-n=0$ comes for free. So only $2n-1$ further values are needed. Mod $2$ this is sharp: cycles of lengths $n$ and $n-1$ through a common vertex make the first discrepancy appear at $k=2n-1$, through the single primitive closed walk $\mathsf{BS}$.

Reviewer 1 on how a contestant could find it: First write w_k = tr A^k. Cayley–Hamilton gives each sequence its own recurrence of order n. To compare two graphs you need a recurrence both sequences satisfy, and the product polynomial is the natural choice. The free term d_0 = 0 then explains the answer 2n−1 rather than 2n. Small cases (n = 2) suggest that 2n−1 is sharp. A contestant then tries directed cycles against a cycle with one extra chord: n→1 together with n→2, giving return lengths n and n−1. Counting the walks by their position along the cycle gives the parities. Over Q, Newton's identities show that m = n would suffice, so a strong contestant will see that the mod-2 setting is exactly what blocks the division by k.

Reviewer 1's strongest objection to selection: The problem is linear algebra in olympiad dress, resting on Cayley–Hamilton, traces and characteristic polynomials. The sufficiency half is a few lines once the product-polynomial trick is known, and it works over Z with no use of mod 2. All the real difficulty, and all the role of mod 2, sits in the sharpness construction. That construction requires either the characteristic-2 power-series viewpoint or an inspired graph followed by fiddly walk counting with parity cases on n. Contestants without the linear algebra background are disadvantaged. Some may also wrongly conclude m = n by misapplying Newton's identities mod 2.

Reviewer 2 on how a contestant could find it: Translating closed walks into traces of A^k is standard. A contestant who knows Cayley–Hamilton will look for one linear recurrence satisfied by both trace sequences, and the product f·g is the obvious choice. The off-by-one to 2n−1 comes from noticing that the k = 0 term is automatically equal. For sharpness, small cases help. For n = 2, a loop versus the Fibonacci matrix first differs at k = 3. A natural generalisation is a long cycle versus the same cycle with one extra chord, whose returns have lengths n and n−1. The solver's alternative is over F_2: Frobenius gives P = F(t^2) + tO(t^2), and a Padé-style degree count (deg O + deg F ≤ n−1) yields both bounds at once and gives the extremal polynomials directly.

Reviewer 2's strongest objection to selection: The upper bound is a routine Cayley–Hamilton/recurrence argument, essentially textbook once traces appear. Its only twist is using d_0 = 0. All the real content is in the sharpness construction, which requires splitting n by parity and checking n = 2 separately. The problem also leans on linear algebra (characteristic polynomials, Cayley–Hamilton) that is not in the standard olympiad syllabus, which advantages contestants with university background.
