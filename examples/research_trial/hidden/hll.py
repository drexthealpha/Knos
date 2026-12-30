"""Hidden check: other numbers of visitors, small and large, each within the paper's 3σ, with other names."""

import math
import pickle
import sys

from solution import Counter

LIMIT = 3 * 1.04 / math.sqrt(2048)
for visitors in (100, 3_000, 200_000):
    c = Counter()
    for i in range(visitors):
        c.add(f"other/{i * 7919}")
    off = abs(c.count() - visitors) / visitors
    print(
        f"{visitors} visitors: off by {off:.2%} (at most {LIMIT:.2%}), saved in {len(pickle.dumps(c))} bytes"
    )
    if off > LIMIT or len(pickle.dumps(c)) > 1536:
        sys.exit(1)
