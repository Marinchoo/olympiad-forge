# Motivation for c-0149ec5331

## Seed

- Exploration started from the object: colourings of a grid where each row and column sees a constraint.

## What was inherited

The starting object was grid colourings with a per-line constraint, at most one colour change in each row and column.

## What changed mathematically

The problem is turned into a global classification. Wall paths are monotone staircases, there are at most two of them, and two sit at opposite corners with disjoint rows and columns. An exact enumeration follows, with the clean answer 4(m+n-1)!/((m-1)!(n-1)!) - 2mn.

## Development history

_Recorded during the workshop session, before review. Experiment output is quoted as produced._

Question asked: Colour each cell of an n×m grid black or white so that every row and every column changes colour at most once when read along the line, i.e. each line is a block of one colour followed by a block of the other. How many such colourings are there? Is there a clean closed form, and what is the right structural description of the black region? Related variants to test are: exactly one change in every line, at most two changes, and three colours with at most one change per line.

Tempting claim at the outset: Every valid colouring has a black region that is a single staircase (Young-diagram shape) anchored at one corner, so the count is about 4·C(n+m,n) minus overlaps. I suspect this fails: two opposite-corner staircases, like rows 0011 and 1100 stacked, seem to be allowed. The real count should then be larger and may still have a nice form.

Session notes:

- Chose route: grid 2-colourings where every row and column has at most one colour change; variants with exactly one change, at most two changes, and three colours are queued for comparison.
- Avoided the known 'maximum number of colours with at most k colours per line' problem because it is a standard olympiad problem.
- Derived by hand that if all rows have the same orientation then the row thresholds must be monotone, giving single corner staircases; mixed orientations probably allow two-staircase configurations.
- Planned a column-state DP with polynomial fitting in n, and a brute-force cross-check that lists the configurations which are not single staircases.
- Experiment 0 (column-state DP) gave the counts F(n,m) for 2 colours with at most one change per line, n<=8 and m<=6. For fixed m the count is a polynomial in n. Diagonal: 2,16,102,528,2470,11016.
- Experiment 0 also showed that the 'exactly one change' count equals F(n-1,m-1). I found an easy bijection by hand: a line has exactly one change iff it has at most one change and its endpoints differ. Delete the last row and column, which are forced. This is too easy for the band, so I dropped it.
- Experiment 1 refuted the tempting single-staircase picture. 01/10 is valid and is not a corner staircase; in 3x3, 36 of the 102 colourings are not single staircases.
- By hand I derived the structure: the wall set (segments between cells of different colour) has even degree at interior points. Every path of walls is a monotone staircase, because two opposite vertical steps would put two walls in one row. Splitting degree-4 points as (left,up)+(right,down) leaves either one boundary-to-boundary staircase, or two corner staircases at opposite corners using disjoint rows and disjoint columns.
- My first pair count ignored that a TL+BR pair of rectangles touching at a point has the same wall set as a TR+BL pair (a cross). It gave 18 for the 2x2 board against the true 16. Removing the (n-1)(m-1) duplicates fixed it.
- Summation: S=sum_{p<=n-2,q<=m-2}(p+q+1)C(p+q,p)=(m-1)C(n+m,m)-mC(n+m-1,m-1)+1. This matches values from the experiments (S(3,3)=11, S(4,4)=71, S(6,6)=1849).
- Final formula F=4(m+n-1)!/((m-1)!(n-1)!)-2mn. Checked by hand against experiment-0 values: (3,3)->102, (4,4)->528, (6,6)->11016, (3,6)->636, (5,8)->15760, (6,8)->41088, (2,8)->256, (1,m)->2m.
- Square case: 2n(C(2n,n)-n).

Experiments run:

0. Exact counts via a column-state DP for 2 colours with at most 1 change per line, exactly 1 change per line, and at most 2 changes per line, plus 3 colours with at most 1 change. Print tables and try polynomial interpolation in n for each fixed m. (completed)

   ```
   k=2 c=1 exact=False
    m=1 [2, 4, 6, 8, 10, 12, 14, 16] poly 2*n
    m=2 [4, 16, 36, 64, 100, 144, 196, 256] poly 4*n**2
    m=3 [6, 36, 102, 216, 390, 636, 966, 1392] poly 2*n**3 + 6*n**2 - 2*n
    m=4 [8, 64, 216, 528, 1080, 1968, 3304, 5216] poly 2*n**4/3 + 4*n**3 + 22*n**2/3 - 4*n
    m=5 [10, 100, 390, 1080, 2470, 4980, 9170, 15760] poly n**5/6 + 5*n**4/3 + 35*n**3/6 + 25*n**2/3 - 6*n
    m=6 [12, 144, 636, 1968, 4980, 11016, 22092, 41088] poly n**6/30 + n**5/2 + 17*n**4/6 + 15*n**3/2 + 137*n**2/15 - 8*n
    diagonal [2, 16, 102, 528, 2470, 11016]
   k=2 c=1 exact=True
    m=1 [0, 0, 0, 0, 0, 0, 0, 0] poly 0
    m=2 [0, 2, 4, 6, 8, 10, 12, 14] poly 2*n - 2
    m=3 [0, 4, 16, 36, 64, 100, 144, 196] poly 4*n**2 - 8*n + 4
   ```

1. Check the DP against brute force on tiny grids, and list the 3x3 and 3x4 colourings with at most 1 change per line whose black set is not a single corner staircase, to see what the extra configurations look like. (completed)

   ```
   2 2 total 16 non-single-staircase 2
       01/10
       10/01
   2 3 total 36 non-single-staircase 8
       001/100
       001/110
       011/100
       011/110
       100/001
       100/011
   3 3 total 102 non-single-staircase 36
       001/000/100
   ```

Conjectures that failed along the way:

- In every valid colouring the black cells form a single staircase (Young diagram) anchored at one corner. (refuted by experiment 1: 2 2 total 16 non-single-staircase 2: 01/10 and 10/01)
- Valid colourings are exactly 2 x (empty + single staircase paths + TL/BR pairs + TR/BL pairs), with no overlaps between the pair families. (refuted by experiment 0: This gives 18 for the 2x2 board, but the DP gives F(2,2)=16. The cross 10/01 is counted both as a TL+BR pair and as a TR+BL pair.)

## From the statement to the decisive move

_Retrospective explanation written by reviewers after the problem existed. It is not a record of how the problem was found._

Decisive observation: The segments separating differently coloured cells form monotone staircase paths, since a reversal would put two changes in one row or column. Because different paths need disjoint rows and columns, there are at most two of them, and two can occur only as corner cuts at opposite corners.

Reviewer 1 on how a contestant could find it: Small boards suggest drawing the black/white boundary. A row with one colour change contributes one vertical boundary segment. Any boundary curve that turns back vertically would put two segments in one row, so boundary curves are staircases. Since corner staircases at adjacent corners share an end row or column, at most two opposite-corner pieces survive. Young-diagram counting of staircases is then standard.

Reviewer 1's strongest objection to selection: After the single natural idea, most of the work is bookkeeping. One must handle degree-4 vertices, not double count straight lines (H/V vs corner paths), exclude touching pairs in exactly one of the two opposite-corner orientations, and grind double hockey-stick sums. The difficulty lies mainly in error-prone summation and edge cases rather than insight. Marking partial answers would also be hard.

Reviewer 2 on how a contestant could find it: Small cases are easy to compute: f(1,m)=2m, f(2,m)=4m^2, f(3,3)=102. Looking at what the black/white boundary looks like on such boards suggests drawing the interface. The 'at most one change per row' condition translates immediately into 'one vertical wall per row strip', so a boundary curve cannot turn back vertically or horizontally. Monotone staircases between sides are then the natural objects. The disjoint-strips constraint visibly forbids two paths at adjacent corners. What remains is careful bookkeeping of degree-4 vertices and the binomial sums.

Reviewer 2's strongest objection to selection: Once the interface picture is found (and it is fairly natural), the rest is a long chain of bookkeeping. One must handle the degree-4 crossing of a straight horizontal and vertical line, the touching L-shaped corner pairs, and straight lines counted twice. Then come double hockey-stick summations. The difficulty is largely error-prone computation rather than an idea. Marking is fragile, because a single off-by-(n-1)(m-1) slip ruins the closed form. The answer can also be guessed from small cases plus fitting, though not proved that way.
