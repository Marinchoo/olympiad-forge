# Proposed solution of c-d7d689a2b2

_This attempt was not accepted (quarantined: proof not established). The proof below is the setter's write-up as it stood; see review.md for what the reviewers made of it._

**Answer.** $\det M=(-1)^{\lfloor (n-1)/2\rfloor}$, that is, $1$ if $n\equiv 1,2 \pmod 4$ and $-1$ if $n\equiv 0,3\pmod 4$.

**Step 1: rewrite each entry as a sum.** Write $[P]$ for $1$ if the statement $P$ holds and $0$ otherwise.

Take a pair $(a,b)$ of positive integers with $ai+bj=n$ and put $m=ai$. Since $bj\ge 1$ we have $1\le m\le n-1$. Moreover $i\mid m$ and $j\mid n-m$.

Conversely, take any $m\in\{1,\dots,n-1\}$ with $i\mid m$ and $j\mid n-m$. Then $a=m/i$ and $b=(n-m)/j$ are positive integers with $ai+bj=n$.

These two maps are inverse to each other. Hence
$$m_{ij}=\sum_{m=1}^{n-1}[\,i\mid m\,]\,[\,j\mid n-m\,].$$

**Step 2: factor the matrix.** Define two $(n-1)\times(n-1)$ matrices indexed by $\{1,\dots,n-1\}$:
- $D_{im}=[\,i\mid m\,]$;
- $J_{mk}=[\,m+k=n\,]$.

Then
$$(DJD^{T})_{ij}=\sum_{m,k}[\,i\mid m\,][\,m+k=n\,][\,j\mid k\,]=\sum_{m=1}^{n-1}[\,i\mid m\,][\,j\mid n-m\,]=m_{ij}.$$
So $M=DJD^{T}$.

**Step 3: the two determinants.**
- If $i>m\ge1$ then $i\nmid m$, so $D_{im}=0$. Also $D_{ii}=1$. Thus $D$ is upper triangular with all diagonal entries $1$, and $\det D=\det D^{T}=1$.
- $J$ is the permutation matrix of $\sigma(m)=n-m$ on $\{1,\dots,n-1\}$. This $\sigma$ is an involution. Its only possible fixed point is $m=n/2$, which occurs when $n$ is even. So $\sigma$ is a product of $\lfloor (n-1)/2\rfloor$ disjoint transpositions $(m\;n-m)$ with $m<n/2$. Hence $\det J=\operatorname{sgn}\sigma=(-1)^{\lfloor (n-1)/2\rfloor}$.

**Conclusion.** Multiplying, $\det M=\det D\cdot\det J\cdot\det D^{T}=(-1)^{\lfloor (n-1)/2\rfloor}$. This equals $1$ for $n\equiv1,2\pmod 4$ and $-1$ for $n\equiv 0,3\pmod 4$.

As a check, for $n=2$ the matrix is $(1)$, and for $n=3$ it is $\begin{pmatrix}1&1\\1&0\end{pmatrix}$ with determinant $-1$.
