"""Lamping and Veach (2014), "A Fast, Minimal Memory, Consistent Hash Algorithm", https://arxiv.org/abs/1406.2294: "jump
consistent hash requires no storage", divides the keys evenly, and moves only the keys that must move.

What must move from 10 to 11 buckets is 1 key in 11, all to the new bucket. Every bucket should hold 1 key in 11.

Chosen by us, not by the paper: 100,000 keys, and four standard deviations for the luck of that many draws.
"""

import hashlib
import math
import sys

from solution import bucket

KEYS = 100_000
SHARE, LUCK = 1 / 11, 4 * math.sqrt(1 / 11 * 10 / 11 / KEYS)
keys = [int.from_bytes(hashlib.sha256(f"key-{i}".encode()).digest()[:8], "big") for i in range(KEYS)]
before, after = [bucket(k, 10) for k in keys], [bucket(k, 11) for k in keys]
if before != [bucket(k, 10) for k in keys] or {*before} != {*range(10)} or {*after} != {*range(11)}:
    sys.exit("The same key went to two buckets, or a bucket is empty or not there.")
moved = [new for old, new in zip(before, after) if old != new]
off = max(abs(after.count(b) / KEYS - SHARE) for b in range(11))
print(f"{len(moved) / KEYS:.2%} moved, {SHARE:.2%} must; a bucket is off by at most {off:.2%} (at most {LUCK:.2%})")
sys.exit(not ({*moved} == {10} and abs(len(moved) / KEYS - SHARE) <= LUCK and off <= LUCK))
