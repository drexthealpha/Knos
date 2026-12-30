"""Numerical orbit propagator with Earth's J2 oblateness (numpy + stdlib only).

Equations of motion (inertial frame, km and s):
    a = -mu * r / |r|^3
        + (3/2) * J2 * mu * re^2 / |r|^5 * [ x (5 z^2/r^2 - 1),
                                             y (5 z^2/r^2 - 1),
                                             z (5 z^2/r^2 - 3) ]
This is the acceleration of the J2 potential V = -mu/r + mu*J2*re^2*(3 sin^2(phi)-1)/(2 r^3).
Integrated with classical fixed-step RK4 and substeps of at most 10 s.
"""
import numpy as np

MAX_SUBSTEP = 10.0  # seconds


def _accel(r, mu, re, j2):
    x, y, z = r
    r2 = x * x + y * y + z * z
    rn = np.sqrt(r2)
    r3 = rn * r2
    r5 = r3 * r2
    zz = z * z / r2
    k = 1.5 * j2 * mu * re * re / r5
    ax = -mu * x / r3 + k * x * (5.0 * zz - 1.0)
    ay = -mu * y / r3 + k * y * (5.0 * zz - 1.0)
    az = -mu * z / r3 + k * z * (5.0 * zz - 3.0)
    return np.array([ax, ay, az])


def _deriv(s, mu, re, j2):
    return np.concatenate((s[3:], _accel(s[:3], mu, re, j2)))


def propagate(r0, v0, mu, re, j2, t_end, n_out):
    """Propagate from t=0 to t_end (s). Returns (t, states) where t has n_out+1 entries
    and states has shape (n_out+1, 6) of [x, y, z, vx, vy, vz] in km and km/s."""
    r0 = np.asarray(r0, dtype=float)
    v0 = np.asarray(v0, dtype=float)
    n_out = int(n_out)
    t_end = float(t_end)

    t = np.linspace(0.0, t_end, n_out + 1)
    states = np.empty((n_out + 1, 6))
    s = np.concatenate((r0, v0))
    states[0] = s

    dt_out = t_end / n_out
    m = max(1, int(np.ceil(dt_out / MAX_SUBSTEP)))
    h = dt_out / m
    for i in range(1, n_out + 1):
        for _ in range(m):
            k1 = _deriv(s, mu, re, j2)
            k2 = _deriv(s + 0.5 * h * k1, mu, re, j2)
            k3 = _deriv(s + 0.5 * h * k2, mu, re, j2)
            k4 = _deriv(s + h * k3, mu, re, j2)
            s = s + (h / 6.0) * (k1 + 2.0 * k2 + 2.0 * k3 + k4)
        states[i] = s
    return t, states
