# Proposed solution of c-aae7a1da33

_This attempt was not accepted (rejected: already public online). The proof below is the setter's write-up as it stood; see review.md for what the reviewers made of it._

**Answer.** $n=2$ and every $n\ge 6$.

**Answer:** $n=2$ and every $n\ge 6$.

Throughout, $D$ denotes the spread $\max P(i)-\min P(i)$ over $i=1,\dots,n$. Two standard facts are used.

(a) $a-b\mid P(a)-P(b)$ for integers $a,b$ and $P\in\mathbb Z[x]$.

(b) If $P\in\mathbb Z[x]$ and $P(r)=0$ for an integer $r$, then $P(x)=(x-r)Q(x)$ with $Q\in\mathbb Z[x]$. This holds because division by the monic polynomial $x-r$ stays in $\mathbb Z[x]$. Moreover, if $P(s)=0$ for another integer $s\ne r$, then $(s-r)Q(s)=0$, so $Q(s)=0$. Iterating, if $P$ vanishes at distinct integers $r_1,\dots,r_k$, then $P(x)=(x-r_1)\cdots(x-r_k)R(x)$ with $R\in\mathbb Z[x]$.

**$n=2$ works.** If $P(1)\ne P(2)$, then $D=|P(2)-P(1)|\ge 1=n-1$.

**$n=3,4,5$ fail.**
- $n=3$: $P(x)=(x-1)(x-3)$ has values $0,-1,0$, so $D=1<2$.
- $n=4$: $P(x)=(x-1)(x-3)(x-4)$ has values $0,2,0,0$, since $P(2)=(1)(-1)(-2)=2$. So $D=2<3$.
- $n=5$: $P(x)=-(x-1)(x-3)^2(x-5)$ has values $0,3,0,3,0$. Indeed $P(2)=-(1)(1)(-3)=3$ and $P(4)=-(3)(1)(-1)=3$. So $D=3<4$.

In each case the values are not all equal and $D<n-1$.

**Every $n\ge 6$ works.** Suppose $P\in\mathbb Z[x]$ satisfies $D\le n-2$. We show that all $P(i)$ are equal; this proves the property.

*Step 1.* By (a), $n-1\mid P(n)-P(1)$, and $|P(n)-P(1)|\le D<n-1$. Hence $P(n)=P(1)=:c$. The polynomial $P(x)-c$ vanishes at the distinct integers $1$ and $n$, so by (b)
$$P(x)-c=(x-1)(x-n)Q(x),\qquad Q\in\mathbb Z[x].$$

*Step 2.* For $2\le i\le n-1$, both $P(i)$ and $c=P(1)$ are among the values, so $|P(i)-c|\le D\le n-2$. Hence
$$(i-1)(n-i)\,|Q(i)|\le n-2.$$
Take $3\le i\le n-2$; this range is nonempty since $n\ge 6$. The function $(i-1)(n-i)$ is concave in $i$, so on this range it is at least its value at the endpoints. That value is $2(n-3)$ at both $i=3$ and $i=n-2$. Since $n>4$, we have $2(n-3)>n-2$. So $|Q(i)|<1$, and as $Q(i)$ is an integer, $Q(i)=0$ for $3\le i\le n-2$.

For $i=2$ and $i=n-1$ the factor $(i-1)(n-i)$ equals $n-2$. So $|Q(2)|\le 1$ and $|Q(n-1)|\le 1$.

*Step 3.* By (b), applied to the distinct roots $3,4,\dots,n-2$ of $Q$,
$$Q(x)=(x-3)(x-4)\cdots(x-(n-2))\,S(x),\qquad S\in\mathbb Z[x].$$
Hence
$$Q(2)=\prod_{j=3}^{n-2}(2-j)\,S(2)=(-1)^{n-4}(n-4)!\,S(2),$$
$$Q(n-1)=\prod_{j=3}^{n-2}(n-1-j)\,S(n-1)=(n-4)!\,S(n-1).$$
Since $n\ge 6$, we have $(n-4)!\ge 2$. Both $S(2)$ and $S(n-1)$ are integers. If either were nonzero, the corresponding $|Q|$ would be at least $2$, contradicting $|Q(2)|,|Q(n-1)|\le 1$. So $S(2)=S(n-1)=0$, and hence $Q(2)=Q(n-1)=0$.

Thus $Q(i)=0$ for every $2\le i\le n-1$. Therefore $P(i)=c$ for $2\le i\le n-1$, and also for $i=1,n$ by Step 1. So all values are equal. Consequently, whenever $P(1),\dots,P(n)$ are not all equal, $D\ge n-1$.

Combining the three parts, the integers with the property are exactly $n=2$ and all $n\ge 6$.
