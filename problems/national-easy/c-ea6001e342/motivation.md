# Motivation for c-ea6001e342

## Seed

- Exploration started from the object: the multiplicative order of a small base modulo products of two primes.

## What was inherited

The standard fact ord_{pq}(2)=lcm(ord_p 2, ord_q 2), and the existence of primes of prescribed order (Bang/Zsigmondy), including its exceptional case 2^6-1=63.

## What changed mathematically

The question is an lcm-sum Diophantine condition on orders. Its solution set is all integers but an asymmetric finite set {-6,-1,0,2}. The gcd parametrisation gives two different sources of exceptions: c=0 and c=-1 come from pure arithmetic, while c=-6 and c=2 both come from the missing order 6.

## How the ideas interact

The parametrisation (*) reduces the negative case to c=-ord_p(2), and the case c=2 to the order pair {4,6}. Only after this reduction does the question become which integers are orders of 2 modulo a prime. That is exactly what Bang's theorem answers, with its unique exception 6 producing both exceptional values -6 and 2.

## Development history

_Recorded during the workshop session, before review. Experiment output is quoted as produced._

Question asked: For n = pq, a product of two distinct odd primes, how does the multiplicative order of a small base (mainly 2) relate to simple expressions in p and q? Which linear identities such as ord_{pq}(2) = Ap + Bq + C have only finitely many or sporadic solutions? When do two bases have the same order modulo pq even though they have different orders modulo p or modulo q?

Tempting claim at the outset: ord_{pq}(2) = p+q has no solutions with p<q odd primes. Any exact linear identity ord_{pq}(2) = Ap+Bq+C with small coefficients has at most a handful of solutions, all with tiny p.

Session notes:

- Starting from ord_{pq}(b) = lcm(ord_p b, ord_q b). In the scripts I compute it from orders modulo the primes, not by brute force modulo pq, so the searches stay fast up to p, q < 600-1000.
- Set aside as known/textbook: the bound ord_{pq}(2) <= (p-1)(q-1)/2, Fermat pseudoprimes 2^{pq-1} = 1 (mod pq), and Zsigmondy-type questions about which orders occur.
- Main bet: some rigid linear relation ord_{pq}(2) = Ap+Bq+C, or 2^{p+q} = 1 (mod pq), has a small sporadic solution set. That would give a 'find all pairs' problem whose proof is divisibility plus a size squeeze. Experiments 2 and 4 are designed to show which relations behave this way.
- Experiment 3 is a side bet on a less standard angle: two bases have equal order modulo pq without having equal order modulo each prime.
- Given the owner's wish for unexpected ideas and the committee's dislike of mechanical computation, I will discard any relation whose solution set is an obvious infinite family or whose proof is pure case-bashing.
- Findings so far. Exact linear relations ord_{pq}(2) = Ap + C have finitely many solutions, but the reason is trivial: o_p | (A+C) fixes p, so that version is regional at best. Relations that involve both p and q either form families (q = 2p-1, p = 3) or look sporadic with no proof in sight, e.g. ord = p+q gives (5,7), (7,17), (23,241), (257,431).
- 2^{pq+1} = 1 and 2^{p+q} = 1 (mod pq) are equivalent by Fermat, and so are 2^{q-p} = 1 and 2^{p+q-2} = 1 (mod pq). 2^{pq-p-q} = 1 (mod pq) is impossible, which is trivial.
- Possible hidden twist: no prime has ord_p(2) = 6, since 2^6 - 1 = 63 is the Zsigmondy exception. An lcm-sum equation whose natural candidate needs order 6 then has an empty or unexpected answer. The last round tests the lcm-sum equations and swapped-order coincidences.
- The finite, provable structure lives in lcm(a,b) = a+b+c with a = ord_p 2 and b = ord_q 2. Writing g = gcd(a,b), a = gx, b = gy gives (x-1)(y-1) = 1 + c/g with x, y coprime. The only remaining question is whether a prime of the required order exists. Base 2 has no prime of order 1 or of order 6 (2^6-1 = 3^2·7). Those two gaps create the exceptional values of c.
- Exp 8 matches the analysis for c in [-3,10]: c = -1, 0, 2 have no solutions; c = 1 gives only (3,7); c = 3 gives only (3,31); c = 4 gives only (13,17); c = 6 gives (5,11) and (13,19); c = 8 gives only (241,257). c = -6 was not computed; its impossibility is proved by hand (one order would have to be 6).
- Base-3 analogue, proved by hand and not computed: the exceptional set becomes {-2,-1,0,1}, because no odd prime has ord_p 3 equal to 1 or 2. This is the same question with a different base, so it is a variant of sketch 1.
- Discarded: 2^{pq-p-q} ≢ 1 (trivial), since mod p-1 the exponent is -1. Also discarded: 2^{q-p} ≡ 1 ⇔ 2^{p+q-2} ≡ 1 (trivial reduction mod p-1, q-1). The equations ord = p+q, ord = p+q-3 and the swapped-order pairs have sporadic-looking data but no proof route. The 'same (ord_p 2, ord_p 3)' coincidences involve primes too large for a contest.
- Existence for general c in sketch 1 needs primes of exact order 2c and 3c (Bang/Zsigmondy, or a cyclotomic argument). That pushes sketch 1 above national-easy unless Zsigmondy may be cited.
- Chosen from ideation session s-c063ca8537 as sketch K01, with pooled interest 7.0/10 from 3 judges.
- Earlier rounds searched linear relations ord_{pq}(2)=Ap+Bq+C, divisibility conditions 2^e=1 (mod pq), coincidences of orders of 2, 3 and 5, and lcm-sum equations ord_{pq}(2)=ord_p 2+ord_q 2+c. The committee selected the lcm-sum question.
- Experiment 8 (pairs of primes below 3000): c=-1, 0, 2 have no solutions. c=-3, -2, 1, 3, ..., 10 all have solutions, for example c=1 at (3,7), c=3 at (3,31), c=4 at (13,17). c=-6 was not computed there; it is handled by hand (2^6-1=63=3^2*7).
- The reduction was rechecked. With a=ord_p 2, b=ord_q 2, g=gcd(a,b), a=gx, b=gy, the equation is c=g((x-1)(y-1)-1). It gives c=0 impossible; c<0 forces c=-a for one of the orders; c=2 forces {a,b}={4,6}.
- Committee objection: existence needs Bang/Zsigmondy. I tried to make the existence side elementary. The orders realisable by elementary means are 2^k, odd prime powers r^k (via Phi_{r^k}(2)), and 2r^k for r>=5 or k>=2. These do not yield a uniform construction for every c, positive or negative.
- For negative c the question is literally equivalent to asking which m are orders of 2 modulo a prime. So Bang's theorem (1886, base 2 case of Zsigmondy) cannot be avoided without changing the problem. I keep the problem and cite Bang's theorem in the solution, as olympiad solutions routinely do.
- Once Bang's theorem is cited, the existence witnesses are uniform. For c>0 with c not 2 or 3, take primes of orders 2c and 3c; take (3,31) for c=3. For c=-m with m not 1, 3 or 6, take primes of orders m and 2m; take (3,5) for m=2 and (7,13) for m=3.
- The check script factors 2^n-1 for n<=60. It confirms the claimed answer on -20<=c<=20 and brute-forces the four exceptional values over pairs of primes below 2000.

Experiments run:

0. Distribution of the index r = (p-1)(q-1)/ord_{pq}(2), and the list of pairs attaining the maximal possible order (r = 2). This shows how often the maximum is reached and which small r never occur. (completed)

   ```
   [(2, 296), (4, 153), (6, 119), (8, 98), (10, 28), (12, 59), (14, 2), (16, 36), (18, 39), (20, 12), (22, 1), (24, 26), (26, 3), (28, 1), (30, 13), (32, 9), (36, 17), (40, 4), (42, 3), (44, 1), (46, 1), (48, 9), (50, 3), (54, 5), (56, 1)]
   r never attained (<40): [1, 3, 5, 7, 9, 11, 13, 15, 17, 19, 21, 23, 25, 27, 29, 31, 33, 34, 35, 37, 38, 39]
   296 [(3, 5, 4), (3, 7, 6), (3, 11, 10), (3, 13, 12), (3, 19, 18), (3, 23, 22), (3, 29, 28), (3, 37, 36), (3, 47, 46), (3, 53, 52), (3, 59, 58), (3, 61, 60), (3, 67, 66), (3, 71, 70), (3, 79, 78), (3, 83, 82), (3, 101, 100), (3, 103, 102), (3, 107, 106), (3, 131, 130), (3, 139, 138), (3, 149, 148), (3, 163, 162), (3, 167, 166), (3, 173, 172), (3, 179, 178), (3, 181, 180), (3, 191, 190), (3, 197, 196), (3, 199, 198)]
   ```

1. Search all small linear relations ord_{pq}(2) = A p + B q + C over pairs below 600. Print the relations with few solutions (candidate sporadic olympiad equations) and the ones with many (families). (completed)

   ```
   (-2, 1, -4) 1 [(23, 127)]
   (-2, 1, -2) 1 [(7, 31)]
   (-2, 1, -1) 1 [(5, 31)]
   (-2, 1, 3) 1 [(17, 151)]
   (-2, 2, -2) 1 [(3, 7)]
   (-2, 2, -1) 1 [(23, 73)]
   (-1, 1, 3) 1 [(31, 73)]
   (1, 0, 1) 1 [(3, 5)]
   (1, 0, 2) 1 [(7, 73)]
   (1, 1, -3) 1 [(89, 233)]
   (1, 2, -4) 1 [(47, 151)]
   (2, -1, 2) 1 [(127, 151)]
   ```

2. Pairs where ord_{pq}(2) = ord_{pq}(3) although ord_p 2 != ord_p 3 or ord_q 2 != ord_q 3, i.e. the lcm hides the difference. Also check whether 6 shares the same order. (completed)

   ```
   740 389 112
   [(5, 7, 4, 4, 3, 6, 12), (5, 11, 4, 4, 10, 5, 20), (5, 13, 4, 4, 12, 3, 12), (5, 37, 4, 4, 36, 18, 36), (5, 59, 4, 4, 58, 29, 116), (5, 79, 4, 4, 39, 78, 156), (5, 83, 4, 4, 82, 41, 164), (5, 107, 4, 4, 106, 53, 212), (5, 131, 4, 4, 130, 65, 260), (5, 179, 4, 4, 178, 89, 356), (5, 181, 4, 4, 180, 45, 180), (5, 199, 4, 4, 99, 198, 396), (5, 227, 4, 4, 226, 113, 452), (5, 313, 4, 4, 156, 39, 156), (5, 347, 4, 4, 346, 173, 692), (5, 349, 4, 4, 348, 174, 348), (5, 373, 4, 4, 372, 186, 372), (7, 11, 3, 6, 10, 5, 30), (7, 19, 3, 6, 18, 18, 18), (7, 29, 3, 6, 28, 28, 84), (7, 43, 3, 6, 14, 42, 42), (7, 53, 3, 6, 52, 52, 156), (7, 59, 3, 6, 58, 29, 174), (7, 67, 3, 6, 66, 22, 66), (7, 83, 3, 6, 82, 41, 246)]
   [(5, 7), (5, 11), (5, 19), (5, 23), (5, 29), (5, 37), (5, 47), (5, 53), (5, 59), (5, 71), (5, 79), (5, 83), (5, 97), (5, 101), (5, 107), (5, 131), (5, 139), (5, 149), (5, 163), (5, 167)]
   ```

3. Test divisibility-type conditions 2^e = 1 mod pq for exponents e in {pq+1, p+q, p+q-2, p+q+2, q-p, pq-p-q, (p+1)(q+1)}, looking for sporadic versus infinite behaviour. (completed)

   ```
   n+1 7 [(3, 5), (5, 7), (7, 17), (23, 241), (109, 683), (257, 431), (571, 683)]
   p+q 7 [(3, 5), (5, 7), (7, 17), (23, 241), (109, 683), (257, 431), (571, 683)]
   p+q-2 42 [(11, 31), (17, 257), (19, 73), (23, 89), (23, 683), (29, 113), (31, 151), (31, 331), (37, 73), (37, 109), (43, 127), (43, 337)]
   p+q+2 5 [(3, 7), (5, 17), (11, 127), (41, 397), (157, 257)]
   q-p 42 [(11, 31), (17, 257), (19, 73), (23, 89), (23, 683), (29, 113), (31, 151), (31, 331), (37, 73), (37, 109), (43, 127), (43, 337)]
   n-p-q 0 []
   (p+1)(q+1) 18 [(3, 5), (3, 17), (5, 7), (5, 13), (7, 17), (7, 257), (13, 29), (13, 113), (17, 19), (23, 241), (29, 41), (73, 593)]
   ```

4. Compare bases 2..12: the fraction of pairs where ord_{pq}(b) equals lambda(pq) = lcm(p-1,q-1), and the smallest value of ord_{pq}(b)/sqrt(pq). This checks whether base 2 is special and whether orders can be abnormally small. (completed)

   ```
   2 0.4 [(43, 127, 14), (241, 257, 48), (31, 151, 15), (113, 127, 28)]
   3 0.543 [(41, 193, 16), (61, 271, 30), (17, 193, 16), (31, 271, 30)]
   4 0.0 [(43, 127, 7), (241, 257, 24), (113, 127, 14), (17, 257, 8)]
   5 0.46 [(71, 181, 15), (101, 251, 25), (109, 271, 27), (11, 71, 5)]
   6 0.451 [(101, 241, 20), (31, 43, 6), (29, 197, 14), (43, 97, 12)]
   7 0.502 [(191, 281, 20), (181, 193, 24), (43, 181, 12), (73, 193, 24)]
   8 0.139 [(241, 257, 16), (31, 151, 5), (97, 257, 16), (97, 241, 16)]
   9 0.0 [(41, 193, 8), (61, 271, 15), (17, 193, 8), (31, 271, 15)]
   10 0.41 [(41, 271, 5), (101, 137, 8), (73, 137, 8), (73, 101, 8)]
   11 0.477 [(89, 199, 22), (191, 229, 38), (19, 37, 6), (5, 61, 4)]
   12 0.444 [(89, 233, 8), (11, 157, 3), (29, 233, 8), (97, 233, 16)]
   ```

5. Swapped orders: primes p != q with ord_p(b1) = ord_q(b2) and ord_q(b1) = ord_p(b2), for base pairs (2,3), (2,5), (3,5). If the solution set is sporadic, this could give a 'find all' problem in which the lcm makes the two bases look alike modulo pq. (completed)

   ```
   2 3 2 [(467, 1399, 466, 233), (2593, 3889, 81, 648)]
   2 5 2 [(1733, 5197, 1732, 1732), (1831, 2441, 305, 305)]
   3 5 1 [(587, 1759, 293, 586)]
   ```

6. Primes that the orders of 2 and 3 (and 5) cannot tell apart: groups of primes with the same (ord_p 2, ord_p 3) pair, and the same for (ord_p 2, ord_p 3, ord_p 5). Sporadic coincidences would be candidate problems. (completed)

   ```
   3 [((464, 928), [929, 5569]), ((1308, 436), [2617, 5233]), ((3708, 1854), [3709, 7417])]
   0 []
   ```

7. Cross relations ord_p(2) = (q-1)/a and ord_q(2) = (p-1)/b with small a, b, for p != q < 20000. Each prime's order is tied to the other prime; check whether the solution set is finite or sporadic. (completed)

   ```
   344 [(11, 31, 3, 2, 10, 5), (19, 73, 4, 2, 18, 9), (29, 113, 4, 1, 28, 28), (31, 11, 2, 3, 5, 10), (37, 73, 2, 4, 36, 9), (37, 109, 3, 1, 36, 36), (53, 157, 3, 1, 52, 52), (59, 233, 4, 2, 58, 29), (73, 19, 2, 4, 9, 18), (73, 37, 4, 2, 9, 36), (97, 193, 4, 1, 48, 96), (97, 241, 5, 4, 48, 24), (101, 601, 6, 4, 100, 25), (103, 307, 6, 1, 51, 102), (109, 37, 1, 3, 36, 36), (113, 29, 1, 4, 28, 28), (149, 593, 4, 1, 148, 148), (157, 53, 1, 3, 52, 52), (157, 313, 6, 1, 52, 156), (167, 499, 6, 1, 83, 166), (193, 97, 1, 4, 96, 48), (229, 457, 6, 3, 76, 76), (233, 59, 2, 4, 29, 58), (241, 97, 4, 5, 24, 48), (271, 811, 6, 1, 135, 270), (293, 1753, 6, 2, 292, 146), (307, 103, 1, 6, 102, 51), (313, 157, 1, 6, 156, 52), (389, 1553, 4, 2, 388, 194), (443, 1327, 3, 2, 442, 221), (457, 229, 3, 6, 76, 76), (467, 1399, 3, 2, 466, 233), (487, 1459, 6, 1, 243, 486), (491, 1471, 3, 2, 490, 245), (499, 167, 1, 6, 166, 83), (593, 149, 1, 4, 148, 148), (601, 101, 4, 6, 25, 100), (613, 3061, 5, 3, 612, 204), (619, 2473, 4, 1, 618, 618), (661, 3301, 5, 1, 660, 660)]
   ```

8. ord_{pq}(2) = p+q extended to primes below 4000: list the solutions with o_p, o_q and residues, to look for a provable structural property such as 4 | p+q. Also list pairs with ord_{pq}(2) = o_p + o_q + c for c in -3..10 below 3000 (lcm-sum equations). (completed)

   ```
   6 [(5, 7, 4, 3, 4, 5, 7, 2), (7, 17, 3, 8, 0, 7, 1, 2), (23, 241, 11, 24, 0, 7, 1, 2), (257, 431, 16, 43, 0, 1, 7, 96), (571, 683, 114, 22, 6, 3, 3, 260), (1429, 3191, 84, 55, 4, 5, 7, 442)]
   -3 156 [(7, 13, 3, 12), (7, 19, 3, 18), (7, 37, 3, 36), (7, 61, 3, 60), (7, 67, 3, 66), (7, 73, 3, 9), (7, 79, 3, 39), (7, 97, 3, 48)]
   -2 302 [(3, 5, 2, 4), (3, 11, 2, 10), (3, 13, 2, 12), (3, 17, 2, 8), (3, 19, 2, 18), (3, 29, 2, 28), (3, 37, 2, 36), (3, 41, 2, 20)]
   -1 0 []
   0 0 []
   1 1 [(3, 7, 2, 3)]
   2 0 []
   3 1 [(3, 31, 2, 5)]
   4 1 [(13, 17, 12, 8)]
   5 3 [(3, 127, 2, 7), (5, 7, 4, 3), (11, 151, 10, 15)]
   6 2 [(5, 11, 4, 10), (13, 19, 12, 18)]
   7 3 [(3, 73, 2, 9), (7, 31, 3, 5), (43, 337, 14, 21)]
   ```

9. Relation between orders of 2 and 3 modulo pq: pairs with ord_{pq}(3) = 2*ord_{pq}(2), ord_{pq}(2)*ord_{pq}(3) = (p-1)(q-1), and ord_{pq}(2)+ord_{pq}(3) = p+q. Looking for sporadic sets. (completed)

   ```
   prod 118 [(5, 41, 20, 8), (5, 1181, 236, 20), (7, 13, 12, 6), (11, 31, 10, 30), (11, 61, 60, 10), (11, 151, 30, 50), (13, 241, 24, 120), (13, 577, 144, 48), (13, 673, 48, 168), (17, 41, 40, 16), (17, 257, 16, 256), (19, 37, 36, 18), (19, 109, 36, 54), (19, 757, 756, 18), (23, 67, 66, 22)]
   sum p+q 0 []
   sum p+q-2 65 [(7, 13, 12, 6), (11, 31, 10, 30), (11, 61, 60, 10), (17, 41, 40, 16), (17, 257, 16, 256), (19, 37, 36, 18), (19, 757, 756, 18), (23, 67, 66, 22), (23, 661, 660, 22), (29, 113, 28, 112), (31, 61, 60, 30), (31, 331, 30, 330), (41, 61, 60, 40), (41, 1181, 1180, 40), (43, 547, 546, 42)]
   ```

Conjectures that failed along the way:

- ord_{pq}(2)=p+q has no solutions in distinct odd primes p<q. (refuted by experiment 8: (5, 7, 4, 3, ...): lcm(4,3)=12=5+7; further solutions (7,17), (23,241), (257,431), (571,683), (1429,3191))
- Every exact linear identity ord_{pq}(2)=Ap+Bq+C with small coefficients has at most a handful of solutions, all with tiny p. (refuted by experiment 1: (0, 1, -1) 253 solutions, e.g. (3, 5), (3, 7), (3, 11), ...; also (0, 2, -2) 159 solutions)

## From the statement to the decisive move

_Retrospective explanation written by reviewers after the problem existed. It is not a record of how the problem was found._

Decisive observation: Writing the two orders as $gx,gy$ with $\gcd(x,y)=1$ turns the equation into $c=g((x-1)(y-1)-1)$. Negative $c$ then forces $-c$ to be itself an order of $2$ modulo a prime, and $c=2$ forces orders $\{4,6\}$. Both are killed by the single fact that no prime has order $6$, since $2^6-1=3^2\cdot7$.

Reviewer 1 on how a contestant could find it: The lcm identity follows immediately from the definition of order via CRT. The gcd parametrization is the reflex move for lcm(a,b) - a - b, and it shows at once that c < 0 forces one order to divide the other, giving c = -ord_p(2). The next question is which integers are orders of 2. A contestant who knows Zsigmondy recalls the 2^6 - 1 exception, and the exceptions then fall out by short casework. Constructions use the families (2d,3d) and (d,2d), plus a few small hand cases.

Reviewer 1's strongest objection to selection: All the depth sits in citing Zsigmondy/Bang as a black box. Without it the constructions for general c are out of reach. With it the problem is a routine parametrization plus casework, and the 'interesting' exceptional set is just an artifact of the single Zsigmondy exception k = 6. Contestants who don't know Zsigmondy are shut out rather than challenged, and those who do find it mechanical.

Reviewer 2 on how a contestant could find it: The lcm identity follows at once from the CRT characterisation of the order. Subtracting a + b from an lcm naturally suggests the gcd parametrisation, and factoring xy - x - y as (x-1)(y-1) - 1 is the standard move. A contestant then needs to know which integers are orders of 2 modulo primes. That calls for Zsigmondy. Checking 63 = 9·7 reveals that 6 is the lone exception, and this explains the odd excluded values.

Reviewer 2's strongest objection to selection: The problem's content is essentially Zsigmondy's theorem applied as a black box, followed by short casework. Once that theorem is invoked, little original insight remains. Some competitions also frown on Zsigmondy as heavy machinery, and without it the existence constructions (a prime with prescribed order 2c, 3c, m, 2m) are much harder. Either the problem is routine or it depends on a citation.
