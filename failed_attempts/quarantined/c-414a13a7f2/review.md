# Why c-414a13a7f2 was not accepted

- **Outcome:** quarantined (unresolved, not a final rejection)
- **Reason category:** shelved by the owner
- **Stopped at stage:** shelve (stages run: shelve)
- **Type:** algebra, route combination
- **Difficulty:** requested national-easy, not calibrated
- **Cost of this attempt:** $0.00
- **Seed card** `k-46129a0c87` (vanishing odd power sums iff vanishing odd elementary symmetric functions), mined from Putnam 2022 A6: https://kskedlaya.org/putnam-archive/2022.tex
- **Seed card** `k-2fefd95e8e` (all principal minors nonzero mod 2 iff the adjacency digraph is acyclic), mined from Putnam 2021 B5: https://kskedlaya.org/putnam-archive/2021.tex

## Deciding reasons

- shelved by the owner: same problem as K01 (c-4d5f0f8489): closed walks of length k in a digraph are counted by tr(A^k)

## Gate by gate

- No gate was evaluated (the attempt ended before review).

## What the reviewers found

No review stage was reached.

## Reopening

This attempt is unresolved. `forge reopen c-414a13a7f2` restarts it at stage `develop`.

## What the setter was trying

Question: Combine the two cards through the facts that tr(A^k) is the k-th power sum of the eigenvalues and the sum of k×k principal minors is e_k. Over F_2, (2k-1) is invertible, so the odd-index Newton identities still work. Does this give a clean parity statement for digraphs? For example: 'the number of closed walks of every odd length is even' iff 'for every odd k, the number of vertex-disjoint cycle collections covering exactly k vertices is even'. How many odd lengths must one check? Separately: what do the digraphs look like in which only the ODD-order principal minors are odd, the odd-order analogue of the very-odd / acyclic card?

Tempting claim: For a digraph on n vertices (loops allowed), the following hold. If the number of closed walks of length k is even for k=1,3,...,2⌈n/2⌉-1, it is even for all k. Fewer conditions do not suffice. Also, 'all odd-order principal minors odd' forces the same acyclic structure as 'all principal minors odd'.
