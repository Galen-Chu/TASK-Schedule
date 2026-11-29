"""Assemble the twstock report dataset from the history stores (pure).

``build_analysis`` takes the raw stores (as loaded from ``data/twstock``)
plus the leader-stock OHLC and returns the dict every renderer consumes
(PDF, markdown, JSON digest). No network, no file I/O — the scheduler owns
those — so the same function drives the live path, the offline sample and
the tests.
"""
import random

from core.data.twse_history import SECTOR_CODES, SECTOR_GROUPS
from Investigation_Intelligence import indicators as I

CHART_SESSIONS = 120     # 大盤技術圖顯示的交易日數


def _r(v, nd=2):
    return None if v is None else round(v, nd)


def _series_now(s, i):
    keys = ("close", "ma5", "ma20", "ma60", "ma120", "ma240", "dif", "dea", "osc", "k", "d")
    return {k: _r(s[k][i]) for k in keys if k in s and s[k][i] is not None}


def _market(taiex, as_of):
    dates = sorted(d for d in taiex if d <= as_of)
    if len(dates) < I.MIN_SESSIONS:
        return None
    o, hi, lo, c, v = ([taiex[d][j] for d in dates] for j in range(5))
    s = I.analyze(c, v, hi, lo)
    i = len(dates) - 1
    now = _series_now(s, i)
    now.update({
        "date": dates[i],
        "chg_pts": _r(c[i] - c[i - 1]),
        "chg_pct": _r(I.pct_change(c, i, 1)),
        "ret5": _r(I.pct_change(c, i, 5)),
        "ret20": _r(I.pct_change(c, i, 20)),
        "turnover": v[i],
        "turnover_ma20": _r(s["vol_ma20"][i]),
        "vol_ratio": _r(I.volume_ratio(s, i)),
        "bias20": _r((c[i] / s["ma20"][i] - 1) * 100) if s["ma20"][i] else None,
        "bias60": _r((c[i] / s["ma60"][i] - 1) * 100) if s["ma60"][i] else None,
    })
    trend, timing = I.trend_at(s, i), I.kd_timing(s, i)
    w = slice(max(0, len(dates) - CHART_SESSIONS), len(dates))
    chart = {"dates": dates[w]}
    for k in ("close", "ma20", "ma60", "ma120", "vol", "vol_ma20", "dif", "dea", "osc", "k", "d"):
        chart[k] = [_r(x) for x in s[k][w]]
    return {
        "now": now, "trend": trend, "trend_prev": I.trend_at(s, i - 1),
        "trend_prev5": I.trend_at(s, i - 5), "timing": timing,
        "entry": I.entry_verdict(trend, timing),
        "ma_arr": I.ma_arrangement(s, i), "macd_state": I.macd_state(s, i),
        "chart": chart, "sessions": len(dates),
    }


def _leader_timing(ohlc, as_of):
    if not ohlc:
        return None
    dates = sorted(d for d in ohlc if d <= as_of)
    if len(dates) < 20:
        return None
    h, lo, c = ([ohlc[d][j] for d in dates] for j in range(3))
    s = I.analyze(c, None, h, lo)
    t = I.kd_timing(s, len(dates) - 1)
    if t:
        t = dict(t, k=_r(t["k"], 1), d=_r(t["d"], 1), date=dates[-1], close=c[-1])
    return t


def _sectors(sector_store, leaders, leader_ohlc, as_of, market_ret20):
    days = sector_store.get("days") or {}
    dates = sorted(d for d in days if d <= as_of)
    group_of = {s: g for g, ss in SECTOR_GROUPS for s in ss}
    total_turn = sum((days[dates[-1]].get(s) or [0, 0])[1] or 0 for s in SECTOR_CODES) if dates else 0
    out = []
    for sec in SECTOR_CODES:
        closes = [(days[d].get(sec) or [None])[0] for d in dates]
        vols = [(days[d].get(sec) or [None, None])[1] for d in dates]
        s = I.analyze(closes, vols)
        i = len(dates) - 1
        lead = dict((leaders or {}).get(sec) or {})
        lead["timing"] = _leader_timing((leader_ohlc or {}).get(sec), as_of)
        trend = I.trend_at(s, i) if i >= 0 else None
        ret20 = I.pct_change(closes, i, 20) if i >= 20 else None
        turn = vols[i] if i >= 0 else None
        out.append({
            "name": sec, "group": group_of[sec],
            "close": closes[i] if i >= 0 else None,
            "chg1": _r(I.pct_change(closes, i, 1)) if i >= 1 else None,
            "ret5": _r(I.pct_change(closes, i, 5)) if i >= 5 else None,
            "ret20": _r(ret20),
            "rs20": _r(ret20 - market_ret20) if ret20 is not None and market_ret20 is not None else None,
            "turnover": turn,
            "turnover_share": _r(turn / total_turn * 100) if turn and total_turn else None,
            "vol_ratio": _r(I.volume_ratio(s, i)) if i >= 0 else None,
            "ma_arr": I.ma_arrangement(s, i) if i >= 0 else "待補",
            "macd_state": I.macd_state(s, i) if i >= 1 else "待補",
            "trend": trend,
            "trend_prev": I.trend_at(s, i - 1) if i >= 1 else None,
            "trend_prev5": I.trend_at(s, i - 5) if i >= 5 else None,
            "leader": lead,
            "entry": I.entry_verdict(trend, lead["timing"]),
        })
    return out, (dates[-1] if dates else None), len(dates)


def backtest_summary(taiex, as_of, horizon=20):
    """Forward-``horizon`` TAIEX stats per trend label, history ≤ as_of only.

    The P7 self-check: recomputed daily on the full stored history, so the
    reader sees how the 多頭/盤整/空頭 calls actually played out (mean,
    hit rate, worst decile, average in-window drawdown).
    """
    dates = sorted(d for d in (taiex or {}) if d <= as_of)
    if len(dates) < I.MIN_SESSIONS + horizon + 20:
        return None
    o, hi, lo, c, v = ([taiex[d][j] for d in dates] for j in range(5))
    s = I.analyze(c, v, hi, lo)
    buckets = {"all": [], "bull": [], "range": [], "bear": []}
    for i in range(I.MIN_SESSIONS, len(c) - horizon):
        fwd = (c[i + horizon] / c[i] - 1) * 100
        mdd = (min(c[i + 1:i + horizon + 1]) / c[i] - 1) * 100
        buckets["all"].append((fwd, mdd))
        t = I.trend_at(s, i)
        if t:
            buckets[t["key"]].append((fwd, mdd))
    out = {"start": dates[I.MIN_SESSIONS], "end": dates[-1 - horizon], "horizon": horizon}
    for k, rows in buckets.items():
        if not rows:
            out[k] = None
            continue
        f = sorted(r[0] for r in rows)
        out[k] = {"n": len(rows), "mean": round(sum(f) / len(f), 2),
                  "win": round(sum(1 for x in f if x > 0) / len(f) * 100, 1),
                  "p10": round(f[len(f) // 10], 2),
                  "mdd": round(sum(r[1] for r in rows) / len(rows), 2)}
    return out


def build_analysis(taiex, sector_store, leaders, leader_ohlc, as_of):
    """Full report dataset as of ``as_of`` (ISO date, inclusive)."""
    market = _market(taiex or {}, as_of)
    m_ret20 = (market or {}).get("now", {}).get("ret20")
    sectors, sec_date, sec_sessions = _sectors(sector_store or {}, leaders, leader_ohlc,
                                              as_of, m_ret20)
    counts = {"bull": 0, "range": 0, "bear": 0, "na": 0}
    bull_turn = known_turn = 0.0
    for x in sectors:
        k = x["trend"]["key"] if x["trend"] else "na"
        counts[k] += 1
        if x["trend"] and x["turnover"]:
            known_turn += x["turnover"]
            if k == "bull":
                bull_turn += x["turnover"]
    return {
        "as_of": (market or {}).get("now", {}).get("date") or sec_date,
        "market": market,
        "sectors": sectors,
        "sector_date": sec_date,
        "sector_sessions": sec_sessions,
        "backtest": backtest_summary(taiex, as_of),
        "breadth": dict(counts, bull_turnover_share=_r(bull_turn / known_turn * 100, 1)
                        if known_turn else None),
    }


# ---- offline sample (same code path, synthetic deterministic history) -------
def sample_stores(as_of="2026-08-12", sessions=260, seed=7):
    """Synthetic random-walk stores so the report renders with no network.

    Every value is fake; the scheduler marks the dataset ``_sample`` and
    the PDF labels it 「樣本資料」 on every page header.
    """
    import datetime
    rng = random.Random(seed)
    end = datetime.date.fromisoformat(as_of)
    dates, d = [], end
    while len(dates) < sessions:
        if d.weekday() < 5:
            dates.append(d.isoformat())
        d -= datetime.timedelta(days=1)
    dates.reverse()
    taiex, px = {}, 22000.0
    for dt in dates:
        o = px
        px *= 1 + rng.gauss(0.0006, 0.011)
        hi, lo = max(o, px) * (1 + abs(rng.gauss(0, 0.004))), min(o, px) * (1 - abs(rng.gauss(0, 0.004)))
        taiex[dt] = [round(o, 2), round(hi, 2), round(lo, 2), round(px, 2), round(rng.uniform(3500, 6500), 2)]
    days, levels = {dt: {} for dt in dates}, {}
    drift = {s: rng.gauss(0, 0.0012) for s in SECTOR_CODES}
    for s in SECTOR_CODES:
        lvl = rng.uniform(50, 1500)
        for dt in dates:
            lvl *= 1 + rng.gauss(drift[s], 0.013)
            days[dt][s] = [round(lvl, 2), round(rng.uniform(1, 400), 2)]
        levels[s] = lvl
    leader_ohlc = {}
    for s in SECTOR_CODES:
        px, rows = rng.uniform(30, 900), {}
        for dt in dates[-130:]:
            px *= 1 + rng.gauss(drift[s], 0.018)
            rows[dt] = [round(px * 1.01, 2), round(px * 0.99, 2), round(px, 2)]
        leader_ohlc[s] = rows
    return taiex, {"days": days, "no_trade": []}, leader_ohlc
