# Solution to c-ea6001e342

**Answer.** All integers except $c\in\{-6,-1,0,2\}$.

Write $a=\operatorname{ord}_p(2)$ and $b=\operatorname{ord}_q(2)$. Since $2^1-1=1$, we have $a,b\ge 2$.

We have $2^k\equiv1\pmod{pq}$ iff $2^k\equiv 1\pmod p$ and $2^k\equiv1\pmod q$, i.e. iff $a\mid k$ and $b\mid k$. Hence $\operatorname{ord}_{pq}(2)=\operatorname{lcm}(a,b)$.

Let $g=\gcd(a,b)$ and write $a=gx$, $b=gy$ with $\gcd(x,y)=1$. Then $\operatorname{lcm}(a,b)=gxy$, and the equation becomes
$$c=g(xy-x-y)=g\bigl((x-1)(y-1)-1\bigr).\qquad(*)$$

**The four values are impossible.**

*$c=0$.* Then $(x-1)(y-1)=1$, so $x=y=2$, contradicting $\gcd(x,y)=1$.

*$c<0$.* Then $(x-1)(y-1)<1$, so $(x-1)(y-1)=0$. Without loss of generality $x=1$, and $(*)$ gives $c=-g=-a$. So $-c$ is the order of $2$ modulo the prime $p$.
- In particular $-c\ge 2$, so $c\neq -1$.
- If $\operatorname{ord}_p(2)=6$, then $p\mid 2^6-1=63=3^2\cdot 7$, so $p\in\{3,7\}$. But $\operatorname{ord}_3(2)=2$ and $\operatorname{ord}_7(2)=3$. Hence no prime has order $6$, and $c\ne -6$.

*$c=2$.* By $(*)$, $g\mid 2$.
- If $g=1$, then $(x-1)(y-1)=3$, so $\{x,y\}=\{2,4\}$, which are not coprime.
- If $g=2$, then $(x-1)(y-1)=2$, so $\{x,y\}=\{2,3\}$ and $\{a,b\}=\{4,6\}$. This is impossible because no prime has order $6$.

**Every other value occurs.** We use Bang's theorem (the case $a=2$, $b=1$ of Zsigmondy's theorem): for every integer $m\ge 2$ with $m\ne 6$, the number $2^m-1$ has a prime divisor $r$ not dividing $2^k-1$ for $0<k<m$. Such an $r$ is odd and satisfies $\operatorname{ord}_r(2)=m$. Primes with different orders are automatically distinct.

*$c=1$.* Take $p=3$, $q=7$: $\operatorname{lcm}(2,3)=6=2+3+1$.

*$c=3$.* Take $p=3$, $q=31$: $\operatorname{lcm}(2,5)=10=2+5+3$.

*$c\ge 4$.* Then $2c$ and $3c$ are at least $2$ and differ from $6$. Take primes $p,q$ with $\operatorname{ord}_p(2)=2c$ and $\operatorname{ord}_q(2)=3c$. Then $\operatorname{lcm}(2c,3c)=6c=2c+3c+c$.

*$c=-2$.* Take $p=3$, $q=5$: $\operatorname{lcm}(2,4)=4=2+4-2$.

*$c=-3$.* Take $p=7$, $q=13$ (orders $3$ and $12$, since $13\mid 2^{12}-1$ and $2^k\not\equiv1\pmod{13}$ for $k=1,2,3,4,6$): $\operatorname{lcm}(3,12)=12=3+12-3$.

*$c=-m$ with $m\ge 4$, $m\ne 6$.* Then $m\ne6$ and $2m\ne 6$. Take primes $p,q$ with $\operatorname{ord}_p(2)=m$ and $\operatorname{ord}_q(2)=2m$. Then $\operatorname{lcm}(m,2m)=2m=m+2m-m$.

Therefore the required integers $c$ are exactly those with $c\notin\{-6,-1,0,2\}$.
