"""Independent check of c-4d5f0f8489: least m such that equal parities of tr(A^k), k=1..m, force equality for all k."""
import itertools, sys

def mul(A, B, n):
    return tuple(tuple(sum(A[i][t] & B[t][j] for t in range(n)) & 1 for j in range(n)) for i in range(n))

def seq(A, n, K):
    out, P = [], A
    for _ in range(K):
        out.append(sum(P[i][i] for i in range(n)) & 1)
        P = mul(P, A, n)
    return tuple(out)

for n in range(1, int(sys.argv[1]) + 1):
    K = 6 * n + 24                       # long enough to see every difference among these matrices
    seqs = set()
    for bits in itertools.product((0, 1), repeat=n * n):
        A = tuple(tuple(bits[i * n:(i + 1) * n]) for i in range(n))
        seqs.add(seq(A, n, K))
    seqs = sorted(seqs)
    worst = 0
    for s, t in itertools.combinations(seqs, 2):
        first = next(k for k in range(K) if s[k] != t[k]) + 1    # first differing length k (1-based)
        worst = max(worst, first)
    print(f"n={n}: {len(seqs)} distinct parity sequences; least m = {worst}; claimed 2n-1 = {2 * n - 1}")
