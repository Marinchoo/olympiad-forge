# Proposed solution of c-deaf3f2357

_This attempt was not accepted (rejected: close variant of a known problem). The proof below is the setter's write-up as it stood; see review.md for what the reviewers made of it._

**Answer.** If $q=3$ or $q=9$: exactly the $n$ with $n\equiv 1\pmod q$. For every other $q\ge2$: exactly the powers of ten $n=10^a$ ($a\ge 0$).

Write $g_m(z)=s(mz)-s(z)$.

**Case $q\in\{3,9\}$.** We have $s(z)\equiv z\pmod 9$, hence also modulo $3$. So $s(nk)-s(k)\equiv (n-1)k\pmod q$.
- If $n\equiv1\pmod q$, this is $0$ for every $k$, so the condition holds.
- Conversely, $k=1$ forces $q\mid s(n)-1$, so $n\equiv1\pmod q$.

**Case $q\nmid 9$.** If $n=10^a$, then $s(nk)=s(k)$, so $n$ works. Now suppose $n$ is not a power of $10$. Write $n=10^a m$ with $10\nmid m$; then $m\ge2$. Since $s(nk)=s(mk)$, it suffices to find $k$ with $q\nmid g_m(k)$.

If $m=2$, take $k=1$: $g_2(1)=2-1=1$. If $m=5$, take $k=2$: $g_5(2)=1-2=-1$. Neither is divisible by $q\ge2$. From now on $m\notin\{2,5\}$.

*Lemma.* Let $x\ge1$ and $1\le t\le m-1$. Then there exist positive integers $y,k$ with
$$g_m(k)=g_m(x)+g_m(y)+\big(s(mx+t)-s(mx)-s(t)\big).$$

*Proof.* Choose $N$ with $10^N\ge m$. The interval $[t\cdot10^N,(t+1)10^N)$ has length $10^N\ge m$, so it contains a multiple $my$ of $m$, and $y\ge1$. Then $y<(t+1)10^N/m\le 10^N$.

Write $my=t\cdot10^N+r$ with $0\le r<10^N$; then $s(my)=s(t)+s(r)$. Put $k=10^Nx+y$.
- Since $y<10^N$, the digits of $y$ do not overlap those of $10^N x$, so $s(k)=s(x)+s(y)$.
- Also $mk=10^N(mx+t)+r$ with $r<10^N$, so $s(mk)=s(mx+t)+s(r)$.

Subtracting gives $g_m(k)=g_m(x)+g_m(y)+s(mx+t)-s(mx)-s(t)$. $\square$

*Choice of $x,t$.* We make $s(mx+t)-s(mx)-s(t)=-9$. Recall that $mx\equiv c\pmod{100}$ is solvable in $x$ whenever $\gcd(m,100)\mid c$, and $x$ can be taken positive.
- (i) $\gcd(m,10)=1$. Take $mx\equiv 9\pmod{100}$ and $t=1\le m-1$. With $mx=100Q+9$ we get $mx+1=100Q+10$, so the bracket is $(s(Q)+1)-(s(Q)+9)-1=-9$.
- (ii) $2\mid m$, $5\nmid m$. Then $\gcd(m,100)\in\{2,4\}$ divides $8$. Take $mx=100Q+8$ and $t=2$; note $t\le m-1$ because $m\ge4$. Then $mx+2=100Q+10$, and the bracket is $(s(Q)+1)-(s(Q)+8)-2=-9$.
- (iii) $5\mid m$, $m$ odd. Then $\gcd(m,100)\in\{5,25\}$ divides $75$. Take $mx=100Q+75$ and $t=5$; note $t\le m-1$ because $m\ge15$. Then $mx+5=100Q+80$, and the bracket is $(s(Q)+8)-(s(Q)+12)-5=-9$.

The Lemma now gives $g_m(k)=g_m(x)+g_m(y)-9$. If $q$ divided all three of $g_m(x),g_m(y),g_m(k)$, it would divide $9$, which it does not. So one of $x,y,k$ is a $k$ violating the condition, and $n$ fails.

Combining the two cases: for $q\in\{3,9\}$ the answer is $n\equiv1\pmod q$. For all other $q$ it is exactly the powers of $10$, which do satisfy the condition.
