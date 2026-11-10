# Proposed solution of c-4db7f1e9d7

_This attempt was not accepted (rejected: copy of a problem in the local corpus). The proof below is the setter's write-up as it stood; see review.md for what the reviewers made of it._

**Answer.** $2^{\omega(n+1)}$, where $\omega(n+1)$ is the number of distinct prime divisors of $n+1$.

Let $M$ be the matrix. Let $A$ be the $n\times(n+1)$ matrix with $A_{ik}=1$ if $i\mid k$ and $A_{ik}=0$ otherwise, for $1\le i\le n$, $1\le k\le n+1$.

The entry $(AA^T)_{ij}$ counts the $k\le n+1$ with $i\mid k$ and $j\mid k$, that is, with $\operatorname{lcm}(i,j)\mid k$. That count is $\lfloor (n+1)/\operatorname{lcm}(i,j)\rfloor$, so $M=AA^T$.

**Cauchy–Binet.** Let $A^{(c)}$ denote $A$ with column $c$ deleted. Then
$$\det M=\sum_{c=1}^{n+1}\big(\det A^{(c)}\big)^2.$$

Write $A=[A_0\mid v]$, where $A_0$ is the $n\times n$ block of columns $1,\dots,n$ and $v$ is column $n+1$, so $v_i=[\,i\mid n+1\,]$. If $i\mid k$ then $i\le k$, so $A_0$ is upper triangular with ones on the diagonal and $\det A_0=1$. Hence $\det A^{(n+1)}=1$.

For $c\le n$, $A^{(c)}$ consists of the columns of $A_0$ other than $c$, followed by $v$. Moving $v$ into position $c$ changes only the sign. So $\det A^{(c)}=\pm\det A_0[c\to v]$, where $A_0[c\to v]$ denotes $A_0$ with column $c$ replaced by $v$.

Let $x$ be the unique solution of $A_0x=v$. By Cramer's rule, $\det A_0[c\to v]=x_c\det A_0=x_c$. Therefore
$$\det M=1+\sum_{c=1}^{n}x_c^2 .$$

**Solving $A_0x=v$.** The system reads
$$\sum_{\substack{k\le n\\ i\mid k}}x_k=[\,i\mid n+1\,]\qquad(1\le i\le n).$$
We claim the solution is $x_k=-\mu\big(\tfrac{n+1}{k}\big)$ if $k\mid n+1$, and $x_k=0$ otherwise. Here $\mu$ is the Möbius function; recall $k\le n$ throughout.

We check that this vector satisfies every equation.
- If $i\nmid n+1$, no $k$ with $i\mid k\mid n+1$ exists. The left side is $0$, which equals the right side.
- If $i\mid n+1$ with $i\le n$, write $N=(n+1)/i>1$. The $k\le n$ with $i\mid k\mid n+1$ are exactly $k=(n+1)/d$, where $d$ runs over the divisors of $N$ with $d\ne1$. So the left side is $-\sum_{d\mid N,\,d\ne1}\mu(d)=-\big(\sum_{d\mid N}\mu(d)-1\big)=-(0-1)=1$, which equals the right side.

Since $A_0$ is invertible, this is the unique solution.

**Conclusion.** $x_c^2=1$ exactly when $c\mid n+1$, $c\le n$, and $(n+1)/c$ is squarefree; otherwise $x_c=0$. The map $c\mapsto (n+1)/c$ is a bijection from these $c$ onto the squarefree divisors $d>1$ of $n+1$. Since $n+1$ has $2^{\omega(n+1)}$ squarefree divisors, there are $2^{\omega(n+1)}-1$ such $c$. Hence
$$\det M=1+\big(2^{\omega(n+1)}-1\big)=2^{\omega(n+1)}.$$
(Check: for $n=1$ the matrix is $[2]$ and $\omega(2)=1$.)

## A second solution

As above, $M=A_0A_0^T+vv^T$, where $A_0$ is the unitriangular divisibility matrix on $\{1,\dots,n\}$ and $v_i=[\,i\mid n+1\,]$. So $B=A_0A_0^T$ has determinant $1$.

The matrix determinant lemma $\det(B+vv^T)=\det B\,(1+v^TB^{-1}v)$ then gives
$$\det M=1+v^T(A_0^T)^{-1}A_0^{-1}v=1+\|A_0^{-1}v\|^2 .$$

Computing $x=A_0^{-1}v$ by Möbius inversion over multiples, exactly as in the main solution, gives $x_k=-\mu((n+1)/k)$ for $k\mid n+1$ and $x_k=0$ otherwise. So $\|x\|^2=2^{\omega(n+1)}-1$ and $\det M=2^{\omega(n+1)}$.
