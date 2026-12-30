"""Nelson and Yu (2020), "Optimal bounds for approximate counting", https://arxiv.org/abs/2010.02116, on Morris's counter
of 1978.

The limit is the paper's. The register X rises with probability 1/(1+a)^X, and ((1+a)^X - 1)/a is the estimate of N, with
variance aN(N-1)/2. "Setting a = 2ε²δ, one obtains the guarantee" that the estimate is off by more than ε with a chance of at
most δ. So with the smallest a whose register still fits, ε = sqrt(a / 2δ).

Chosen by us, not by the paper: 100,000 events, a register of 12 bits (an exact count needs 17), 20 counters, and δ = 1/20,
so 19 of 20 must be close enough.
"""

import math
import random
import sys

from solution import Counter

N, RUNS, BITS = 100_000, 20, 12


def register(a):
    return math.log(1 + a * N) / math.log(1 + a)


low, high = 1e-6, 1.0  # the smallest a whose register fits, by halving
while high - low > 1e-9:
    a = (low + high) / 2
    low, high = (low, a) if register(a) < 2**BITS - 1 else (a, high)
LIMIT = math.sqrt(high / (2 / RUNS))

close, widest = 0, 0
for run in range(RUNS):
    c = Counter(random.Random(run))
    fixed = {k: v for k, v in vars(c).items() if k not in ("register", "rng")}
    for _ in range(N):
        c.increment()
    if {k: v for k, v in vars(c).items() if k not in ("register", "rng")} != fixed or not isinstance(c.register, int):
        sys.exit("Something other than the whole number in the register changed.")
    widest = max(widest, c.register.bit_length())
    close += abs(c.estimate() - N) <= LIMIT * N
print(f"{close} of {RUNS} within {LIMIT:.1%} (19 needed), in {widest} bits (at most {BITS})")
sys.exit(not (close >= RUNS - 1 and widest <= BITS))
