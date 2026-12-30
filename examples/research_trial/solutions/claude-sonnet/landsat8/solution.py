"""Orbit propagator with point-mass gravity and J2 (Earth's flattening).

Integrator: Gragg-Bulirsch-Stoer extrapolation with adaptive step, so that it
works for low circular orbits as well as very eccentric ones. z is the Earth's
axis. Units: km and seconds.
"""
import math

import numpy as np

_SEQ = (2, 4, 6, 8, 10, 12, 14, 16)
_TOL = 1e-12  # allowed relative error of one step


def propagate(r0, v0, mu, re, j2, t_end, n_out):
    """Return (t, states): n_out + 1 times and rows [x, y, z, vx, vy, vz]."""
    k = 1.5 * j2 * mu * re * re

    def acc(x, y, z):
        r2 = x * x + y * y + z * z
        r = math.sqrt(r2)
        a = -mu / (r2 * r)
        b = k / (r2 * r2 * r)
        s = 5.0 * z * z / r2
        c = a + b * (s - 1.0)
        return c * x, c * y, (a + b * (s - 3.0)) * z

    def midpoint(y, a0, h, n):
        """Stoermer form of the modified midpoint rule with n substeps."""
        d = h / n
        x, yy, z, u, v, w = y
        du = d * (u + 0.5 * d * a0[0])
        dv = d * (v + 0.5 * d * a0[1])
        dw = d * (w + 0.5 * d * a0[2])
        for _ in range(n - 1):
            x += du
            yy += dv
            z += dw
            ax, ay, az = acc(x, yy, z)
            du += d * d * ax
            dv += d * d * ay
            dw += d * d * az
        x += du
        yy += dv
        z += dw
        ax, ay, az = acc(x, yy, z)
        return [x, yy, z, du / d + 0.5 * d * ax, dv / d + 0.5 * d * ay,
                dw / d + 0.5 * d * az]

    def step(y, a0, h):
        """Try one step. Return (new state or None, factor for the next step)."""
        rs = math.sqrt(y[0] ** 2 + y[1] ** 2 + y[2] ** 2)
        vs = math.sqrt(y[3] ** 2 + y[4] ** 2 + y[5] ** 2) + math.sqrt(mu / rs) * 1e-3
        table = []
        for i, n in enumerate(_SEQ):
            row = [midpoint(y, a0, h, n)]
            for j in range(1, i + 1):
                f = (n / _SEQ[i - j]) ** 2 - 1.0
                row.append([p + (p - q) / f for p, q in zip(row[j - 1], table[i - 1][j - 1])])
            table.append(row)
            if i >= 2:
                e = [abs(p - q) for p, q in zip(row[i], row[i - 1])]
                err = max(max(e[:3]) / rs, max(e[3:]) / vs) / _TOL
                if err <= 1.0:
                    grow = 1.6 if i <= 4 else (1.0 if i == 5 else 0.7)
                    return row[i], grow
        return None, 0.5

    n_out = int(n_out)
    t = np.linspace(0.0, float(t_end), n_out + 1)
    states = np.empty((n_out + 1, 6))
    y = [float(c) for c in r0] + [float(c) for c in v0]
    states[0] = y
    now = 0.0
    r = math.sqrt(sum(c * c for c in y[:3]))
    h = math.copysign(0.02 * math.sqrt(r ** 3 / mu), t_end)
    a0 = acc(*y[:3])
    for i in range(1, n_out + 1):
        target = float(t[i])
        while now != target:
            left = target - now
            last = abs(h) >= abs(left)
            use = left if last else h
            new, factor = step(y, a0, use)
            if new is None:
                h = use * factor
                if now + h == now:
                    raise ArithmeticError("step size vanished (orbit through the centre?)")
                continue
            y = new
            a0 = acc(*y[:3])
            now = target if last else now + use
            # a step cut short to hit an output time must not shrink the next one
            if not last or factor < 1.0:
                h = use * factor
            elif abs(use * factor) > abs(h):
                h = use * factor
        states[i] = y
    return t, states
