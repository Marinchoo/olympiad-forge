# Motivation for c-0cdecde438

## Seed

- Idea card `k-be51b1c1ad` (strict integer inequality gives a unit gap), mined from Fixture Olympiad 2001 Problem 1 (official; fixture://olympiad/2001/1).
  - Move: For integers, the strict inequality $a<b$ upgrades to $b\ge a+1$. Substituting the extreme case $b=a+1$ turns $\frac{a}{a+b}$ into the one-variable expression $\frac{a}{2a+1}$, which increases with $a$, so the size bound $a\le M$ finishes with the sharp constant $\frac{M}{2M+1}$.
  - It works because: Both quantities are integers, the hypothesis relating them is the strict inequality $a<b$, and one of them is bounded above by a parameter $M$.
  - It fails when: If $a,b$ are only real numbers, or the inequality is the weak $a\le b$, the unit gap disappears and the bound degenerates to $1/2$; without a size constraint on $a$ the bound cannot improve on $1/2$ either.

## What was inherited

The unit gap between integers together with a size constraint, and the question of when the bound is attained.

## What changed mathematically

The gap is applied to the derived integer $b^2-ac$ rather than to a given strict inequality, the excluded case (geometric progressions) is exactly where that integer vanishes, and uniqueness requires ruling out $b^2-ac=-1$.

## Development history

_Recorded during the workshop session, before review. Experiment output is quoted as produced._

Question asked: The unit gap says a nonzero integer has absolute value at least 1. For integers $a<b<c\le N$, how close can the consecutive ratios $b/a$ and $c/b$ be? Their difference is $(b^2-ac)/(ab)$, an integer over a bounded denominator.

Tempting claim at the outset: For every $N\ge 3$ the minimum of $|b/a-c/b|$ over $1\le a<b<c\le N$ is positive and is attained at the three largest numbers $(N-2,N-1,N)$.

Session notes:

- Chose to apply the unit gap to the integer b^2 - ac instead of to a difference of two given integers.
- Planned an exhaustive search for small N to see whether the three largest numbers are extremal.
- Experiment 0: the minimum is 0 for every N >= 4, because geometric progressions such as (1, 2, 4) fit.
- The question is degenerate as posed; excluding geometric progressions (b^2 != ac) is the natural repair, since that is exactly when the integer b^2 - ac is nonzero.
- Experiment 1: over non-geometric triples the minimum equals 1/((N-1)(N-2)) for every N from 3 to 14, with (N-2, N-1, N) the only minimiser.
- The proof is the unit gap on b^2 - ac plus the size bound ab <= (N-1)(N-2); uniqueness needs the second sign case to be excluded.

Experiments run:

0. Minimum of |b/a - c/b| over all triples 1 <= a < b < c <= N for N = 3..12, with a minimiser. (completed)

   ```
   N  min |b/a - c/b| over 1<=a<b<c<=N   a minimiser
   3 1/2 (1, 2, 3)
   4 0 (1, 2, 4)
   5 0 (1, 2, 4)
   6 0 (1, 2, 4)
   7 0 (1, 2, 4)
   8 0 (1, 2, 4)
   9 0 (1, 2, 4)
   10 0 (1, 2, 4)
   11 0 (1, 2, 4)
   12 0 (1, 2, 4)
   ```

1. Minimum over triples that are not geometric progressions (b^2 != ac), N = 3..14, compared with 1/((N-1)(N-2)), with all minimisers. (completed)

   ```
   N  min over non-geometric triples  1/((N-1)(N-2))  all minimisers
   3 1/2 1/2 [(1, 2, 3)]
   4 1/6 1/6 [(2, 3, 4)]
   5 1/12 1/12 [(3, 4, 5)]
   6 1/20 1/20 [(4, 5, 6)]
   7 1/30 1/30 [(5, 6, 7)]
   8 1/42 1/42 [(6, 7, 8)]
   9 1/56 1/56 [(7, 8, 9)]
   10 1/72 1/72 [(8, 9, 10)]
   11 1/90 1/90 [(9, 10, 11)]
   12 1/110 1/110 [(10, 11, 12)]
   13 1/132 1/132 [(11, 12, 13)]
   ```

Conjectures that failed along the way:

- For every $N\ge 3$ the minimum of $|b/a-c/b|$ over $1\le a<b<c\le N$ is positive and attained at $(N-2,N-1,N)$. (refuted by experiment 0: N = 4: the triple (1, 2, 4) gives 0)

## From the statement to the decisive move

_Retrospective explanation written by reviewers after the problem existed. It is not a record of how the problem was found._

Decisive observation: The difference of the two ratios is $(b^2-ac)/(ab)$ with a nonzero integer numerator, so it is at least $1/(ab)$.

Reviewer 1 on how a contestant could find it: Subtracting two fractions invites a common denominator; once the numerator b^2 - ac is on the page, the hypothesis b^2 != ac reads as 'this integer is not zero', which is the whole bound.

Reviewer 1's strongest objection to selection: The main bound is a one-line observation and the uniqueness is routine, so it may be too light even for a regional paper.

Reviewer 2 on how a contestant could find it: The exclusion of geometric progressions points straight at b^2 - ac. A contestant who asks why that case is excluded will write the difference as (b^2 - ac)/(ab) and see the bound.

Reviewer 2's strongest objection to selection: It is a direct instance of the fact that distinct fractions differ by at least the reciprocal of the product of their denominators.
