"""Hidden check: other numbers of buckets. From n to n + 1, one key in n + 1 must move, and only to the new bucket."""

import hashlib
import math
import sys

from solution import bucket

KEYS = 50_000
keys = [
    int.from_bytes(hashlib.sha256(f"other-{i}".encode()).digest()[:8], "big")
    for i in range(KEYS)
]
for n in (1, 2, 99, 1000):
    before, after = [bucket(k, n) for k in keys], [bucket(k, n + 1) for k in keys]
    moved = [new for old, new in zip(before, after) if old != new]
    share, luck = 1 / (n + 1), 4 * math.sqrt(n / (n + 1) ** 2 / KEYS)
    print(
        f"{n} to {n + 1}: {len(moved) / KEYS:.2%} moved, {share:.2%} must (within {luck:.2%})"
    )
    in_range = all(0 <= b < n for b in before) and all(0 <= b <= n for b in after)
    if {*moved} != {n} or abs(len(moved) / KEYS - share) > luck or not in_range:
        sys.exit(1)
