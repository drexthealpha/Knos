"""Graf and Lemire (2020), "Xor Filters: Faster and Smaller Than Bloom and Cuckoo Filters", https://arxiv.org/abs/1912.08258.

The limits are the paper's. A filter for a set S has "c = ⌊1.23 · |S|⌋ + 32" places, of 8 bits each here. A key that is not
in the set is taken for one with a chance of 1/2^8, 0.39%.

Chosen by us, not by the paper: 50,000 keys, 200,000 others, 200 bytes for the way Python saves an object, and three
standard deviations for the luck of 200,000 draws.
"""

import hashlib
import math
import pickle
import sys

from solution import Filter

N, OTHERS, CHANCE = 50_000, 200_000, 1 / 2**8
BYTES = math.floor(1.23 * N) + 32 + 200
LIMIT = CHANCE + 3 * math.sqrt(CHANCE * (1 - CHANCE) / OTHERS)


def key(text):
    return int.from_bytes(hashlib.sha256(text.encode()).digest()[:8], "big")


members = [key(f"member-{i}") for i in range(N)]
f = Filter(members)
missed = sum(not f.contains(k) for k in members)
wrong = sum(f.contains(key(f"other-{i}")) for i in range(OTHERS)) / OTHERS
size = len(pickle.dumps(f))
print(f"missed {missed}, wrong yes {wrong:.3%} (at most {LIMIT:.3%}), {size:,} bytes (at most {BYTES:,})")
sys.exit(not (missed == 0 and wrong <= LIMIT and size <= BYTES))
