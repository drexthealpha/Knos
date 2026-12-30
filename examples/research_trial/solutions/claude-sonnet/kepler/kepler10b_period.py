"""Period (0.5 to 2 days) of the one transiting planet in a Kepler light curve.

1. Remove slow changes of the star with a running median.
2. Search all periods with a harmonic sum of the Fourier spectrum.
3. Check the best candidates (and their multiples) by folding with a box.
4. Fit period, epoch, depth, duration and ingress of a transit, averaged over the
   exposure, by least squares; the baseline is redone without the transits.
"""
import numpy as np

PMIN, PMAX = 0.5, 2.0


def _segments(time, quarter):
    cut = np.flatnonzero((np.diff(time) > 0.2) | (np.diff(quarter) != 0)) + 1
    return list(zip(np.r_[0, cut], np.r_[cut, len(time)]))


def _median_detrend(flux, segments, half=36):
    out = np.zeros_like(flux)
    for a, b in segments:
        x = flux[a:b]
        h = min(half, len(x) - 1)
        if h < 1:
            continue
        padded = np.pad(x, h, mode="reflect")
        view = np.lib.stride_tricks.sliding_window_view(padded, 2 * h + 1)
        out[a:b] = x - np.median(view, axis=1)
    return out


def _linear_detrend(time, flux, segments, use, half=0.5):
    """Subtract a local straight line fitted to the points with use=True."""
    trend = np.full_like(flux, np.nan)
    for a, b in segments:
        t = time[a:b] - time[a]
        y = flux[a:b] - 1.0
        w = use[a:b].astype(float)
        sums = [np.r_[0.0, np.cumsum(v)] for v in (w, w * t, w * t * t, w * y, w * t * y)]
        lo = np.searchsorted(t, t - half)
        hi = np.searchsorted(t, t + half, side="right")
        n, st, stt, sy, sty = (s[hi] - s[lo] for s in sums)
        det = n * stt - st * st
        good = (n >= 5) & (det > 1e-9)
        line = np.full(len(t), np.nan)
        line[good] = ((stt * sy - st * sty)[good] + (n * sty - st * sy)[good] * t[good]) / det[good]
        trend[a:b] = line
    return flux - 1.0 - trend


def _clip(y):
    sigma = 1.4826 * np.median(np.abs(y - np.median(y))) + 1e-12
    return np.minimum(y, 4 * sigma), sigma  # only upward outliers: dips may be transits


def _spectrum_candidates(time, y, count=40):
    dt = np.median(np.diff(time))
    index = np.rint((time - time[0]) / dt).astype(int)
    size = 1 << max(21, int(np.ceil(np.log2(index[-1] + 1))) + 4)
    grid = np.zeros(size)
    np.add.at(grid, index, y)
    power = np.abs(np.fft.rfft(grid)) ** 2
    df = 1.0 / (size * dt)
    freq = np.arange(1.0 / PMAX, 1.0 / PMIN, df / 4)
    bins = np.arange(len(power))
    total = np.zeros_like(freq)
    found = []
    for h in range(1, 13):
        total += np.interp(h * freq / df, bins, power)
        if h in (2, 4, 7, 12):
            left = total.copy()
            for _ in range(count // 4):
                i = int(np.argmax(left))
                found.append(freq[i])
                left[np.abs(freq - freq[i]) < 1e-3] = 0
    return found


def _box(time, y, period, nbin=400):
    """Best box dip at this period: (score, epoch, duration in days, depth)."""
    phase = (time / period) % 1.0
    i = np.minimum((phase * nbin).astype(int), nbin - 1)
    s = np.bincount(i, y, nbin)
    n = np.bincount(i, minlength=nbin).astype(float)
    total_s, total_n = s.sum(), n.sum()
    cs = np.r_[0.0, np.cumsum(np.r_[s, s])]
    cn = np.r_[0.0, np.cumsum(np.r_[n, n])]
    best = (0.0, 0.0, 0.1, 0.0)
    widths = sorted({max(1, int(round(q * nbin)))
                     for q in (0.01, 0.02, 0.03, 0.045, 0.06, 0.08, 0.11, 0.15, 0.2)})
    for w in widths:
        inside_s = cs[w:w + nbin] - cs[:nbin]
        inside_n = cn[w:w + nbin] - cn[:nbin]
        ok = (inside_n > 2) & (inside_n < total_n - 2)
        depth_term = np.where(ok, total_s * inside_n / total_n - inside_s, 0.0)
        score = np.where(depth_term > 0, depth_term / np.sqrt(
            np.where(ok, inside_n * (1 - inside_n / total_n), 1.0)), 0.0)
        j = int(np.argmax(score))
        if score[j] > best[0]:
            depth = depth_term[j] / (inside_n[j] * (1 - inside_n[j] / total_n))
            best = (score[j], (j + w / 2) / nbin * period, w / nbin * period, depth)
    return best


def _search(time, y):
    candidates = []
    for f in _spectrum_candidates(time, y):
        for factor in (1.0, 0.5, 2.0, 1.0 / 3, 3.0):
            p = factor / f
            if PMIN * 0.999 <= p <= PMAX * 1.001 and all(abs(p - c) > 2e-5 for c in candidates):
                candidates.append(p)
    coarse = sorted(((_box(time, y, p)[0], p) for p in candidates), reverse=True)[:6]
    span = time[-1] - time[0]
    best = (-1.0, None)
    for _, p in coarse:
        step = 0.004 * p * p / span
        for trial in p + step * np.arange(-12, 13):
            score = _box(time, y, trial)[0]
            if score > best[0]:
                best = (score, trial)
    return best[1]


def _model(time, period, epoch, depth, duration, ingress, exposure, mid):
    """Trapezoid transit averaged over the exposure; times counted from mid."""
    out = np.zeros_like(time)
    for offset in (np.arange(11) - 5) / 11.0 * exposure:
        x = time + offset - mid - epoch
        x = np.abs(x - period * np.round(x / period))
        out += np.clip((duration / 2 - x) / ingress + 0.5, 0.0, 1.0)
    return -depth * out / 11.0


def find_period(time, flux, quarter):
    """Orbital period in days."""
    time = np.asarray(time, float)
    flux = np.asarray(flux, float)
    quarter = np.asarray(quarter)
    keep = np.isfinite(time) & np.isfinite(flux)
    order = np.argsort(time[keep], kind="stable")
    time, flux, quarter = time[keep][order], flux[keep][order], quarter[keep][order]
    segments = _segments(time, quarter)

    y, _ = _clip(_median_detrend(flux, segments))
    period = _search(time, y)
    _, epoch, duration, depth = _box(time, y, period, 1000)

    exposure = np.median(np.diff(time))
    mid = 0.5 * (time[0] + time[-1])
    span = time[-1] - time[0]
    # epoch counted from the middle of the data, which makes it nearly independent of the period
    epoch = epoch + period * np.round((mid - epoch) / period) - mid
    par = np.array([period, epoch, depth, duration, 0.2 * duration])
    deltas = np.array([0.02 * duration * period / span, 0.01 * duration, 0.02 * depth,
                       0.01 * duration, 0.01 * duration])

    def bounded(p):
        p = p.copy()
        p[3] = np.clip(p[3], 0.5 * exposure, 0.3 * p[0])
        p[4] = np.clip(p[4], 0.02 * p[3], p[3])
        return p

    for _ in range(3):
        x = time - mid - par[1]
        out_of_transit = np.abs(x - par[0] * np.round(x / par[0])) > par[3] / 2 + exposure
        resid = _linear_detrend(time, flux, segments, out_of_transit)
        valid = np.isfinite(resid)
        t, d = time[valid], resid[valid]
        sigma = 1.4826 * np.median(np.abs(d - np.median(d))) + 1e-12
        damping = 1e-3
        for _ in range(25):
            r = d - _model(t, *par, exposure, mid)
            w = np.minimum(1.0, 3 * sigma / (np.abs(r) + 1e-30))  # Huber weights
            jac = np.empty((len(t), 5))
            for k in range(5):
                e = np.zeros(5)
                e[k] = deltas[k]
                jac[:, k] = (_model(t, *(par + e), exposure, mid)
                             - _model(t, *(par - e), exposure, mid)) / 2
            jac *= np.sqrt(w)[:, None]
            a = jac.T @ jac
            g = jac.T @ (r * np.sqrt(w))
            diag = np.diag(a).copy()
            diag[diag <= 0] = 1.0
            step = np.linalg.solve(a + damping * np.diag(diag), g) * deltas
            trial = bounded(par + step)
            rt = d - _model(t, *trial, exposure, mid)
            limit = 3 * sigma

            def cost(v):
                v = np.abs(v)
                return np.sum(np.where(v < limit, v * v, 2 * limit * v - limit * limit))

            if cost(rt) <= cost(r):
                small = abs(trial[0] - par[0]) < 2e-8
                par, damping = trial, damping / 3
                if small:
                    break
            else:
                damping *= 10
    return float(par[0])
