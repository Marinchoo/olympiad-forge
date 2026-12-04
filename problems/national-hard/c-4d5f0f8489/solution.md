# Solution to c-4d5f0f8489

**Answer.** $m=2n-1$

**Setup.** Let $A$ and $B$ be the adjacency matrices of $G$ and $H$, so $A_{uv}=1$ if $u\to v$ is an edge and $0$ otherwise. Then $(A^k)_{vv}$ counts closed walks of length $k$ starting at $v$, so $w_k(G)=\operatorname{tr}A^k$. Put $w_0(G)=\operatorname{tr}I=n$, and similarly for $H$.

**1. $m=2n-1$ suffices.** Let $f(x)=\det(xI-A)$ and $g(x)=\det(xI-B)$. These are monic integer polynomials of degree $n$. Write $F=fg=x^{2n}+c_1x^{2n-1}+\dots+c_{2n}$ with $c_i\in\mathbb Z$.

By Cayley–Hamilton, $f(A)=0$ and $g(B)=0$, hence $F(A)=F(B)=0$. Multiply by $A^k$ (respectively $B^k$) for $k\ge0$ and take traces:
$$\operatorname{tr}A^{k+2n}+c_1\operatorname{tr}A^{k+2n-1}+\dots+c_{2n}\operatorname{tr}A^{k}=0,$$
and the same with $B$. So $d_k=w_k(G)-w_k(H)$ for $k\ge0$ satisfies
$$d_{k+2n}=-(c_1d_{k+2n-1}+\dots+c_{2n}d_k)\qquad(k\ge0).$$
Now $d_0=n-n=0$. If also $d_1,\dots,d_{2n-1}$ are even, then $2n$ consecutive terms $d_0,\dots,d_{2n-1}$ are even. By induction on $k$ the recurrence makes every $d_k$ even.

**2. $m=2n-2$ does not suffice.** It is enough to exhibit $G,H$ on $n$ vertices with $w_k(G)\equiv w_k(H)$ for $1\le k\le 2n-2$ but not for $k=2n-1$. This also rules out every smaller $m$. For $n=1$ there is nothing to prove, since $m\ge1$.

*Case $n=2$.* Let $G$ have a single loop at vertex $1$; then $w_k(G)=1$ for all $k$. Let $H$ have edges $1\to2$, $2\to1$, $2\to2$, so $B=\begin{pmatrix}0&1\\1&1\end{pmatrix}$. Then $\operatorname{tr}B=1$, $\operatorname{tr}B^2=3$ and $\operatorname{tr}B^3=4$. The parities agree for $k=1,2$ and differ for $k=3$.

*Case $n\ge3$.* Let $C_\ell$ denote the directed cycle of length $\ell$. From each vertex of $C_\ell$ there is exactly one walk of each length, and it is closed iff $\ell\mid k$. So $w_k(C_\ell)=\ell$ if $\ell\mid k$ and $0$ otherwise. Isolated vertices contribute nothing.

Let $\ell\in\{n-1,n\}$ be the odd one, and let $G$ be $C_\ell$ together with $n-\ell$ isolated vertices. The multiples of $\ell$ in $[1,2n-1]$ are as follows:
- if $\ell=n$: only $n$;
- if $\ell=n-1$: $n-1$ and $2n-2$, because $3(n-1)>2n-1$.

All of these give $w_k(G)=\ell$, which is odd. So in $[1,2n-1]$, $w_k(G)$ is odd exactly for $k\in\{n\}$ (if $n$ is odd) or $k\in\{n-1,2n-2\}$ (if $n$ is even).

Let $H$ have vertices $1,\dots,n$ and edges $i\to i+1$ for $1\le i\le n-1$, together with $n\to1$ and $n\to2$.

Deleting vertex $n$ leaves the path $1\to2\to\dots\to n-1$, which has no closed walk. So every closed walk visits $n$. Cut a closed walk at its visits to $n$. Between consecutive visits it performs a *return*: leave $n$, then follow the forced path back to $n$. There are two returns:
- $\mathsf B$: $n\to1\to2\to\dots\to n$, of length $n$;
- $\mathsf S$: $n\to2\to\dots\to n$, of length $n-1$.

A closed walk of length $k\le 2n-1$ consists of $r\ge1$ returns with $r(n-1)\le k\le 2n-1<3(n-1)$ (as $n\ge3$). So $r\le2$, and $k$ is a sum of at most two numbers from $\{n-1,n\}$ that does not exceed $2n-1$. Thus $w_k(H)=0$ for $k\le 2n-1$ unless $k\in\{n-1,n,2n-2,2n-1\}$. These four values are distinct for $n\ge3$.

- **$k=n-1$ or $k=2n-2$.** The walk uses only $\mathsf S$, so it never visits vertex $1$. It lies in the cycle $2\to\dots\to n\to2$ of length $n-1$. Hence $w_{n-1}(H)=w_{2n-2}(H)=n-1$.
- **$k=n$.** The walk is one $\mathsf B$. It uses the edge $n\to1$ exactly once, and the position of that edge in the walk determines the walk. Every one of the $n$ positions occurs, so $w_n(H)=n$.
- **$k=2n-1$.** The walk consists of one $\mathsf B$ and one $\mathsf S$ in cyclic order, so it uses $n\to1$ exactly once. Its position $i\in\{0,\dots,2n-2\}$ determines the walk: from $n\to1$ continue along $\mathsf B$ to $n$, then along $\mathsf S$, cyclically. Every position occurs, so $w_{2n-1}(H)=2n-1$.

Hence in $[1,2n-1]$, $w_k(H)$ is odd exactly for:
- $k\in\{n,2n-1\}$ when $n$ is odd (here $n-1$ is even);
- $k\in\{n-1,2n-2,2n-1\}$ when $n$ is even (here $n$ is even).

Comparing with $G$, the parities of $w_k(G)$ and $w_k(H)$ agree for all $1\le k\le 2n-2$ and differ at $k=2n-1$.

By parts 1 and 2, the least such $m$ is $2n-1$. $\blacksquare$

## A second solution

Work in $\mathbb F_2[[t]]$. For a digraph with adjacency matrix $A$ put $D(t)=\det(I-tA)$. The standard identity $\sum_{k\ge1}\operatorname{tr}(A^k)t^k=-tD'(t)/D(t)$ comes from $\log\det=\operatorname{tr}\log$, or from Newton's identities on the eigenvalues. In characteristic $2$, $tD'(t)$ is the odd part $\mathrm{odd}(D)$ of $D$, since $t\cdot(jt^{j-1})=jt^j$ and $j\equiv 1$ exactly for odd $j$. So $P_G(t):=\sum_{k\ge 1} w_k(G)t^k\equiv \mathrm{odd}(D_G)/D_G$.

By the product rule, $P_G+P_H\equiv t(D_GD_H)'/(D_GD_H)=\mathrm{odd}(E)/E$ with $E=D_GD_H$. This is the series of the disjoint union $G\sqcup H$. Here $E$ has constant term $1$ and degree at most $2n$, so $\mathrm{odd}(E)$ has degree at most $2n-1$.

If the parities agree for $k\le 2n-1$, then $P_G+P_H\equiv0\pmod{t^{2n}}$, so $\mathrm{odd}(E)=E\,(P_G+P_H)\equiv0\pmod{t^{2n}}$. A polynomial of degree at most $2n-1$ that vanishes modulo $t^{2n}$ is zero, so $\mathrm{odd}(E)=0$ and $P_G=P_H$. This also shows that agreement for all $k$ holds iff $\det(xI-A)\det(xI-B)$ is a square in $\mathbb F_2[x]$.

For sharpness, one needs $E$ with $\mathrm{odd}(E)=t^{2n-1}$, that is $E=R(t)^2+t^{2n-1}$. Modulo $2$, $D$ counts collections of vertex-disjoint cycles. For the graphs of the main solution, $D_{C_n}=1+t^n$, $D_{C_{n-1}\sqcup K_1}=1+t^{n-1}$ and $D_H=1+t^{n-1}+t^n$. For $n$ odd, $E=1+t^{n-1}+t^{2n-1}+t^{2n}$; for $n$ even, $E=1+t^n+t^{2n-2}+t^{2n-1}$. In both cases $\mathrm{odd}(E)=t^{2n-1}$, so $P_G+P_H=t^{2n-1}/E=t^{2n-1}+O(t^{2n})$.
