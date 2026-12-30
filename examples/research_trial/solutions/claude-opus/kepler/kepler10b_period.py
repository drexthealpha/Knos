"""Period of a transiting planet (0.5 to 2 days) in a long, gappy brightness series.

1. Remove slow changes, quarter by quarter, with a sliding parabola that ignores dips and spikes.
2. Search every period for a box-shaped dip. The folded curve at each trial frequency f is built
   from the Fourier terms at f, 2f, 3f, ... which one FFT gives for all frequencies at once.
3. Fit a trapezoid, smeared by the exposure time, to the folded data at the best few periods and
   at half and twice each. A star's own regular changes make bumps as large as their dips, so the
   best bump counts against a dip. The highest score wins.
4. Redo step 1 with the winner's transits left out, and fit on ever finer period grids.
"""
import numpy as np

P_MIN, P_MAX = 0.5, 2.0
HARMONICS, PHASES = 32, 128
BOXES = (2, 3, 4, 6, 8, 12, 16, 24)       # box widths, in 1/128 of a period
WINDOWS = (1.0, 0.5, 0.25)                # full width in days of the sliding parabola


def _mad(x):
    return 1.4826 * np.median(np.abs(x - np.median(x))) if len(x) else 0.0


def _clean(time, flux, quarter):
    t, y, q = (np.asarray(a, float).ravel() for a in (time, flux, quarter))
    ok = np.isfinite(t) & np.isfinite(y) & np.isfinite(q)
    t, y, q = t[ok], y[ok], q[ok]
    order = np.argsort(t, kind="stable")
    t, y, q = t[order], y[order], q[order]
    if len(t) < 50:
        raise ValueError("too few measurements")
    step = np.diff(t)
    dt = float(np.median(step[step > 0]))
    if dt < 0.006:                        # faster than 9 minutes: average to 15 minutes
        dt = 15.0 / 1440
        key = np.floor((t - t[0]) / dt)
        new = np.r_[True, (np.diff(key) != 0) | (np.diff(q) != 0)]
        i = np.cumsum(new) - 1
        n = np.bincount(i)
        t, y, q = np.bincount(i, t) / n, np.bincount(i, y) / n, q[new]
    return t, y, q, dt


def _smooth(y, use, cell, size, half):
    """Sliding least-squares parabola, on the cadence grid, through the points in `use`."""
    k = np.arange(-half, half + 1) / half
    taper = (1 - np.abs(k * half / (half + 1)) ** 3) ** 3
    w = np.bincount(cell, use.astype(float), size)
    wy = np.bincount(cell, use * y, size)

    def moment(a, power):                 # sum over the window of a * k**power
        full = np.convolve(a, (taper * k ** power)[::-1])
        return full[half:half + size][cell]

    s = [moment(w, p) for p in range(5)]
    b = np.stack([moment(wy, p) for p in range(3)], axis=1)
    a = np.stack([np.stack([s[i + j] for j in range(3)], axis=1) for i in range(3)], axis=1)
    a[:, [0, 1, 2], [0, 1, 2]] += np.array([1e-9, 1e-4, 1e-4]) * (s[0][:, None] + 1e-3)
    return np.linalg.solve(a, b[..., None])[:, 0, 0]


def _flatten(t, y, q, dt, window, transit=None):
    """Return brightness minus its slow part, and weights (1 / variance; 0 for bad points)."""
    flat, weight = np.zeros_like(y), np.zeros_like(y)
    half = max(3, int(round(window / 2 / dt)))
    for name in np.unique(q):
        i = np.flatnonzero(q == name)
        if len(i) < 10:
            continue
        level = np.median(y[i])
        level = level if level > 0 else 1.0
        yi = y[i] / level - 1.0
        cell = np.round((t[i] - t[i[0]]) / dt).astype(int)
        size = int(cell.max()) + 1
        base = np.ones(len(i), bool) if transit is None else ~transit[i]
        # Start without points far from their neighbours' median, so that deep dips do not pull.
        pad = np.pad(yi, half, mode="reflect") if len(yi) > half else np.pad(yi, half, mode="edge")
        middle = np.median(np.lib.stride_tricks.sliding_window_view(pad, 2 * half + 1), axis=1)
        r = yi - middle
        use = base & (np.abs(r) < 4 * _mad(r) + 1e-12)
        for _ in range(4):
            r = yi - _smooth(yi, use, cell, size, half)
            sigma = _mad(r[use]) + 1e-12
            new = base & (r < 3.5 * sigma) & (r > -3.0 * sigma)
            if np.array_equal(new, use):
                break
            use = new
        r = yi - _smooth(yi, use, cell, size, half)
        sigma = max(_mad(r[base]), 1e-9)
        good = r < 5 * sigma
        # Single low points between normal ones are glitches, unless they are as many as transits.
        low = r < -6 * sigma
        lone = low.copy()
        lone[1:] &= r[:-1] > -2.5 * sigma
        lone[:-1] &= r[1:] > -2.5 * sigma
        if lone.sum() < 0.003 * len(i):
            good &= ~lone
        flat[i], weight[i] = r, good / sigma ** 2
    return flat, weight


def _search(t, x, w, dt):
    """Strength of the best box-shaped dip at each trial frequency."""
    middle = 0.5 * (t[0] + t[-1])
    span = max(t[-1] - t[0], 1.0)
    x = x - np.sum(w * x) / np.sum(w)
    total = np.sum(w)
    bin_ = min(dt / 3, 0.007)
    n = 1 << int(np.ceil(np.log2(12 * span / bin_)))
    cell = np.round((t - middle) / bin_).astype(int) % n
    fx = np.fft.rfft(np.bincount(cell, w * x, n))
    fw = np.fft.rfft(np.bincount(cell, w, n)) / total
    df = 1.0 / (n * bin_)
    freq = np.arange(1 / (P_MAX * 1.005), 1 / (P_MIN * 0.995), 0.025 / span)
    k = np.arange(HARMONICS + 1)
    power = np.empty(len(freq))
    for lo in range(0, len(freq), 4096):
        at = freq[lo:lo + 4096, None] * k / df
        j = at.astype(int)
        part = at - j
        px = np.fft.irfft(fx[j] * (1 - part) + fx[j + 1] * part, PHASES, axis=1)
        pw = np.fft.irfft(fw[j] * (1 - part) + fw[j + 1] * part, PHASES, axis=1)
        widest = BOXES[-1]
        cx = np.cumsum(np.hstack([np.zeros((len(px), 1)), px, px[:, :widest]]), axis=1)
        cw = np.cumsum(np.hstack([np.zeros((len(pw), 1)), pw, pw[:, :widest]]), axis=1)
        best = np.zeros(len(px))
        for b in BOXES:
            s = cx[:, b:b + PHASES] - cx[:, :PHASES]
            r = np.clip(cw[:, b:b + PHASES] - cw[:, :PHASES], 0.4 * b / PHASES, 0.9)
            best = np.maximum(best, np.max(np.where(s < 0, s * s / (r * (1 - r)), 0), axis=1))
        power[lo:lo + 4096] = best / total
    return freq, power


def _peaks(freq, power, span, count):
    """The strongest separate peaks, above the general level around them."""
    n = max(8, len(freq) // 60)
    edge = np.linspace(0, len(freq), len(freq) // n + 1).astype(int)
    level = [np.median(power[a:b]) for a, b in zip(edge[:-1], edge[1:])]
    excess = power - np.interp(freq, freq[(edge[:-1] + edge[1:]) // 2], level)
    found = []
    for _ in range(count):
        i = int(np.argmax(excess))
        if not np.isfinite(excess[i]):
            break
        found.append(freq[i])
        excess[np.abs(freq - freq[i]) < 3.0 / span] = -np.inf
    return found


def _templates(period, dt, bins, fine):
    """Trapezoids of depth 1 centred on phase 0, smeared over one exposure."""
    phase = (np.arange(bins) + bins // 2) % bins - bins // 2
    hours = np.abs(phase) * period / bins
    longest = 0.3 * period
    spread = np.linspace(-0.5, 0.5, 9) * dt
    out = []
    for full in np.geomspace(0.02, longest, 22 if fine else 11):
        for slope in ((0.08, 0.25, 0.5) if fine else (0.15,)):
            ramp = slope * full
            m = [np.clip((full / 2 - np.abs(phase * period / bins + s)) / ramp, 0, 1) for s in spread]
            out.append(np.mean(m, axis=0))
    out = np.array(out)
    return out, np.conj(np.fft.rfft(out)), np.conj(np.fft.rfft(out ** 2)), hours


def _fit(t, x, w, period, templates, bins):
    """Best chi-square gain at this period, its template number and phase, and its score.

    The score is the gain of the best dip less that of the best bump."""
    _, m1, m2, _ = templates
    cell = (np.round(t / period * bins).astype(np.int64)) % bins
    a, b = np.bincount(cell, w * x, bins), np.bincount(cell, w, bins)
    fa, fb = np.fft.rfft(a), np.fft.rfft(b)
    total = b.sum()
    wm = np.fft.irfft(fb * m1, bins)
    top = np.fft.irfft(fa * m1, bins) - wm * a.sum() / total
    bottom = np.fft.irfft(fb * m2, bins) - wm ** 2 / total
    floor = 0.2 * np.median(bottom, axis=1, keepdims=True) + 1e-300
    both = top ** 2 / np.maximum(bottom, floor)
    gain = np.where(top < 0, both, 0)
    i = int(np.argmax(gain))
    return gain.flat[i], i // bins, i % bins, gain.flat[i] - np.max(both - gain)


def _scan(t, x, w, dt, centre, half, points, bins, fine):
    templates = _templates(centre, dt, bins, fine)
    grid = np.linspace(centre - half, centre + half, points)
    fits = [_fit(t, x, w, p, templates, bins) for p in grid]
    gain = np.array([f[0] for f in fits])
    i = int(np.argmax(gain))
    return grid, gain, grid[i], fits[i], templates


def _transits(t, period, fit, templates, bins, dt):
    """Points in or next to a transit."""
    shape, hours = templates[0][fit[1]], templates[3]
    reach = hours[shape > 0].max() + 0.5 * dt
    away = (t / period - fit[2] / bins + 0.5) % 1.0 - 0.5
    return np.abs(away) * period < min(reach, 0.2 * period)


def find_period(time, flux, quarter):
    """Period in days, as a float, of the one planet that passes in front of the star."""
    t, y, q, dt = _clean(time, flux, quarter)
    span = max(t[-1] - t[0], 1.0)
    clock = t - 0.5 * (t[0] + t[-1])

    # Choose period and window before any transit is left out of the smoothing: under a long
    # gap the parabola is a guess, which would favour false, long transits.
    best = None
    for window in WINDOWS:
        x, w = _flatten(t, y, q, dt, window)
        freq, power = _search(t, x, w, dt)
        tried = []
        for f in _peaks(freq, power, span, 3):
            for g in (f, f / 2, 2 * f):
                near = any(abs(g - other) < 2.0 / span for other in tried)
                if near or not P_MIN * 0.995 <= 1 / g <= P_MAX * 1.005:
                    continue
                tried.append(g)
                half = 0.06 / span / g ** 2
                _, _, p, fit, shapes = _scan(clock, x, w, dt, 1 / g, half, 25, 512, False)
                if best is None or fit[3] > best[0]:
                    best = (fit[3], p, half, window, _transits(clock, p, fit, shapes, 512, dt))

    _, p, half, window, mask = best
    half /= 4
    x, w = _flatten(t, y, q, dt, window, mask)
    for _ in range(8):                     # zoom until the grid resolves the peak
        grid, gain, p, _, _ = _scan(clock, x, w, dt, p, half, 41, 2048, True)
        inside = gain > gain.max() - 9
        if inside.sum() >= 13:
            break
        half = max(1.6 * np.abs(grid[inside] - p).max(), 3 * (grid[1] - grid[0]))
    chance = np.exp(0.5 * (gain - gain.max()))
    return float(np.sum(chance * grid) / np.sum(chance))
