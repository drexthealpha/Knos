"""Hidden check: two other orbits, a low one and a long oval one, against the first-order formula for the turn of an orbit
plane, dΩ/dt = -3/2 n J2 (Re/p)² cos i, within 2%, and the energy must stay the same to 1 part in 10 million."""

import math
import sys

import numpy as np
from solution import propagate

MU, RE, J2, DAY = 398600.0, 6378.137, 1.08263e-3, 86400.0

for name, a, e, degrees in (("low", RE + 420, 0.0, 51.6), ("oval", 12000.0, 0.2, 40.0)):
    i, r = math.radians(degrees), a * (1 - e)
    v = math.sqrt(MU * (1 + e) / r)
    start = np.array([r, 0.0, 0.0]), np.array([0.0, v * math.cos(i), v * math.sin(i)])
    t, s = (
        np.asarray(x, float) for x in propagate(*start, MU, RE, J2, 3 * DAY, 3 * 1440)
    )
    far = np.linalg.norm(s[:, :3], axis=1)
    energy = (
        (s[:, 3:] ** 2).sum(1) / 2
        - MU / far
        + MU * J2 * RE**2 * (3 * (s[:, 2] / far) ** 2 - 1) / (2 * far**3)
    )
    drift = abs(energy / energy[0] - 1).max()
    h = np.cross(s[:, :3], s[:, 3:])
    rate = np.polyfit(t / DAY, np.degrees(np.unwrap(np.arctan2(h[:, 0], -h[:, 1]))), 1)[
        0
    ]
    p = a * (1 - e * e)
    known = (
        math.degrees(-1.5 * math.sqrt(MU / a**3) * J2 * (RE / p) ** 2 * math.cos(i))
        * DAY
    )
    print(
        f"{name}: turns {rate:.4f} degrees a day, the formula {known:.4f}; energy off by {drift:.1e}"
    )
    if not (abs(rate / known - 1) <= 0.02 and drift < 1e-7):
        sys.exit(1)
