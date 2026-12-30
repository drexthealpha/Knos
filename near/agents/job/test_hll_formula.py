"""Flajolet, Fusy, Gandouet and Meunier (2007), "HyperLogLog: the analysis of a near-optimal cardinality estimation
algorithm", https://doi.org/10.46298/dmtcs.3545.

The limits are the paper's. Memory: "a typical accuracy of 2% using 1.5kB (kilobyte) of storage", with m = 2048. Accuracy:
the standard error is 1.04 / sqrt(m), and estimates "are expected to be within σ, 2σ, 3σ of the exact count in
respectively 65%, 95%, 99% of all the cases". This test uses 3σ, 6.9%.

Chosen by us, not by the paper: 5 streams of 30,000 different visitors, each seen twice.
"""

import math
import pickle
import sys

from solution import Counter

VISITORS, LIMIT = 30_000, 3 * 1.04 / math.sqrt(2048)

worst, size = 0.0, 0
for stream in range(5):
    c = Counter()
    for i in [*range(VISITORS)] * 2:
        c.add(f"visitor-{stream}-{i}")
    worst = max(worst, abs(c.count() - VISITORS) / VISITORS)
    size = max(size, len(pickle.dumps(c)))
print(f"off by at most {worst:.2%} (the paper: {LIMIT:.2%}), saved in {size:,} bytes (the paper: 1,536)")
sys.exit(not (worst <= LIMIT and size <= 1536))
