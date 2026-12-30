"""Transit period search for Kepler long-cadence photometry (numpy + stdlib only).

Method (a box-least-squares style search, written from scratch):
  1. Detrend each quarter with a running median (1 day window) and clip outliers.
  2. Coarse search over frequency 0.5..2 cycles/day (periods 2..0.5 d) on the full
     baseline, scoring each trial period by the best box-shaped dip in the folded
     light curve: depth * sqrt(number of points in box).
  NOTE: the returned period is sensitive to the duration grid and detrending at the
        few-1e-6 d level; see the report accompanying this file.
  3. Refine the top coarse peaks with progressively finer grids, using finer phase
     bins, and return the period at the best refined peak.
"""
import numpy as np
from numpy.lib.stride_tricks import sliding_window_view

F_MIN, F_MAX = 0.5, 2.0          # cycles per day (periods 2 d .. 0.5 d)
DF_COARSE = 6e-5                 # ~ transit width / baseline, full-baseline coherent
N_CANDIDATES = 5
DURATIONS = (0.06, 0.07, 0.08, 0.09)   # trial transit durations in days (~1.4-2.2 h)
WINDOW_DAYS = 1.0                # detrending window


def _detrend(t, f, q):
    out = np.full(f.size, np.nan)
    for qq in np.unique(q):
        idx = np.where(q == qq)[0]
        o = idx[np.argsort(t[idx])]
        tt, ff = t[o], f[o]
        if tt.size < 5:
            out[o] = ff / np.median(ff) - 1.0
            continue
        cad = np.median(np.diff(tt))
        w = int(max(3, round(WINDOW_DAYS / cad)))
        if w % 2 == 0:
            w += 1
        fp = np.pad(ff, w // 2, mode="edge")
        med = np.median(sliding_window_view(fp, w), axis=1)
        out[o] = ff / med - 1.0
    return out


def _clip(x):
    mad = np.median(np.abs(x - np.median(x))) * 1.4826
    keep = np.abs(x - np.median(x)) < 6.0 * mad
    return keep


def _score(t, x, P, nb):
    """Best box-dip statistic (depth * sqrt(n_in)) over phase and trial durations."""
    y = t * (1.0 / P)
    ph = y - np.floor(y)
    k = np.minimum((ph * nb).astype(np.intp), nb - 1)
    S = np.bincount(k, weights=x, minlength=nb)
    C = np.bincount(k, minlength=nb).astype(float)
    cS = np.concatenate(([0.0], np.cumsum(np.concatenate((S, S)))))
    cC = np.concatenate(([0.0], np.cumsum(np.concatenate((C, C)))))
    mu = x.mean()
    best = 0.0
    for d in DURATIONS:
        w = int(max(1, round(d / P * nb)))
        if w >= nb:
            continue
        s_in = cS[w:w + nb] - cS[:nb]
        n_in = cC[w:w + nb] - cC[:nb]
        ok = n_in > 0
        if not np.any(ok):
            continue
        stat = -(s_in[ok] - n_in[ok] * mu) / np.sqrt(n_in[ok])
        best = max(best, float(stat.max()))
    return best


def _nbins(P, bin_days):
    return int(np.clip(round(P / bin_days), 100, 8000))


def _grid_scan(t, x, freqs, bin_days):
    scores = np.empty(freqs.size)
    for i, f in enumerate(freqs):
        P = 1.0 / f
        scores[i] = _score(t, x, P, _nbins(P, bin_days))
    return scores


def _local_peaks(freqs, scores, k, min_sep):
    order = np.argsort(scores)[::-1]
    chosen = []
    for i in order:
        if all(abs(freqs[i] - freqs[j]) > min_sep for j in chosen):
            chosen.append(i)
            if len(chosen) == k:
                break
    return [freqs[i] for i in chosen]


def find_period(time, flux, quarter):
    t = np.asarray(time, dtype=float)
    f = np.asarray(flux, dtype=float)
    q = np.asarray(quarter)
    good = np.isfinite(t) & np.isfinite(f)
    t, f, q = t[good], f[good], q[good]
    t = t - t.min()

    x = _detrend(t, f, q)
    good = np.isfinite(x)
    t, x = t[good], x[good]
    keep = _clip(x)
    t, x = t[keep], x[keep]
    x = x - x.mean()

    # 1. coarse full-baseline scan
    freqs = np.arange(F_MIN, F_MAX + 0.5 * DF_COARSE, DF_COARSE)
    coarse = _grid_scan(t, x, freqs, bin_days=0.004)
    cands = _local_peaks(freqs, coarse, N_CANDIDATES, min_sep=5e-4)

    # 2. refine each candidate on a finer grid with finer phase bins
    best_f, best_s = None, -np.inf
    for fc in cands:
        for half, step, bin_days in ((2e-4, 1e-6, 0.0008), (1.5e-6, 1e-8, 0.0003)):
            fg = np.arange(fc - half, fc + half + 0.5 * step, step)
            fg = fg[(fg >= F_MIN) & (fg <= F_MAX)]
            s = _grid_scan(t, x, fg, bin_days)
            i = int(np.argmax(s))
            fc = fg[i]
        if s[i] > best_s:
            best_s, best_f = s[i], fc
    return float(1.0 / best_f)
