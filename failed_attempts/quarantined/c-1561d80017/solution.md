# Proposed solution of c-1561d80017

_This attempt was not accepted (quarantined: close variant of a known problem). The proof below is the setter's write-up as it stood; see review.md for what the reviewers made of it._

Let $R$ be the radius. Let $N_1$ be the midpoint of $\gamma$ and $N_2$ the midpoint of the other arc $AB$. Both lie on the perpendicular bisector of $AB$, which passes through $O$, so $N_1N_2$ is a diameter and $N_1+N_2=2O$ (as vectors). By Thales, $\angle N_1AN_2=90^\circ$. Put $d_1=AN_1=BN_1$ and $d_2=AN_2=BN_2$, so $d_1^2+d_2^2=4R^2$.

**Lemma (incentre–excentre).** Let $XYW$ be a triangle inscribed in $\omega$ with incentre $I$, and let $N$ be the midpoint of the arc $XY$ not containing $W$. Then $I$ lies on segment $WN$ and $NI=NX$.

*Proof.* The bisector of $\angle W$ meets $\omega$ again at $N$, and $I$ lies on it inside the triangle, hence on segment $WN$. Furthermore
$$\angle NXI=\angle NXY+\angle YXI=\angle NWY+\angle IXW=\angle IWX+\angle IXW=\angle NIX,$$
the last step by the exterior angle of triangle $IWX$. Hence $NX=NI$. $\square$

**Step 1: $Q$ lies on the other arc.** If $Q$ belonged to the closed arc $\gamma$, then $P$ and $Q$ would both lie on an arc of measure at most $180^\circ$. The arc between them inside $\gamma$ would then measure at most $180^\circ$. But they are diametrically opposite, so it measures exactly $180^\circ$, which forces $P,Q$ to be the endpoints of $\gamma$. This contradicts $P\ne A,B$. Hence $Q$ lies on the open arc $AB$ complementary to $\gamma$.

**Step 2: the two incentres.** The arc $AB$ not containing $P$ is the complementary arc, with midpoint $N_2$. By the lemma, $I_P$ lies on segment $PN_2$ with $N_2I_P=d_2$. The arc $AB$ not containing $Q$ is $\gamma$, with midpoint $N_1$, so $I_Q$ lies on segment $QN_1$ with $N_1I_Q=d_1$. Note $P\ne N_2$ and $Q\ne N_1$.

**Step 3: opposite directions.** Since $PQ$ and $N_1N_2$ are both diameters, $P+Q=2O=N_1+N_2$, so
$$P-N_2=N_1-Q .$$
Geometrically, $PN_1QN_2$ is a rectangle, possibly degenerate. Let $u=\dfrac{P-N_2}{|P-N_2|}$. Then $\dfrac{Q-N_1}{|Q-N_1|}=-u$, and Step 2 gives
$$I_P=N_2+d_2u,\qquad I_Q=N_1-d_1u .$$

**Step 4: the fixed point.** Multiplying the first equation by $d_1$, the second by $d_2$ and adding, the terms in $u$ cancel:
$$d_1I_P+d_2I_Q=d_1N_2+d_2N_1 .$$
Define
$$Z=\frac{d_2N_1+d_1N_2}{d_1+d_2},$$
which does not depend on $P$. Then $Z=\frac{d_1}{d_1+d_2}I_P+\frac{d_2}{d_1+d_2}I_Q$, so $Z$ lies on segment $I_PI_Q$ with $I_PZ:ZI_Q=d_2:d_1$.

The line $I_PI_Q$ is well defined, because
$$I_P-I_Q=(N_2-N_1)+(d_1+d_2)u .$$
Here $|N_2-N_1|=2R$ and $d_1+d_2>\sqrt{d_1^2+d_2^2}=2R$, so this vector is not zero. Hence the line $I_PI_Q$ passes through the fixed point $Z$ for every admissible $P$.

**Identification of $Z$.** $Z$ lies on the diameter $N_1N_2$ with $ZN_1:ZN_2=d_1:d_2=AN_1:AN_2$. By the angle bisector theorem in the right triangle $AN_1N_2$, $Z$ is the point where the bisector of the right angle $N_1AN_2$ meets $N_1N_2$. Let $\angle AOB=2\alpha\le 180^\circ$ be the measure of $\gamma$. Then $d_1=2R\sin\frac{\alpha}{2}$ and $d_2=2R\cos\frac{\alpha}{2}$, so
$$OZ=R\,\frac{d_2-d_1}{d_1+d_2}=R\tan\Big(45^\circ-\frac{\alpha}{2}\Big),$$
measured from $O$ towards $N_1$. When $AB$ is a diameter, $Z=O$. $\blacksquare$
