# Proposed solution of c-7a690a81a0

_This attempt was not accepted (quarantined: online search incomplete). The proof below is the setter's write-up as it stood; see review.md for what the reviewers made of it._

**Answer.** $abc\in\{0,\ \pm1,\ \pm\sqrt2,\ \pm\sqrt3,\ \pm2\}$

Let $e=abc$ and $t=e^2$. From $a+b+c=0$ we get $ab+bc+ca=\tfrac12\big((a+b+c)^2-(a^2+b^2+c^2)\big)=-3$. Hence $a,b,c$ are the roots of $P(X)=X^3-3X-e$.

**Passing to squares.** Put $x=a^2$, $y=b^2$, $z=c^2$. Then
- $x+y+z=6$,
- $xy+yz+zx=(ab+bc+ca)^2-2abc(a+b+c)=9$,
- $xyz=t$.

So $x,y,z$ are the roots of $Q(X)=X^3-6X^2+9X-t$. Write $q_n=x^n+y^n+z^n=a^{2n}+b^{2n}+c^{2n}$. Since each of $x,y,z$ is a root of $Q$, multiplying $Q(x)=0$ by $x^{n-3}$ and summing over the three roots gives
$$q_n=6q_{n-1}-9q_{n-2}+t\,q_{n-3}\qquad(n\ge 3),$$
with $q_0=3$, $q_1=6$ and $q_2=36-2\cdot 9=18$.

**Necessity.** Applying the recurrence:
- $q_3=6\cdot18-9\cdot6+3t=54+3t$,
- $q_4=6q_3-9q_2+6t=162+24t$,
- $q_5=6q_4-9q_3+18t=486+135t$,
- $q_6=6q_5-9q_4+t\,q_3=1458+648t+3t^2$.

Because $q_3$ is an integer, $m:=3t$ is an integer. Then $q_6=1458+216m+\frac{m^2}{3}$ is an integer, so $3\mid m^2$, hence $3\mid m$, and therefore $t=e^2$ is a non-negative integer.

Furthermore $a,b,c$ are real, so $P$ has three real roots. Its discriminant $-4(-3)^3-27e^2=27(4-e^2)$ must therefore be $\ge0$, giving $e^2\le4$. Thus $e^2\in\{0,1,2,3,4\}$, that is, $abc\in\{0,\pm1,\pm\sqrt2,\pm\sqrt3,\pm2\}$.

**Sufficiency.** Let $e$ be any of these nine numbers, so $t=e^2\in\{0,1,2,3,4\}$. The discriminant of $X^3-3X-e$ is $27(4-t)\ge0$, so this cubic has three real roots $a,b,c$, counted with multiplicity. For $e=\pm2$ these are $\pm(2,-1,-1)$.

By Vieta's formulas, $a+b+c=0$, $ab+bc+ca=-3$ and $abc=e$. Hence $a^2+b^2+c^2=0-2(-3)=6$. As shown above, $q_n=a^{2n}+b^{2n}+c^{2n}$ then satisfies $q_n=6q_{n-1}-9q_{n-2}+tq_{n-3}$ with integer initial values $3,6,18$. Since $t$ is an integer, induction shows that every $q_n$ is an integer. So all nine values occur, and these are exactly the possible values of $abc$.

## A second solution

Work directly with $p_n=a^n+b^n+c^n$. Newton's recurrence for $X^3-3X-e$ is $p_n=3p_{n-2}+e\,p_{n-3}$, with $p_0=3$, $p_1=0$, $p_2=6$.

Necessity: computing successively gives $p_3=3e$, $p_4=18$, $p_5=15e$, $p_6=54+3e^2$, $p_7=63e$, $p_8=162+24e^2$, $p_9=243e+3e^3$, $p_{10}=486+135e^2$, $p_{12}=1458+648e^2+3e^4$. Integrality of $p_6$ and $p_{12}$ gives $e^2\in\mathbb Z$ exactly as before, and the discriminant gives $e^2\le4$.

Sufficiency: when $e^2=t\in\mathbb Z$, prove by induction that $p_n\in\mathbb Z$ for even $n$ and $p_n\in e\mathbb Z$ for odd $n$. For even $n$, $p_{n-2}\in\mathbb Z$ and $e\,p_{n-3}\in e^2\mathbb Z=t\mathbb Z$. For odd $n$, $p_{n-2}\in e\mathbb Z$ and $e\,p_{n-3}\in e\mathbb Z$. Hence every even power sum is an integer.
