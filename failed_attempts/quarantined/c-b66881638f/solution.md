# Proposed solution of c-b66881638f

_This attempt was not accepted (quarantined: online search incomplete). The proof below is the setter's write-up as it stood; see review.md for what the reviewers made of it._

Let $O_1,O_2,O_3$ be the centres and $r_1,r_2,r_3$ the radii. Let $X$ and $Y$ be the points where $\omega_3$ touches $\omega_1$ and $\omega_2$.

**Step 1: $A, X, D$ are collinear, with $X$ between $D$ and $A$.** Since $\omega_1$ and $\omega_3$ touch externally at $X$, the homothety $h$ with centre $X$ and ratio $-r_1/r_3$ maps $\omega_3$ onto $\omega_1$ and $O_3$ to $O_1$. The vector $\overrightarrow{O_3D}$ is perpendicular to $\ell$, has length $r_3$, and points away from $\ell$, because $CD$ is a diameter perpendicular to $\ell$. Hence $\overrightarrow{O_1h(D)}=-\tfrac{r_1}{r_3}\overrightarrow{O_3D}$ is perpendicular to $\ell$, has length $r_1$, and points towards $\ell$. So $h(D)=A$. Because the ratio is negative, $X$ lies on segment $DA$.

**Step 2: $DX\cdot DA=DC^2$.** First, $C\ne A$: otherwise $\omega_1$ and $\omega_3$ would touch $\ell$ at the same point from the same side, so they would be internally tangent, a contradiction. Since $CD$ is a diameter of $\omega_3$ and $X\in\omega_3$ with $X\ne C,D$, we have $\angle CXD=90^\circ$, so $CX\perp AD$. Also $CD\perp\ell$, so $\angle ACD=90^\circ$. Thus $X$ is the foot of the altitude from the right angle $C$ in triangle $ACD$. Triangles $DXC$ and $DCA$ share the angle at $D$ and have right angles at $X$ and $C$, so they are similar. Hence $DX/DC=DC/DA$, that is, $DX\cdot DA=DC^2$.

**Step 3: equal powers.** The line $DA$ meets $\omega_1$ at $X$ and $A$, and both lie on the same side of $D$ by Step 1. So the power of $D$ with respect to $\omega_1$ is $DX\cdot DA=DC^2$. The same argument with $\omega_2$, $Y$, $B$ shows that $D,Y,B$ are collinear and that the power of $D$ with respect to $\omega_2$ is $DY\cdot DB=DC^2$.

So $D$ has equal power with respect to $\omega_1$ and $\omega_2$, and lies on their radical axis. For two externally tangent circles the radical axis is their common tangent at $T$. Hence $D$ lies on this tangent.

Finally, $DT$ is a tangent segment from $D$ to $\omega_1$, so $DT^2$ equals the power of $D$ with respect to $\omega_1$, which is $DC^2$. Therefore $DT=DC$. $\blacksquare$

(The argument does not use the position of $C$ relative to $A$ and $B$. It applies both to the circle in the gap between $\omega_1$, $\omega_2$, $\ell$ and, when $r_1\ne r_2$, to the circle outside segment $AB$.)

## A second solution

Coordinates. Put $\ell$ on the $x$-axis, $A=(0,0)$, $s=\sqrt{r_1}$, $t=\sqrt{r_2}$.

Tangency of $\omega_1,\omega_2$ gives $AB=2st$, so $B=(2st,0)$. Tangency of $\omega_3$ with $\omega_1$ and $\omega_2$ gives $AC=2s\sqrt{r_3}$ and $BC=2t\sqrt{r_3}$. Write $u=\sqrt{r_3}$.

If $C$ is between $A$ and $B$, then $(s+t)u=st$, so $u=st/(s+t)$ and $C=(2s^2t/(s+t),0)$. If $C$ is outside segment $AB$ (say $t>s$, with $C$ beyond $A$), then $u=st/(t-s)$ and $C=(-2s^2t/(t-s),0)$.

The common tangent at $T$ passes through $M=(st,0)$, since $MA=MT=MB$ by equal tangents. It is perpendicular to $\overrightarrow{O_1O_2}=(2st,\,t^2-s^2)$. Also $D=(c,2u^2)$.

In the first case, $(c-st)\cdot 2st+2u^2(t^2-s^2)=\frac{2s^2t^2(s-t)}{s+t}+\frac{2s^2t^2(t-s)}{s+t}=0$. In the second case the analogous sum is $-\frac{2s^2t^2(s+t)}{t-s}+\frac{2s^2t^2(t+s)}{t-s}=0$. So in both cases $D$ lies on the tangent.

Then $DT^2$, the power of $D$ with respect to $\omega_1$, equals $|DO_1|^2-r_1^2=c^2+(2u^2-s^2)^2-s^4=c^2+4u^4-4u^2s^2$. Using $c^2=4s^2u^2$, this is $4u^4=DC^2$.
