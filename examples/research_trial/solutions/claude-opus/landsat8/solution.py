"""Orbit around an oblate Earth (point mass plus J2), integrated with Taylor series.

Each step expands position in powers of time to order K, using exact recurrences for the
equations of motion. The step length comes from the size of the last coefficients, so it adapts
to the orbit (short at perigee, long at apogee) and does not depend on n_out: the outputs are
read from the same series, at the integrator's own accuracy.
"""

import math
from operator import mul

import numpy as np

K = 24          # order of the series
TOL = 1e-17     # size of the last terms relative to position and velocity


def _conv(a, b, k):
    """Coefficient k of the product of two series."""
    return sum(map(mul, a[:k + 1], b[k::-1]))


def _series(state, c):
    """Taylor coefficients of x, y, z. Units: mu = 1; c = 1.5 * J2 * re**2."""
    x, y, z = [state[0], state[3]], [state[1], state[4]], [state[2], state[5]]
    s, zz, p, w, b, u, d = [], [], [], [], [], [], []
    for k in range(K - 1):
        zz.append(_conv(z, z, k))
        s.append(_conv(x, x, k) + _conv(y, y, k) + zz[k])            # r^2
        if k == 0:
            s0 = s[0]
            p.append(s0 ** -1.5)                                     # r^-3
            w.append(1.0 / s0)                                       # r^-2
        else:
            p.append(-sum((k + 0.5 * j) * s[j] * p[k - j] for j in range(1, k + 1)) / (k * s0))
            w.append(-sum(map(mul, s[1:k + 1], w[k - 1::-1])) / s0)
        b.append(c * _conv(p, w, k))                                 # c r^-5
        u.append(_conv(zz, w, k))                                    # (z/r)^2
        d.append(p[k] + b[k] - 5.0 * _conv(b, u, k))
        f = -1.0 / ((k + 1) * (k + 2))
        x.append(f * _conv(x, d, k))
        y.append(f * _conv(y, d, k))
        z.append(f * (_conv(z, d, k) + 2.0 * _conv(z, b, k)))
    return x, y, z


def _step_length(q):
    size = math.sqrt(sum(a[0] ** 2 for a in q))
    speed = math.sqrt(sum(a[1] ** 2 for a in q))
    h = math.inf
    for k in (K - 1, K):
        last = math.sqrt(sum(a[k] ** 2 for a in q))
        if last > 0.0:
            h = min(h, (TOL * size / last) ** (1.0 / k))
            if speed > 0.0:
                h = min(h, (TOL * speed / (k * last)) ** (1.0 / (k - 1)))
    return h


def propagate(r0, v0, mu, re, j2, t_end, n_out):
    """Follow a satellite from position r0 (km) and velocity v0 (km/s) for t_end seconds.

    The z axis is the Earth's axis; mu in km^3/s^2, re in km. Returns (t, states): n_out + 1
    evenly spaced times from 0 to t_end, and for each a row x, y, z, vx, vy, vz.
    A negative t_end goes back in time.
    """
    start = np.concatenate([np.asarray(r0, float).ravel(), np.asarray(v0, float).ravel()])
    n_out = int(n_out)
    if start.shape != (6,) or not np.all(np.isfinite(start)):
        raise ValueError("r0 and v0 must be three finite numbers each")
    if n_out < 1:
        raise ValueError("n_out must be at least 1")
    length = float(np.linalg.norm(start[:3]))
    if length == 0.0 or mu <= 0.0:
        raise ValueError("r0 must not be the Earth's centre, and mu must be positive")

    # Work in units of the first distance, with mu = 1.
    second = math.sqrt(length ** 3 / mu)
    scale = np.array([length] * 3 + [length / second] * 3)
    c = 1.5 * j2 * (re / length) ** 2
    t = np.linspace(0.0, float(t_end), n_out + 1)
    sign = -1.0 if t_end < 0 else 1.0
    tau = np.abs(t) / second
    end = float(tau[-1])

    out = np.empty((n_out + 1, 6))
    state = (start / scale * np.array([1.0] * 3 + [sign] * 3)).tolist()
    now, lost, done = 0.0, 0.0, 0         # `lost` keeps the rounding error of the clock
    orders = np.arange(1, K + 1)
    while done <= n_out:
        q = _series(state, c)
        h = _step_length(q)
        if not h > 1e-13 * max(1.0, now):
            raise ArithmeticError("the path runs into the Earth's centre")
        last = now + h >= end
        upto = n_out + 1 if last else int(np.searchsorted(tau, now + h, side="left"))
        if upto > done:
            coef = np.array(q)
            dt = (tau[done:upto] - now) + lost
            pos = np.zeros((3, upto - done))
            vel = np.zeros((3, upto - done))
            for k in range(K, -1, -1):
                pos = pos * dt + coef[:, k:k + 1]
            for k in orders[::-1]:
                vel = vel * dt + k * coef[:, k:k + 1]
            out[done:upto, :3], out[done:upto, 3:] = pos.T, vel.T
            done = upto
        if last:
            break
        new = []
        for a in q:
            total = 0.0
            for k in range(K, 0, -1):
                total = total * h + a[k]
            new.append(a[0] + h * total)
        for a in q:
            total = 0.0
            for k in range(K, 0, -1):
                total = total * h + k * a[k]
            new.append(total)
        state = new
        add = h - lost
        following = now + add
        lost = (following - now) - add
        now = following
    out[:, 3:] *= sign
    out *= scale
    out[0] = start
    return t, out
