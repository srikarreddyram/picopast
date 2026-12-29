"""Two regressions and one balance (``docs/paper/analysis_plan.md``, sections 5 and 6).

Every comparison is made inside one ocean and one 8-day period: both sides of a regression are taken as differences from the ocean's
mean of that period. Sums are kept per year, so an interval only needs the years to be drawn again.

Arrays have periods on the first axis and cells on the second. ``near`` holds the distance (km) of the nearest approach of any storm
during the period, infinite where none came within 500 km.
"""

from __future__ import annotations

import numpy as np

RINGS = (100.0, 200.0, 300.0)
FAR_KM = 500.0
LAGS = 9                                        # periods 0 to 8 after the passage: 72 days
MIN_CELLS = 100                                 # an ocean needs this many values in a period to be compared
N_BOOT, SEED = 2000, 0


def ring_of(near: np.ndarray, rings=RINGS) -> np.ndarray:
    """0, 1, 2 for the ring of the nearest approach, -1 where no storm came that near."""
    r = np.searchsorted(rings, near, side="right").astype(np.int8)
    r[r == len(rings)] = -1
    return r


def running(flag: np.ndarray) -> np.ndarray:
    """Sums from the start, one row longer than the calendar: periods i to j (both in) hold ``c[j + 1] - c[i]``."""
    return np.concatenate([np.zeros((1, flag.shape[1]), np.int16), np.cumsum(flag, axis=0, dtype=np.int16)])


def inside_period(X: np.ndarray, y: np.ndarray, w: np.ndarray, means: bool = True) -> tuple[np.ndarray, np.ndarray]:
    """Weighted cross products of the differences from the mean of the period. Without period means the last column is a constant."""
    if means:
        s = w.sum()
        X, y = X - (w @ X) / s, y - (w @ y) / s
    else:
        X[:, -1] = 1.0
    Xw = X * w[:, None]
    return Xw.T @ X, Xw.T @ y


def heat_sums(a: np.ndarray, h: np.ndarray, ring: np.ndarray, w: np.ndarray, block: np.ndarray, lags: int = LAGS,
              group: np.ndarray | None = None, rings: int = len(RINGS), means: bool = True, after: int = 1,
              also: np.ndarray | None = None, ahead: int = 0) -> tuple[np.ndarray, np.ndarray]:
    """Anomaly on the share of heatwave days, with one term per ring and lag for the storms before. (blocks, p, p) and (blocks, p).

    ``group`` splits the ocean further (bands of latitude); every group then has its own mean in every period. The first periods are
    left out, because the storms before them are not in the calendar. ``after`` > 1 adds the heatwave days of the periods before, so that
    what a heatwave leaves behind is counted too: the first ``after`` terms are then those of h at lags 0, 1, 2, ... ``also`` is a second
    share of days (strong heatwaves, cold spells) with a slope of its own, the next term after those of h. ``ahead`` > 0 adds the heatwave
    days of the periods to come, 1, 2, ... ahead, as the terms after that: they show water that is not in the heatwave yet."""
    extra = after + int(also is not None) + ahead
    p, B = extra + rings * lags + int(not means), int(block.max()) + 1
    A, b = np.zeros((B, p, p)), np.zeros((B, p))
    for t in range(lags - 1, a.shape[0] - ahead):
        ok = np.flatnonzero(np.isfinite(a[t]) & np.isfinite(h[t]))
        for idx in _groups(ok, group):
            if idx.size < MIN_CELLS:
                continue
            X = np.zeros((idx.size, p))
            for lag in range(after):
                X[:, lag] = np.nan_to_num(h[t - lag, idx])
            if also is not None:
                X[:, after] = also[t, idx]
            for k in range(ahead):
                X[:, extra - ahead + k] = np.nan_to_num(h[t + k + 1, idx])
            _storms(X, ring, t, idx, extra, lags, rings)
            c, d = inside_period(X, a[t, idx].astype(float), w[idx], means)
            A[block[t]] += c
            b[block[t]] += d
    return A, b


def _storms(X: np.ndarray, ring: np.ndarray, t: int, idx: np.ndarray, first: int, lags: int, rings: int) -> None:
    """One column per ring and lag, from ``first`` on: 1 where a storm passed in that ring so many periods before."""
    for lag in range(lags):
        r = ring[t - lag, idx]
        hit = np.flatnonzero(r >= 0)
        X[hit, first + rings * lag + r[hit]] = 1.0


def heat_sums_within(a: np.ndarray, h: np.ndarray, ring: np.ndarray, w: np.ndarray, block: np.ndarray, lags: int = LAGS,
                     rings: int = len(RINGS)) -> tuple[np.ndarray, np.ndarray]:
    """The regression of ``heat_sums`` with the mean of every cell in every year taken out as well as the mean of every period.

    Both are taken out exactly, year by year: cells by their means, periods as terms of their own that are then eliminated. The two half
    years at the ends of a southern record are years of their own here."""
    q, B, T, n = 1 + rings * lags, int(block.max()) + 1, *a.shape
    A, b = np.zeros((B, q, q)), np.zeros((B, q))
    cut = np.flatnonzero(np.diff(block)) + 1
    for start, stop in zip(np.r_[0, cut], np.r_[cut, T]):
        ts = range(max(start, lags - 1), stop)
        size = q + 1 + len(ts)
        C, S, count = np.zeros((size, size)), np.zeros((n, size)), np.zeros(n)
        for j, t in enumerate(ts, q + 1):
            idx = np.flatnonzero(np.isfinite(a[t]) & np.isfinite(h[t]))
            if idx.size < MIN_CELLS:
                continue
            Z = np.zeros((idx.size, q + 1))                                      # h, storms, and the anomaly in the last column
            Z[:, 0], Z[:, q] = h[t, idx], a[t, idx]
            _storms(Z, ring, t, idx, 1, lags, rings)
            Zw = Z * w[idx, None]
            C[:q + 1, :q + 1] += Zw.T @ Z
            C[:q + 1, j] = C[j, :q + 1] = Zw.sum(axis=0)
            C[j, j] = w[idx].sum()
            S[idx, :q + 1] += Z
            S[idx, j] = 1.0
            count[idx] += 1
        C -= (S * (w / np.maximum(count, 1))[:, None]).T @ S
        E = C[:q + 1, q + 1:]
        R = C[:q + 1, :q + 1] - E @ np.linalg.pinv(C[q + 1:, q + 1:], hermitian=True) @ E.T
        A[block[start]] += R[:q, :q]
        b[block[start]] += R[:q, q]
    return A, b


def panel_sums(a: np.ndarray, h: np.ndarray, ring: np.ndarray, w: np.ndarray, block: np.ndarray, rings: int, lags: int = LAGS,
               slots: int = 46) -> tuple[np.ndarray, np.ndarray]:
    """All storms and all heatwaves in one regression, the textbook way: h and one term per ring and lag, each taken relative to its own
    mean in the cell and time of year, as the anomaly is, and to the mean of the period. The first term is h."""
    p, blocks, (T, n) = 1 + rings * lags, int(block.max()) + 1, a.shape
    ok, h = np.isfinite(a), np.nan_to_num(h)
    usual, count = np.zeros((p, slots, n), np.float32), np.zeros((slots, n), np.float32)
    for t in range(lags - 1, T):
        s = t % slots
        count[s] += ok[t]
        usual[0, s] += np.where(ok[t], h[t], 0)
        for lag in range(lags):
            hit = np.flatnonzero((ring[t - lag] >= 0) & ok[t])
            usual[1 + rings * lag + ring[t - lag, hit], s, hit] += 1
    three = lambda x, axis: x + np.roll(x, 1, axis) + np.roll(x, -1, axis)                                # noqa: E731
    usual = three(usual, 1) / np.maximum(three(count, 0), 1)[None]
    A, b = np.zeros((blocks, p, p)), np.zeros((blocks, p))
    for t in range(lags - 1, T):
        idx = np.flatnonzero(ok[t])
        if idx.size < MIN_CELLS:
            continue
        X = np.zeros((idx.size, p))
        X[:, 0] = h[t, idx]
        _storms(X, ring, t, idx, 1, lags, rings)
        X -= usual[:, t % slots, idx].T
        c, d = inside_period(X, a[t, idx].astype(float), w[idx])
        A[block[t]] += c
        b[block[t]] += d
    return A, b


def before(a: np.ndarray, t: int) -> np.ndarray:
    """The state before period ``t`` (from 2 on): mean of the valid values of the two periods before."""
    x = a[t - 2:t]
    n = np.isfinite(x).sum(axis=0)
    return np.where(n > 0, np.nansum(x, axis=0) / np.maximum(n, 1), np.nan)


def lift_sums(y: np.ndarray, h: np.ndarray, near: np.ndarray, w: np.ndarray, block: np.ndarray, lag: int,
              rings=RINGS, barred: np.ndarray | None = None, group: np.ndarray | None = None, by_heat: bool = False,
              strong: np.ndarray | None = None, means: bool = True, untouched: bool = False) -> dict:
    """Value ``lag`` periods after a passage, against water of the same ocean and period without any storm.

    ``barred``: running sums of water that may not enter at all (the real storms, when the storms are moved to a wrong year).
    ``strong``: passages that count; the others are left out, they are not compared with. ``by_heat`` adds heat before x passage.
    ``untouched``: only passages and water that no storm had touched in the 72 days before."""
    ring, m = ring_of(near, rings), len(rings)
    c300, c500 = running(near < max(rings)), running(near < FAR_KM)
    p, B, T = m + 2 + int(by_heat) + int(not means), int(block.max()) + 1, y.shape[0]
    A, b, used, seen = np.zeros((B, p, p)), np.zeros((B, p)), np.zeros((B, m)), np.zeros((B, m))
    for t in range(2, T - lag):
        r = ring[t]
        alone = (c300[t] == c300[t - 2]) & (c300[t + lag + 1] == c300[t + 1])
        hit = (r >= 0) & alone
        if strong is not None:
            hit &= strong[t]
        quiet = c500[t + lag + 1] == c500[t - 2]
        if barred is not None:
            free = barred[t + lag + 1] == barred[t - 2]
            hit, quiet = hit & free, quiet & free
        if untouched:
            fresh = c500[t] == c500[max(t - LAGS - 1, 0)]                          # no wake is left in the two periods before either
            hit, quiet = hit & fresh, quiet & fresh
        if not hit.any():
            continue
        pre = before(y, t)
        have = np.isfinite(y[t + lag]) & np.isfinite(pre) & np.isfinite(h[t - 1])
        seen[block[t]] += np.bincount(r[hit], w[hit], m)
        for idx in _groups(np.flatnonzero((hit | quiet) & have), group):
            if idx.size < MIN_CELLS:
                continue
            X = np.zeros((idx.size, p))
            k = np.flatnonzero(hit[idx])
            if not k.size:
                continue
            X[k, r[idx[k]]] = 1.0
            X[:, m], X[:, m + 1] = pre[idx], h[t - 1, idx]
            if by_heat:
                X[k, m + 2] = h[t - 1, idx[k]]
            c, d = inside_period(X, y[t + lag, idx].astype(float), w[idx], means)
            A[block[t]] += c
            b[block[t]] += d
            used[block[t]] += np.bincount(r[idx[k]], w[idx[k]], m)
    return {"A": A, "b": b, "used": used, "seen": seen}


def _groups(idx: np.ndarray, group: np.ndarray | None):
    if group is None:
        return [idx]
    g = group[idx]
    return [idx[g == k] for k in np.unique(g)]


# ---------------------------------------------------------------- draws of whole years

def weights(n_blocks: int, n_boot: int = N_BOOT, seed: int = SEED) -> np.ndarray:
    """(1 + n_boot, blocks): row 0 is the data as they are, the rest are draws of whole years."""
    rng = np.random.default_rng(seed)
    d = rng.multinomial(n_blocks, np.full(n_blocks, 1 / n_blocks), size=n_boot)
    return np.vstack([np.ones(n_blocks), d]).astype(float)


def solve(A: np.ndarray, b: np.ndarray, W: np.ndarray) -> np.ndarray:
    """Coefficients for every draw, (draws, p). A term that never occurs gets 0."""
    A, b = np.tensordot(W, A, 1), W @ b
    p = A.shape[-1]
    size = np.maximum(np.einsum("dii->di", A), 0)
    dead = size <= 1e-12 * size.max(axis=1, keepdims=True)
    A = A + np.einsum("di,ij->dij", np.where(dead, 1.0, 1e-9 * size), np.eye(p))
    return np.where(dead, 0.0, np.linalg.solve(A, np.where(dead, 0.0, b)[..., None])[..., 0])


def exposure(h: np.ndarray, ring: np.ndarray, w: np.ndarray, days: np.ndarray, block: np.ndarray, lags: int = LAGS, rings: int = len(RINGS),
             worth: np.ndarray | None = None, once: bool = False) -> tuple[np.ndarray, np.ndarray]:
    """Area x days per block: in heatwaves (blocks,), and after passages (blocks, rings, lags), every passage in full.

    ``worth`` weighs each cell and slot of the year (its normal chlorophyll, for the balance in milligrams). With ``once`` a day of a cell
    belongs to the latest passage only, so overlapping wakes are not added up."""
    B, T = int(block.max()) + 1, h.shape[0]
    H, S = np.zeros(B), np.zeros((B, rings, lags))
    passed = running(ring >= 0) if once else None
    for t in range(T):
        v = w if worth is None else w * worth[t % worth.shape[0]]
        H[block[t]] += np.nansum(v * h[t]) * days[t]
        hit = np.flatnonzero(ring[t] >= 0)
        for lag in range(lags):
            k = t + lag
            if once:                                                             # cells that no other storm has reached since
                hit = hit[passed[min(k, T - 1) + 1, hit] == passed[t + 1, hit]]
            u = w if worth is None else w * worth[k % worth.shape[0]]
            S[block[t], :, lag] += np.bincount(ring[t, hit], u[hit], rings) * (days[k] if k < T else 8.0)
    return H, S


# ---------------------------------------------------------------- the balance

def summary(d: np.ndarray, widen: float = 1.0) -> dict:
    """Estimate, 95% interval and two-sided p from draws; ``widen`` stretches the draws around the estimate."""
    d = d[0] + (d - d[0]) * widen
    x = d[1:][np.isfinite(d[1:])]
    lo, hi = np.percentile(x, [2.5, 97.5])
    p = 2 * min((x <= 0).mean(), (x >= 0).mean())
    return {"estimate": float(d[0]), "lo": float(lo), "hi": float(hi), "p": float(np.clip(p, 1 / x.size, 1.0))}


def balance(beta: np.ndarray, theta: np.ndarray, H: np.ndarray, S: np.ndarray, W: np.ndarray, years: float, waters: float,
            widen: tuple[float, float] = (1.0, 1.0)) -> dict:
    """Loss, gain and share given back for one ocean. ``beta`` (draws,), ``theta`` (draws, rings, lags), both in log10 units."""
    beta = beta[0] + (beta - beta[0]) * widen[0]
    theta = theta[0] + (theta - theta[0]) * widen[1]
    k = years * W.sum(axis=1) / W.shape[1]                                   # years in each draw
    hot, passed = (W @ H) / k, np.tensordot(W, S, 1) / k[:, None, None]
    loss, gain = -beta * hot, (theta * passed).sum(axis=(1, 2))
    out = {"loss": summary(loss), "gain": summary(gain), "net": summary(gain - loss)}
    out["readable"] = bool(out["loss"]["lo"] > 0 and out["gain"]["lo"] > 0)
    with np.errstate(divide="ignore", invalid="ignore"):
        r = np.where(loss > 0, gain / loss, np.inf)
    lo, hi = np.percentile(r[1:], [2.5, 97.5], method="inverted_cdf")               # real draws only: some can be infinite
    out["share"] = {"estimate": float(r[0]), "lo": float(lo), "hi": float(hi), "p": out["net"]["p"]}
    out["strength"] = {"heatwave": summary(beta), "cyclone": summary(gain / passed.sum(axis=(1, 2)))}
    out["reach"] = {"heatwave": summary(hot / (waters * 365.25)), "cyclone": summary(passed.sum(axis=(1, 2)) / (waters * 365.25))}
    out["draws"] = {"loss": loss, "gain": gain}
    return out
