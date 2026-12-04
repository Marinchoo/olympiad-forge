# Why c-75f00a93d9 was not accepted

- **Outcome:** quarantined (unresolved, not a final rejection)
- **Reason category:** shelved by the owner
- **Stopped at stage:** shelve (stages run: develop, static, originality, verify, solve, shelve)
- **Type:** geometry, route exploration; idea family: hidden fixed point via reflection across the tangent line; form: angle sum equals a constant
- **Difficulty:** requested national-easy, setter's own rating national-easy, not calibrated
- **Cost of this attempt:** $1.46
- **Seed:** exploration of "two circles tangent to a common line and to each other, and a third object built from them"

## Deciding reasons

- shelved by the owner: set aside to save credits

## Gate by gate

- No gate was evaluated (the attempt ended before review).

## What the reviewers found

### Originality against the local corpus

Verdict: **no_close_match**. All five neighbours shown are unrelated Putnam problems in probability, analysis, number theory and lattices, so none bears on this configuration. The only familiar ingredient is the standard fact that angle ATB = 90° for tangent circles on a common tangent line. The decisive step still has to be found independently: the radical axis of ω1 and Γ passes through the midpoint of AC, which forces the circles (APC) and (BQC) to meet at the reflection of T in ℓ. I recall no specific contest problem with this configuration and conclusion, though I cannot rule out a geometry-olympiad relative.

- Recalled from memory, unverified (confidence 0.9): Standard lemma: for two externally tangent circles touching a line at A and B, with tangency point T, angle ATB = 90° (the common inner tangent bisects AB). Used only as Step 0 of the solution. It is a familiar ingredient, not the decisive idea.

### Proof verification

Verdict: **verified** (confidence 0.92). Every step of the proof checks. The radical-axis argument correctly places P on segment NT, and the similar triangles give the tangent-chord-type angle equalities. The concyclicity of A, P, C, T* (and of B, Q, C, T*) identifies D as the reflection T*. The final angle chase uses correctly justified orderings of points. I found no gaps.

- A repair pass was run (proof rewritten). - Removed the incomplete second solution (an inversion sketch with an ellipsis and unjustified angle transfers). It was not needed, and the alternative solution is now empty.
- Main proof unchanged in substance. Added brief justifications for three points:
  - $A\ne B$, and why the common tangent at $T$ is not parallel to $\ell$.
  - $\omega_1\ne\Gamma$.
  - $N\in(A,M)$, and $T^*\notin\ell$.
- Made explicit that $A,N,C,N',B$ lie in this order, and that the cyclic order $A,P,C,D$ gives the same-arc claim.
- Verifier's check script: 20000 cases, no counterexample

### Independent solver (statement only)

- Solved: True; route: known_trick; its band estimate: national-easy
- A directed-angle chase with the tangent–chord theorem gives ∡(DP,DQ) = ∡(TP,TQ) + 90° mod 180; the radical-axis fact that TP passes through the midpoint of AC then pins down the configuration so both angles are acute.

## Reopening

This attempt is unresolved. `forge reopen c-75f00a93d9` restarts it at stage `prior_art`.

## What the setter was trying

Question: Let circles ω1 and ω2 touch externally at T and touch a line ℓ, on the same side, at A and B. Take a third circle Γ through T that is tangent to ℓ at a variable point C. Let Γ meet ω1 again at P and ω2 again at Q, and let T* be the reflection of T in ℓ. Which concyclicities, collinearities and angle relations among P, Q, T*, C, A, B and M (the midpoint of AB) hold for every position of C? Is there an invariant angle at T* that a solver can only reach by finding one real idea?

Tempting claim: For every position of C, the angles satisfy ∠PTQ − ∠PT*Q = 90° (equivalently, the pull-back of the right angle P'O'Q' from the inverted picture). Possibly also T*C bisects ∠PT*Q, or P, Q, T* are concyclic with a fixed point such as M or S.
