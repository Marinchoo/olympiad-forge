# Proposed solution of c-943eff16c8

_This attempt was not accepted (rejected: copy of a problem in the local corpus). The proof below is the setter's write-up as it stood; see review.md for what the reviewers made of it._

**Answer.** $\det M = 2^{\omega(n+1)}$, where $\omega(N)$ denotes the number of distinct prime divisors of $N$.

Put $N=n+1$.

**Factorization.** Let $A$ be the $n\times N$ matrix with $A_{ik}=1$ if $i\mid k$ and $A_{ik}=0$ otherwise ($1\le i\le n$, $1\le k\le N$). Then
$$(AA^T)_{ij}=\#\{k\le N:\ i\mid k,\ j\mid k\}=\#\{k\le N:\ \operatorname{lcm}(i,j)\mid k\}=\left\lfloor\frac{N}{\operatorname{lcm}(i,j)}\right\rfloor,$$
so $M=AA^T$.

Write $A=[A_0\mid v]$. Here $A_0$ is the square $n\times n$ matrix formed by the columns $k=1,\dots,n$, and $v$ is the last column, $v_i=[\,i\mid N\,]$. If $i\mid k$ then $i\le k$, so $A_0$ is upper triangular. Its diagonal entries are all $1$, hence $\det A_0=1$ and $A_0$ is invertible. Let $x=A_0^{-1}v$. Then
$$M=A_0A_0^T+vv^T=A_0\,(I+xx^T)\,A_0^T,\qquad\text{so}\qquad \det M=\det(I+xx^T).$$
The vector $x$ is an eigenvector of $I+xx^T$ with eigenvalue $1+x^Tx$. Every vector orthogonal to $x$ is an eigenvector with eigenvalue $1$. Hence $\det(I+xx^T)=1+\sum_k x_k^2$.

**Computing $x$.** The equation $A_0x=v$ reads
$$\sum_{\substack{k\le n\\ i\mid k}}x_k=[\,i\mid N\,]\qquad(1\le i\le n).\tag{$*$}$$
We claim the (unique) solution is $x_k=-\mu(N/k)$ if $k\mid N$ and $x_k=0$ otherwise, for $1\le k\le n$, where $\mu$ is the Möbius function. Fix $i\le n$.
- If $i\nmid N$: a term $x_k\neq 0$ with $i\mid k$ would need $k\mid N$, which forces $i\mid N$. So the left side is $0$, matching the right side.
- If $i\mid N$: the full sum over all $k$ with $i\mid k\mid N$ is $\sum_{i\mid k\mid N}\mu(N/k)=\sum_{d\mid N/i}\mu(d)=[\,N/i=1\,]=0$, because $i\le n<N$. Our sum omits only $k=N$, whose term is $\mu(1)=1$. Hence the left side of $(*)$ is $-(0-1)=1$, matching the right side.

Since $A_0$ is invertible, this $x$ is the unique solution.

**Conclusion.**
$$\det M=1+\sum_{\substack{k\mid N\\k<N}}\mu(N/k)^2=1+\#\{d\mid N:\ d>1,\ d\text{ squarefree}\}=1+(2^{\omega(N)}-1)=2^{\omega(n+1)}.$$
The squarefree divisors of $N$ are exactly the products of subsets of its $\omega(N)$ distinct primes, so there are $2^{\omega(N)}$ of them, and we excluded $d=1$. The case $n=1$ is included: $M=[2]$ and $2^{\omega(2)}=2$.

## A second solution

Use the same factorization $M=AA^T$ and apply Cauchy–Binet: $\det M=\sum_{c=1}^{N}(\det A^{(c)})^2$, where $A^{(c)}$ is $A$ with column $c$ deleted.

For $c=N$ we get $A^{(N)}=A_0$, with determinant $1$. For $c\le n$, the matrix $A^{(c)}$ is obtained from $A_0$ by replacing column $c$ with $v$ and then moving that column to the last position. Moving a column only changes the sign of the determinant. By Cramer's rule the determinant before the move is $x_c\det A_0=x_c$, where $x=A_0^{-1}v$. So $(\det A^{(c)})^2=x_c^2$.

The Möbius computation above gives $x_c=-\mu(N/c)$ for $c\mid N$ and $0$ otherwise. Hence $\det M=1+\sum_{c\mid N,\,c<N}\mu(N/c)^2=2^{\omega(N)}$.
