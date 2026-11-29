"""Turning-point detection for Earth-system series (pure functions).

Three kinds of turn (see the spec, §3):

* 斷點 break      — a step change in level. Series are detrended first
                     (a warming trend is not a break), then binary
                     segmentation on mean shifts with a BIC-style penalty.
* 折返點 reversal — direction change: the last confirmed peak/trough of a
                     smoothed series (move away from it ≥ ``min_move``).
* 轉捩點 tipping  — (a) threshold crossings (1.5 °C, ENSO phases, CO2
                     milestones); (b) early-warning signals of critical
                     slowing down — rising rolling variance and lag-1
                     autocorrelation (Kendall τ over recent windows).
                     EWS are research-grade and ambiguous: reported as
                     「值得觀察」, never as a prediction.

Inputs are lists of (date, value) sorted by date unless noted.
"""
import datetime
import math
import statistics


# ---- basics -------------------------------------------------------------------------------
def doy(d):
    return min(d.timetuple().tm_yday, 365)


def climatology(series, y0=1991, y1=2020, key=doy):
    buckets = {}
    for d, v in series:
        if y0 <= d.year <= y1:
            buckets.setdefault(key(d), []).append(v)
    return {k: (statistics.mean(v), statistics.pstdev(v) or 1e-9)
            for k, v in buckets.items() if len(v) >= 10}


def anomalies(series, y0=1991, y1=2020, key=doy):
    """[(date, value − clim mean, z)] against the same day-of-year (or month)."""
    clim = climatology(series, y0, y1, key)
    out = []
    for d, v in series:
        c = clim.get(key(d))
        if c:
            out.append((d, v - c[0], (v - c[0]) / c[1]))
    return out


def monthly(series):
    b = {}
    for d, v in series:
        b.setdefault((d.year, d.month), []).append(v)
    return [(datetime.date(y, m, 15), statistics.mean(v)) for (y, m), v in sorted(b.items())]


def rolling_mean(values, n):
    out, acc = [], []
    for v in values:
        acc.append(v)
        if len(acc) > n:
            acc.pop(0)
        out.append(sum(acc) / len(acc))
    return out


def record_status(series, key=doy):
    """Is the latest value the highest / lowest for its day-of-year on record?"""
    if not series:
        return None
    d_last, v_last = series[-1]
    same = [v for d, v in series[:-1] if key(d) == key(d_last)]
    if not same:
        return None
    if v_last > max(same):
        return "high"
    if v_last < min(same):
        return "low"
    return None


def count_records(series, days=365, key=doy):
    """How many days in the last ``days`` set a day-of-year record (high, low)."""
    best_hi, best_lo, hi_n, lo_n = {}, {}, 0, 0
    cutoff = series[-1][0] - datetime.timedelta(days=days) if series else None
    for d, v in series:
        k = key(d)
        if cutoff and d > cutoff:
            if k in best_hi and v > best_hi[k]:
                hi_n += 1
            if k in best_lo and v < best_lo[k]:
                lo_n += 1
        best_hi[k] = max(best_hi.get(k, v), v)
        best_lo[k] = min(best_lo.get(k, v), v)
    return hi_n, lo_n


# ---- 斷點 -----------------------------------------------------------------------------------
def detrend(values):
    n = len(values)
    if n < 3:
        return list(values), 0.0
    xm = (n - 1) / 2
    ym = sum(values) / n
    sxx = sum((i - xm) ** 2 for i in range(n))
    slope = sum((i - xm) * (v - ym) for i, v in enumerate(values)) / sxx
    return [v - (ym + slope * (i - xm)) for i, v in enumerate(values)], slope


def _sse(pref, pref2, a, b):
    n = b - a
    s = pref[b] - pref[a]
    return (pref2[b] - pref2[a]) - s * s / n


def change_points(values, min_size=24, penalty_k=3.0):
    """Binary segmentation for mean shifts. Returns sorted break indices
    (the first index of each new segment). Penalty = k·σ²·ln(n).

    σ² is the variance of the whole (detrended) series, NOT a difference-
    based white-noise estimate: monthly climate anomalies are strongly
    autocorrelated (ENSO), and the white-noise scale found 12 "breaks" in
    30 years of ERA5. With σ²=var, min_size 24, k 3 it finds 2007-06 and
    2023-07 — the latter the widely reported 2023 global warming jump
    (tuned 2026-11-29)."""
    n = len(values)
    if n < 2 * min_size:
        return []
    pref, pref2 = [0.0], [0.0]
    for v in values:
        pref.append(pref[-1] + v)
        pref2.append(pref2[-1] + v * v)
    sigma2 = statistics.pvariance(values) or 1e-9
    pen = penalty_k * sigma2 * math.log(n)
    out, stack = [], [(0, n)]
    while stack:
        a, b = stack.pop()
        if b - a < 2 * min_size:
            continue
        base = _sse(pref, pref2, a, b)
        best, at = 0.0, None
        for t in range(a + min_size, b - min_size + 1):
            gain = base - _sse(pref, pref2, a, t) - _sse(pref, pref2, t, b)
            if gain > best:
                best, at = gain, t
        if at is not None and best > pen:
            out.append(at)
            stack += [(a, at), (at, b)]
    return sorted(out)


def latest_break(series, min_size=24, penalty_k=3.0):
    """Most recent level break of a detrended (date, value) series → dict or None."""
    if len(series) < 2 * min_size:
        return None
    vals = [v for _, v in series]
    resid, slope = detrend(vals)
    cps = change_points(resid, min_size, penalty_k)
    if not cps:
        return {"date": None, "shift": None, "slope": slope, "n_breaks": 0}
    t = cps[-1]
    prev_start = cps[-2] if len(cps) > 1 else 0
    before = statistics.mean(resid[prev_start:t])
    after = statistics.mean(resid[t:])
    return {"date": series[t][0], "shift": after - before, "slope": slope, "n_breaks": len(cps),
            "index": t}


# ---- 折返點 ---------------------------------------------------------------------------------
def last_reversal(series, smooth=1, min_move=0.0):
    """Last confirmed peak/trough of the smoothed series.

    A peak is confirmed once the series has fallen ≥ ``min_move`` below it
    (trough: risen ≥ ``min_move``). Returns {"kind", "date", "value",
    "since"} where ``since`` is the move from the extreme to the latest
    value, plus the current direction ("rising"/"falling")."""
    if len(series) < 3:
        return None
    dates = [d for d, _ in series]
    sm = rolling_mean([v for _, v in series], smooth)
    hi_i = lo_i = 0
    trend = None
    last = None
    for i in range(1, len(sm)):
        if sm[i] > sm[hi_i]:
            hi_i = i
        if sm[i] < sm[lo_i]:
            lo_i = i
        if trend != "falling" and sm[hi_i] - sm[i] >= min_move and hi_i < i:
            last = ("peak", hi_i)
            trend, lo_i = "falling", i
        elif trend != "rising" and sm[i] - sm[lo_i] >= min_move and lo_i < i:
            last = ("trough", lo_i)
            trend, hi_i = "rising", i
    if not last:
        return {"kind": None, "trend": trend, "value": sm[-1]}
    kind, i = last
    return {"kind": kind, "date": dates[i], "value": sm[i], "since": sm[-1] - sm[i],
            "trend": trend, "latest": sm[-1]}


# ---- 轉捩點：早期警訊 + 門檻 -------------------------------------------------------------------
def _ar1(x):
    if len(x) < 3:
        return 0.0
    m = statistics.mean(x)
    num = sum((x[i] - m) * (x[i - 1] - m) for i in range(1, len(x)))
    den = sum((v - m) ** 2 for v in x) or 1e-12
    return num / den


def kendall_tau(y):
    n = len(y)
    if n < 3:
        return 0.0
    s = 0
    for i in range(n):
        for j in range(i + 1, n):
            s += (y[j] > y[i]) - (y[j] < y[i])
    return s / (n * (n - 1) / 2)


def early_warning(values, window=60, recent=120):
    """Rolling variance & lag-1 autocorrelation of detrended values; Kendall τ
    of each indicator over the last ``recent`` windows (τ > 0.3 ≈ rising)."""
    resid, _ = detrend(values)
    if len(resid) < window + 10:
        return None
    var, ac = [], []
    for i in range(window, len(resid) + 1):
        w = resid[i - window:i]
        var.append(statistics.pvariance(w))
        ac.append(_ar1(w))
    var, ac = var[-recent:], ac[-recent:]
    tv, ta = kendall_tau(var[::3]), kendall_tau(ac[::3])

    def label(t):
        return "上升" if t > 0.3 else ("下降" if t < -0.3 else "持平")
    return {"var_tau": tv, "ac1_tau": ta, "var_trend": label(tv), "ac1_trend": label(ta),
            "watch": tv > 0.3 and ta > 0.3, "ac1_now": ac[-1], "var_series": var, "ac1_series": ac}


def enso_phase(oni):
    if oni is None:
        return None
    a = abs(oni)
    strength = ("極強" if a >= 2.0 else "強" if a >= 1.5 else "中等" if a >= 1.0 else "弱")
    if oni >= 0.5:
        return f"聖嬰（{strength}）"
    if oni <= -0.5:
        return f"反聖嬰（{strength}）"
    return "中性"


def threshold_crossing(series, level, window=365):
    """Running-mean crossing of ``level`` → (latest running mean, crossed_on or None, above?)."""
    if len(series) < window:
        return None
    vals = [v for _, v in series]
    rm = rolling_mean(vals, window)
    above = rm[-1] >= level
    crossed = None
    for i in range(len(rm) - 1, window, -1):
        if (rm[i] >= level) != (rm[i - 1] >= level):
            crossed = series[i][0]
            break
    return {"running_mean": rm[-1], "above": above, "crossed_on": crossed}
