# Proposed solution of c-75f00a93d9

_This attempt was not accepted (quarantined: shelved by the owner). The proof below is the setter's write-up as it stood; see review.md for what the reviewers made of it._

Let $T^*$ be the reflection of $T$ in $\ell$. Let $N$ be the midpoint of $AC$, $N'$ the midpoint of $CB$, and $M$ the midpoint of $AB$. Note $T\notin\ell$, so $T^*\notin\ell$.

**Step 0: $\angle ATB=90^\circ$.** Here $A\ne B$, since $C$ lies strictly between them. The common tangent of $\omega_1,\omega_2$ at $T$ is perpendicular to $O_1O_2$. Since $O_1,O_2$ lie on the perpendiculars to $\ell$ at the distinct points $A,B$, the line $O_1O_2$ is not perpendicular to $\ell$. So this tangent is not parallel to $\ell$ and meets $\ell$ at a point $X$. Tangent lengths give $XA=XT=XB$, so $X=M$ and $T$ lies on the circle with diameter $AB$. Hence $\angle ATB=90^\circ$ and $MT=MA$. The common tangent at $T$ is the radical axis of $\omega_1,\omega_2$.

**Step 1: $P$ lies strictly inside segment $NT$.**
- The point $N$ has power $NA^2$ with respect to $\omega_1$ and power $NC^2=NA^2$ with respect to $\Gamma$. So $N$ lies on the radical axis of $\omega_1$ and $\Gamma$. These circles are distinct, since they touch $\ell$ at the distinct points $A$ and $C$.
- $\Gamma$ is not tangent to $\omega_1$ at $T$. Otherwise that radical axis would be the tangent at $T$, which meets $\ell$ at $M$. But $N\neq M$ because $C\neq B$.
- Hence the radical axis is the line $TP$ with $P\ne T$, and $N$ lies on it.
- For a point $X$ of $\ell$, the quantity $XT^2-XA^2$ is a linear function of the coordinate of $X$ on $\ell$. It is positive at $X=A$ and zero at $X=M$, so it is positive on $[A,M)$.
- Since $AN=AC/2<AB/2$, we have $N\in(A,M)$, so $NT>NA>0$. The power $NA^2$ is positive, so $P$ and $T$ lie on the same ray from $N$, and $NP\cdot NT=NA^2$.
- Therefore $NP=NA^2/NT<NT$, and $P$ lies strictly between $N$ and $T$.
- Since $N$ is an interior point of side $AC$, $P$ is an interior point of triangle $ATC$, and the ray $TP$ is the ray $TN$.

Symmetrically, $Q$ lies strictly between $N'$ and $T$, inside triangle $CTB$, with $N'Q\cdot N'T=N'B^2=N'C^2$.

**Step 2: $A,P,C,T^*$ are concyclic.**
- From $NA/NP=NT/NA$ and the common angle at $N$ (as $P$ lies on ray $NT$), triangles $NAP$ and $NTA$ are similar. Hence $\angle PAC=\angle NAP=\angle NTA=\angle ATP$.
- Likewise, using $NC=NA$, triangles $NCP$ and $NTC$ are similar, so $\angle PCA=\angle PTC$.
- The ray $TP$ lies inside $\angle ATC$, so
$$\angle APC=180^\circ-\angle ATP-\angle PTC=180^\circ-\angle ATC=180^\circ-\angle AT^*C.$$
- $P$ and $T^*$ lie on opposite sides of $AC$, so $APCT^*$ is a convex cyclic quadrilateral.

In the same way $BQCT^*$ is a convex cyclic quadrilateral, with $\angle QBC=\angle BTQ$.

**Step 3: $D=T^*$.**
- Both circumcircles pass through $C$ and $T^*$, and $T^*\ne C$.
- The circles are distinct. The circle $(BQC)$ meets $\ell$ only at $B$ and $C$, so it does not contain $A$.
- Two distinct circles have at most two common points, so their second common point is $D=T^*$.

**Step 4: the angle at $D$.**
- In the convex cyclic quadrilateral $APCD$, the diagonals $PD$ and $AC$ meet at an interior point $X$ of segment $AC$.
- Similarly $QD$ meets segment $CB$ at an interior point $Y$. So $X,C,Y$ lie on $\ell$ in this order.
- Since $D\notin\ell$, we get $\angle PDQ=\angle XDY=\angle XDC+\angle CDY=\angle PDC+\angle CDQ$.
- The cyclic order on circle $APCD$ is $A,P,C,D$. So $A$ and $D$ lie on the same arc cut off by chord $PC$. Hence $\angle PDC=\angle PAC=\angle ATP$.
- Similarly $\angle CDQ=\angle CBQ=\angle QTB$.
- So $\angle PDQ=\angle ATP+\angle QTB$.

**Step 5: the angle at $T$.**
- The rays $TP=TN$ and $TQ=TN'$ meet segment $AB$ at $N$ and $N'$.
- The points $A,N,C,N',B$ lie in this order, so $A,N,N',B$ are in this order.
- Therefore $\angle ATP+\angle PTQ+\angle QTB=\angle ATB=90^\circ$.

Combining Steps 4 and 5 gives $\angle PTQ+\angle PDQ=90^\circ$. $\blacksquare$
