# Solution to c-7472786f12

**Answer.** Equality holds exactly when $a=n^k$ and $b=(n+1)^k$ for some positive integer $n$.

Let $a^{k-1}b=m^k$ with $m$ a positive integer. Then $\left(\frac{m}{a}\right)^k=\frac{a^{k-1}b}{a^k}=\frac{b}{a}>1$, so $m>a$. Write $\frac{m}{a}=\frac{p}{q}$ in lowest terms, where $p>q\ge 1$ are coprime positive integers. Then $\frac{b}{a}=\frac{p^k}{q^k}$, that is, $bq^k=ap^k$. Since $\gcd(p^k,q^k)=1$, the number $q^k$ divides $a$. Write $a=dq^k$ with $d$ a positive integer; then $b=dp^k$.

Now $p$ and $q$ are integers with $p>q$, hence $p-q\ge 1$. Therefore
$$\sqrt[k]{b}-\sqrt[k]{a}=\sqrt[k]{d}\,(p-q)\ \ge\ \sqrt[k]{d}\ \ge\ 1,$$
because $d\ge 1$.

Equality requires both $p-q=1$ and $d=1$, that is, $a=q^k$ and $b=(q+1)^k$. Conversely, if $a=n^k$ and $b=(n+1)^k$ for a positive integer $n$, then $a<b$, the number $a^{k-1}b=\left(n^{k-1}(n+1)\right)^k$ is a perfect $k$-th power, and $\sqrt[k]{b}-\sqrt[k]{a}=(n+1)-n=1$. Hence equality holds exactly for the pairs $(a,b)=(n^k,(n+1)^k)$ with $n$ a positive integer.
