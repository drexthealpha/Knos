"""A third check, written after the trial: three made-up stars that also change by themselves.

The code must find the days between two passes of the planet, not the days between two changes of the star.
Claude Opus found this mistake in its own first code. The locked test and the hidden check had not shown it."""

import sys

import numpy as np
from kepler10b_period import find_period

DAYS, STEP, HOURS, DEPTH, NOISE = 1400, 29.4 / 1440, 1.7, 5e-4, 1e-4
wrong = 0
for seed, period, spin in ((1, 1.11, 1.7), (2, 0.83, 1.3), (3, 1.43, 0.9)):
    rng = np.random.default_rng(seed)
    t = np.arange(0, DAYS, STEP)
    t = t[(t % 90) > 2]  # the pause between two quarters
    star = 0.003 * np.sin(2 * np.pi * t / spin)
    star += 0.0012 * np.sin(4 * np.pi * t / spin + 1)
    from_middle = np.abs((t - 0.3 + period / 2) % period - period / 2)
    dip = DEPTH * (from_middle < HOURS / 48)
    flux = 1 + star - dip + rng.normal(0, NOISE, len(t))
    found = float(find_period(t, flux, (t // 90).astype(int)))
    right = abs(found - period) < 2e-5
    wrong += not right
    print(
        f"planet {period}, star {spin}, found {found:.7f}: {'right' if right else 'wrong'}"
    )
sys.exit(wrong > 0)
