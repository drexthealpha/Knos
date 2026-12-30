"""Hidden check: two made-up stars with one planet each, whose periods we put in. The locked test knows one star only."""

import sys
import time

import numpy as np
from kepler10b_period import find_period

DAYS, STEP, DEPTH, NOISE, HOURS = 1400, 29.4 / 1440, 150e-6, 60e-6, 1.8

for seed, period in ((1, 1.3172046), (2, 0.6213907)):
    rng = np.random.default_rng(seed)
    t = np.arange(0, DAYS, STEP)
    t = t[(t % 90) > 2]  # the pause between two quarters
    quarter = (t // 90).astype(int)
    flux = 1 + rng.normal(0, NOISE, len(t))
    phase = (t - rng.uniform(0, period) + period / 2) % period - period / 2
    flux[abs(phase) < HOURS / 48] -= DEPTH
    began = time.perf_counter()
    found = float(find_period(t, flux, quarter))
    print(
        f"put in {period:.7f} days, found {found:.7f}, in {time.perf_counter() - began:.0f} s"
    )
    if not abs(found - period) <= 3e-5:
        sys.exit(1)
