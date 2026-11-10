# Motivation for c-7472786f12

## Seed

- Idea card `k-3d56e37991` (square product forces a common squarefree-type cofactor), mined from Fixture Olympiad 2001 Problem 2 (official; fixture://olympiad/2001/2).
  - Move: Divide out $d=\gcd(a,b)$: the cofactors $a_1,b_1$ are coprime and their product is a perfect square, so each cofactor is a perfect square, which gives the parametrisation $a=dx^2$, $b=dy^2$ with positive integers $d,x,y$.
  - It works because: A product of two positive integers is a perfect square, which constrains the prime exponents of the two factors jointly but says nothing about either factor alone.
  - It fails when: If the product is only a square up to a bounded factor, or if three or more integers have square product, the coprime cofactors need not be squares and no two-parameter form exists; for rational $a,b$ the gcd step is unavailable.
- Idea card `k-be51b1c1ad` (strict integer inequality gives a unit gap), mined from Fixture Olympiad 2001 Problem 1 (official; fixture://olympiad/2001/1).
  - Move: For integers, the strict inequality $a<b$ upgrades to $b\ge a+1$. Substituting the extreme case $b=a+1$ turns $\frac{a}{a+b}$ into the one-variable expression $\frac{a}{2a+1}$, which increases with $a$, so the size bound $a\le M$ finishes with the sharp constant $\frac{M}{2M+1}$.
  - It works because: Both quantities are integers, the hypothesis relating them is the strict inequality $a<b$, and one of them is bounded above by a parameter $M$.
  - It fails when: If $a,b$ are only real numbers, or the inequality is the weak $a\le b$, the unit gap disappears and the bound degenerates to $1/2$; without a size constraint on $a$ the bound cannot improve on $1/2$ either.

## What was inherited

From the first card, the parametrisation of two integers with square product by a common factor and two integer parameters. From the second card, the step from a strict inequality between integers to a gap of at least one, and the habit of asking when the resulting bound is attained.

## What changed mathematically

The gap is measured between $k$-th roots instead of between the integers; the hypothesis is generalised from a square product to $a^{k-1}b$ being a $k$-th power (equivalently, $b/a$ is the $k$-th power of a rational number); and the size constraint of the unit-gap card is replaced by a classification of equality.

## How the ideas interact

The line 'Now $p$ and $q$ are integers with $p>q$, hence $p-q\ge 1$' is where the ideas meet. Applied directly to $a<b$, the unit gap gives only $b\ge a+1$, which bounds the difference of the $k$-th roots by something that tends to $0$ as $a$ grows. The parametrisation produces new integers $p,q$ whose gap of one is worth a full unit in $\sqrt[k]{b}-\sqrt[k]{a}$; without it the second idea has nothing useful to act on.

## Development history

_Recorded during the workshop session, before review. Experiment output is quoted as produced._

Question asked: If $a<b$ are positive integers whose product is a perfect square, how close together can they be? What is the smallest possible $b$ for a given $a$, and is there a clean sharp bound?

Tempting claim at the outset: If $a<b$ and $ab$ is a perfect square, then $b\ge 4a$ (the first examples $(1,4)$, $(2,8)$, $(3,12)$ all have $b=4a$).

Session notes:

- Chose to combine the square-product parametrisation with the unit gap between integers.
- Planned an enumeration of the smallest partner b for each a to test the tempting claim b >= 4a.
- Experiment 0 refutes b >= 4a: for a = 4 the smallest partner is b = 9.
- For square a the smallest partner is the next square (4 -> 9, 9 -> 16, 16 -> 25, 25 -> 36), which suggests comparing square roots instead of the numbers themselves.
- New guess: sqrt(b) - sqrt(a) >= 1 with equality for consecutive squares; a cube analogue is tested as well.
- Experiment 1 found no violation of sqrt(b) - sqrt(a) >= 1 among the 5998 pairs up to 3000, with equality exactly at consecutive squares.
- Experiment 2 showed the same behaviour for cubes when a^2*b is a perfect cube: the smallest gap between cube roots is 1, at consecutive cubes.
- Generalised to k-th powers with the hypothesis that a^(k-1)*b is a perfect k-th power; the proof is uniform in k.
- Dropped the size constraint of the unit-gap card: here the equality classification is the natural question.

Experiments run:

0. For each a up to 30, find the smallest b > a with ab a perfect square, and the ratio b/a. (completed)

   ```
   a  smallest b>a with ab square  b/a
   1 4 4.0
   2 8 4.0
   3 12 4.0
   4 9 2.25
   5 20 4.0
   6 24 4.0
   7 28 4.0
   8 18 2.25
   9 16 1.778
   10 40 4.0
   11 44 4.0
   ```

1. Test the refined guess sqrt(b) - sqrt(a) >= 1 over all pairs a < b <= 3000 with ab a perfect square, and list equality cases. (completed)

   ```
   pairs a<b<=3000 with ab a perfect square: 5998
   first violation of sqrt(b)-sqrt(a) >= 1: None
   equality cases with a <= 40: [(1, 4), (4, 9), (9, 16), (16, 25), (25, 36), (36, 49)]
   ```

2. Same question for cubes: pairs with a^2*b a perfect cube, gap between cube roots. (completed)

   ```
   pairs a<b<=400 with a^2*b a perfect cube: 110
   smallest value of cbrt(b)-cbrt(a): 1.0 at (27, 64)
   pairs with gap equal to 1: [(1, 8), (8, 27), (27, 64), (64, 125), (125, 216), (216, 343)]
   ```

Conjectures that failed along the way:

- If $a<b$ and $ab$ is a perfect square, then $b\ge 4a$. (refuted by experiment 0: a = 4 has smallest partner b = 9, ratio 2.25)

## From the statement to the decisive move

_Retrospective explanation written by reviewers after the problem existed. It is not a record of how the problem was found._

Decisive observation: The hypothesis makes $b/a$ the $k$-th power of a rational number $p/q$ in lowest terms, which forces $a=dq^k$ and $b=dp^k$; the unit gap then applies to the integers $p>q$ rather than to $a<b$.

Reviewer 1 on how a contestant could find it: Trying k = 2 with small numbers (4 and 9, 8 and 18, 12 and 27) shows that the pairs are a common factor times two squares. Writing the pair that way makes the difference of the square roots equal to sqrt(d)(y - x), and the bound is immediate; the same computation works for every k.

Reviewer 1's strongest objection to selection: The first step is a standard lemma and the second is one line, so strong contestants finish in minutes; for k = 2 the content is close to a folklore exercise about products of integers between consecutive squares.

Reviewer 2 on how a contestant could find it: A perfect-power hypothesis on a product invites looking at prime exponents or dividing out the gcd. Either way the pair becomes d q^k and d p^k, and once the k-th roots are written as d^(1/k) q and d^(1/k) p the claim reads p - q >= 1.

Reviewer 2's strongest objection to selection: It is a one-idea problem at the easy end of the band, and the general k adds no difficulty beyond k = 2.
