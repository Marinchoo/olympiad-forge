"""Independent brute-force check of the claimed count for c-0149ec5331.
Board with n rows, m columns, two colours; along every row and every column the colour changes at most once."""
from itertools import product
from math import factorial

def lines(length):
    """All 0/1 sequences of the given length with at most one colour change."""
    out = set()
    for first in (0, 1):
        for cut in range(1, length + 1):          # first `cut` cells one colour, the rest the other
            out.add(tuple([first] * cut + [1 - first] * (length - cut)))
    return sorted(out)

def changes(seq):
    return sum(1 for a, b in zip(seq, seq[1:]) if a != b)

def count(n, m):
    rows = lines(m)
    assert len(rows) == 2 * m
    total = 0
    for board in product(rows, repeat=n):
        if all(changes([board[i][j] for i in range(n)]) <= 1 for j in range(m)):
            total += 1
    return total

def claimed(n, m):
    return 4 * factorial(m + n - 1) // (factorial(m - 1) * factorial(n - 1)) - 2 * m * n

bad = []
for n in range(1, 7):
    row = []
    for m in range(1, 7):
        if (2 * m) ** n > 3_000_000:
            row.append("  .")
            continue
        got, want = count(n, m), claimed(n, m)
        row.append(f"{got}" + ("" if got == want else f"!={want}"))
        if got != want:
            bad.append((n, m, got, want))
    print(f"n={n}:", "  ".join(row))
print("mismatches:", bad or "none")
print("square board formula 2n(C(2n,n)-n) agrees:", all(claimed(n, n) == 2 * n * (factorial(2 * n) // factorial(n) ** 2 - n) for n in range(1, 9)))
