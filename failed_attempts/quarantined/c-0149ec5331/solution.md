# Proposed solution of c-0149ec5331

_This attempt was not accepted (quarantined: reviews inconsistent or incomplete). The proof below is the setter's write-up as it stood; see review.md for what the reviewers made of it._

**Answer.** $\displaystyle \frac{4\,(m+n-1)!}{(m-1)!\,(n-1)!}-2mn \;=\;4(m+n-1)\binom{m+n-2}{n-1}-2mn$. For a square $n\times n$ board this is $2n\left(\binom{2n}{n}-n\right)$.

**Set-up.** Place the board as $[0,m]\times[0,n]$ with $y$ increasing downwards. Row $k$ is the strip $k-1\le y\le k$ and column $k$ is the strip $k-1\le x\le k$. A *wall* is a unit segment shared by two adjacent cells of different colours, so walls are interior segments. The condition says exactly:

(*) every row contains at most one vertical wall, and every column contains at most one horizontal wall.

Let $E$ be the set of walls. The board is connected, so a colouring is determined by $E$ together with the colour of one cell. A colouring and its complement have the same $E$. Hence the answer is $F=2W$, where $W$ is the number of sets $E$ that arise from valid colourings.

**Step 1 (local facts).** Going once around an interior lattice point through its four cells, the colour changes an even number of times. So an even number of walls (0, 2 or 4) meet there. A non-corner boundary point lies on only one interior segment, and a corner lies on none.

**Step 2 (monotonicity).** Let $v_0v_1\dots v_k$ be a path or a cycle made of walls, with distinct consecutive segments. Suppose two of its vertical steps, consecutive among the vertical steps, go in opposite directions, say $(x,y)\to(x,y+1)$ and later $(x',y+1)\to(x',y)$ with only horizontal steps in between. Then $x'\ne x$, since otherwise the same segment would be reused. So the same row contains two vertical walls, contradicting (*).

Hence along any wall path the $y$-coordinate is monotone, and likewise the $x$-coordinate. In particular there is no cycle of walls: a closed walk with vertical steps needs both directions, and one with only horizontal steps cannot close.

**Step 3 (decomposition).** At every point with four walls, split the point into two: one copy carries the left and upper walls, the other carries the right and lower walls. Afterwards every interior point has degree 0 or 2, boundary points have degree at most 1, and there are no cycles (Step 2). So $E$ becomes a disjoint union of paths, each joining two boundary points, and the splitting rule makes this decomposition determined by $E$.

By Step 2 each path is a staircase, monotone in $x$ and in $y$. Its two ends are not on the same side of the board: that would force a reversal, or a run along the side, which contains no walls. Classify each path by the sides containing its ends: $TB$, $LR$, $TL$, $TR$, $BL$, $BR$.

By monotonicity a path's vertical walls lie in a set of consecutive rows, one wall per row, and its horizontal walls lie in consecutive columns:
- $TB$ uses all rows, and $LR$ uses all columns.
- $TL$ and $TR$ use rows $1..r$; $BL$ and $BR$ use the last rows.
- $TL$ and $BL$ use columns $1..c$; $TR$ and $BR$ use the last columns.

By (*), different paths use disjoint sets of rows and disjoint sets of columns. Every path uses at least one row except $LR$, and at least one column except $TB$. So:
- A $TB$ path can coexist only with an $LR$ path. Then $TB$ uses no column, so it is a vertical line, and $LR$ is a horizontal line. They cross at a point of degree 4, which the splitting rule would have cut into a $TL$ and a $BR$ piece. So $TB$ and $LR$ cannot coexist, and each occurs only alone.
- $TL$ shares row 1 with $TR$ and column 1 with $BL$.

Therefore the family of paths is one of:
- (a) empty;
- (b) one path;
- (c) $\{TL,BR\}$;
- (d) $\{TR,BL\}$.

In cases (c) and (d) the rows and the columns used by the two paths are disjoint. In case (d) the two paths cannot touch: a common point would have degree 4 and would have been split into a TL piece and a BR piece instead.

**Step 4 (converse).** Each such family is realised, and it is exactly the decomposition of its own union.
- (b): a single staircase cuts the board into two parts; colour them differently.
- (c), (d): colour the two cut-off corner regions black and the rest white. The corner regions lie in disjoint row and column ranges, so they are disjoint.

In every case the walls are exactly the given paths, and (*) holds because the paths use disjoint rows and columns.

In (c) the paths can meet only at the inner corners of their bounding boxes. This happens when both are rectangle corners meeting at one point, where the $TL$ path carries the left and upper walls and the $BR$ path the right and lower walls. The splitting rule returns exactly these two paths. In (d) the paths are disjoint. So $W$ equals the number of families of types (a)–(d), with the (d)-families that touch excluded.

**Step 5 (counting).** Write $C=\binom{n+m}{n}$.

*(b): single paths.* A staircase going down-left separates the top-left cell from the bottom-right cell. The cells on the top-left side form a Young diagram: row lengths $m\ge\lambda_1\ge\dots\ge\lambda_n\ge0$, neither all $0$ nor all $m$. Conversely, the frontier of such a diagram is one such path. This gives $C-2$ paths, and symmetrically $C-2$ down-right paths. The $(n-1)+(m-1)$ straight lines are counted twice, so there are $2C-n-m-2$ single paths.

*(c): $TL$ path joining $(c,0)$ to $(0,r)$.* Such paths correspond to diagrams with $\lambda_1=c\ge\lambda_2\ge\dots\ge\lambda_r\ge1$, so there are $\binom{r+c-2}{r-1}$ of them. With $a=r_1-1$, $b=c_1-1$ for the $TL$ path and $a'=r_2-1$, $b'=c_2-1$ for the $BR$ path, the number of families is
$$S=\sum_{a+a'\le n-2}\ \sum_{b+b'\le m-2}\binom{a+b}{a}\binom{a'+b'}{a'}.$$
For fixed $p=a+a'$ and $q=b+b'$, the inner sum counts lattice paths from $(0,0)$ to $(p,q)$ with one marked vertex, which equals $(p+q+1)\binom{p+q}{p}=(p+1)\binom{p+q+1}{p+1}$. Put $P=n-2$, $Q=m-2$.

Summing over $q\le Q$ by the hockey stick gives $(p+1)\binom{p+Q+2}{Q}$. Using
$$(p+1)\binom{p+Q+2}{Q}=(Q+1)\binom{p+Q+3}{Q+1}-(Q+2)\binom{p+Q+2}{Q}$$
(check it via $(Q+1)\binom{p+Q+3}{Q+1}=(p+Q+3)\binom{p+Q+2}{Q}$) and the hockey stick again over $p\le P$:
$$S=(Q+1)\Big[\tbinom{P+Q+4}{Q+2}-(Q+3)\Big]-(Q+2)\Big[\tbinom{P+Q+3}{Q+1}-(Q+2)\Big]=(m-1)\tbinom{n+m}{m}-m\tbinom{n+m-1}{m-1}+1.$$

*(d).* By symmetry there are $S$ such pairs before the exclusion. Touching pairs occur exactly when both paths are rectangle corners with $r_1+r_2=n$ and $c_1+c_2=m$, which gives $(n-1)(m-1)$ pairs. So (d) contributes $S-(n-1)(m-1)$.

**Total.**
$$W=1+(2C-n-m-2)+S+S-(n-1)(m-1)=2C+2S-nm-2.$$
Substituting $S$:
$$W=2m\left[\tbinom{n+m}{m}-\tbinom{n+m-1}{m-1}\right]-nm=2m\tbinom{n+m-1}{m}-nm.$$
Therefore
$$F=2W=4m\binom{n+m-1}{m}-2nm=\frac{4(m+n-1)!}{(m-1)!(n-1)!}-2mn.$$

Checks: for $n=1$ this gives $2m$, for a $2\times2$ board $16$, and for $3\times3$ it gives $102$. For a square $n\times n$ board it equals $2n\left(\binom{2n}{n}-n\right)$.
