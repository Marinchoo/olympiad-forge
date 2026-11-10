# Solution to c-0cdecde438

**Answer.** The minimum is $\frac{1}{(N-1)(N-2)}$, attained only for $(a,b,c)=(N-2,N-1,N)$.

We have $\left|\frac ba-\frac cb\right|=\frac{|b^2-ac|}{ab}$. The numerator is a nonzero integer, so it is at least $1$. Since $a<b<c\le N$ are integers, $b\le N-1$ and $a\le N-2$, so $ab\le (N-1)(N-2)$. Hence the expression is at least $\frac{1}{(N-1)(N-2)}$.

Equality requires $a=N-2$, $b=N-1$ and $|b^2-ac|=1$, that is, $(N-2)c=(N-1)^2\mp 1$. With the minus sign, $(N-2)c=N(N-2)$ gives $c=N$, which is allowed. With the plus sign, $c=\frac{(N-1)^2+1}{N-2}=N+\frac{2}{N-2}>N$, which is not allowed. For $(a,b,c)=(N-2,N-1,N)$ we have $b^2-ac=1\ne 0$, so the triple is admissible. Therefore the minimum is $\frac{1}{(N-1)(N-2)}$, attained only at $(N-2,N-1,N)$.
