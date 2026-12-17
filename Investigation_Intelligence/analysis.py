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
HISTORY_SESSIONS = 60    # 判定軌跡／類股廣度／籌碼走勢的回看交易日數
ROTATION_SESSIONS = 20   # 類股輪動熱力格的欄數（交易日）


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
    history = []
    for j in range(max(0, len(dates) - HISTORY_SESSIONS), len(dates)):
        tj = I.trend_at(s, j)
        light = I.entry_verdict(tj, I.kd_timing(s, j))[0]
        history.append({"date": dates[j], "close": c[j], "key": tj["key"] if tj else None,
                        "total": tj["total"] if tj else None, "light": light})
    levels = _levels(s, hi, lo, c, i)
    w = slice(max(0, len(dates) - CHART_SESSIONS), len(dates))
    chart = {"dates": dates[w]}
    for k in ("close", "ma20", "ma60", "ma120", "vol", "vol_ma20", "dif", "dea", "osc", "k", "d"):
        chart[k] = [_r(x) for x in s[k][w]]
    return {
        "now": now, "trend": trend, "trend_prev": I.trend_at(s, i - 1),
        "trend_prev5": I.trend_at(s, i - 5), "timing": timing,
        "entry": I.entry_verdict(trend, timing),
        "ma_arr": I.ma_arrangement(s, i), "macd_state": I.macd_state(s, i),
        "chart": chart, "sessions": len(dates), "history": history, "levels": levels,
    }


def _levels(s, hi, lo, c, i):
    """關鍵價位：均線與區間高低點，各附與收盤的距離（%，正＝收盤在其上方）."""
    close = c[i]
    rows = []
    for key, label in (("ma20", "月線 MA20"), ("ma60", "季線 MA60"), ("ma120", "半年線 MA120"),
                       ("ma240", "年線 MA240")):
        v = s[key][i]
        if v:
            rows.append((label, v))
    for n, label in ((20, "20 日"), (240, "52 週")):
        if i + 1 >= n:
            h, l_ = max(hi[i + 1 - n:i + 1]), min(lo[i + 1 - n:i + 1])
            rows += [(f"{label}高點", h), (f"{label}低點", l_)]
    out = [{"label": lab, "value": round(v, 2), "dist": round((close / v - 1) * 100, 2)}
           for lab, v in rows]
    above = [r for r in out if r["dist"] < 0]       # levels above the close = resistance
    below = [r for r in out if r["dist"] >= 0]      # levels below = support
    return {"rows": out,
            "resistance": min(above, key=lambda r: -r["dist"]) if above else None,
            "support": min(below, key=lambda r: r["dist"]) if below else None}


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


def _sectors(sector_store, leaders, leader_ohlc, as_of, market_ret20, taiex=None):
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
        hist_keys = [(I.trend_at(s, j) or {}).get("key")
                     for j in range(max(0, i + 1 - HISTORY_SESSIONS), i + 1)]
        rot = _rotation_path(dates, closes, taiex or {}, i)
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
            "trend_hist": hist_keys,
            "rotation": rot,
        })
    return out, (dates[-1] if dates else None), len(dates)


def _rotation_path(dates, closes, taiex, i):
    """Cumulative relative strength vs TAIEX over the last ROTATION_SESSIONS:
    cell t = sector return since t0 − TAIEX return since t0 (percentage points)."""
    j0 = i - ROTATION_SESSIONS
    if j0 < 0 or closes[j0] in (None, 0) or dates[j0] not in taiex:
        return None
    t0 = taiex[dates[j0]][3]
    out = []
    for j in range(j0 + 1, i + 1):
        cj, tj = closes[j], (taiex.get(dates[j]) or [None] * 4)[3]
        out.append(None if cj is None or tj is None else
                   round(((cj / closes[j0]) - (tj / t0)) * 100, 2))
    return out


def _breadth_history(sectors, dates):
    n = min((len(x["trend_hist"]) for x in sectors), default=0)
    out = []
    for k in range(n):
        keys = [x["trend_hist"][len(x["trend_hist"]) - n + k] for x in sectors]
        out.append({"date": dates[len(dates) - n + k] if dates else None,
                    "bull": keys.count("bull"), "range": keys.count("range"),
                    "bear": keys.count("bear")})
    return out


def _chips(chips_store, as_of):
    """三大法人＋融資 series (≤ as_of, last HISTORY_SESSIONS) and today's reading."""
    days = (chips_store or {}).get("days") or {}
    dates = [d for d in sorted(days) if d <= as_of and "total" in days[d]][-HISTORY_SESSIONS:]
    if len(dates) < 2:
        return None
    rows = [days[d] for d in dates]

    def col(k):
        return [r.get(k) for r in rows]
    foreign = col("foreign")
    streak, sign = 0, None
    for v in reversed(foreign):
        sg = (v or 0) > 0
        if sign is None:
            sign = sg
        if sg != sign or v is None:
            break
        streak += 1
    mdates = [d for d in dates if "margin_lots" in days[d]]
    margin = [days[d]["margin_lots"] for d in mdates]
    return {
        "dates": dates, "foreign": foreign, "trust": col("trust"), "dealer": col("dealer"),
        "total": col("total"), "today": rows[-1], "date": dates[-1],
        "foreign_5": _r(sum(v or 0 for v in foreign[-5:])),
        "foreign_20": _r(sum(v or 0 for v in foreign[-20:])),
        "trust_20": _r(sum(v or 0 for v in col("trust")[-20:])),
        "foreign_streak": streak, "foreign_streak_buy": bool(sign),
        "margin_dates": mdates, "margin": margin,
        "margin_date": mdates[-1] if mdates else None,
        "margin_chg5": (margin[-1] - margin[-6]) if len(margin) > 5 else None,
        "margin_chg20": (margin[-1] - margin[-21]) if len(margin) > 20 else None,
        "margin_amt": days[mdates[-1]].get("margin_amt") if mdates else None,
    }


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


def build_analysis(taiex, sector_store, leaders, leader_ohlc, as_of, chips_store=None):
    """Full report dataset as of ``as_of`` (ISO date, inclusive)."""
    market = _market(taiex or {}, as_of)
    m_ret20 = (market or {}).get("now", {}).get("ret20")
    sectors, sec_date, sec_sessions = _sectors(sector_store or {}, leaders, leader_ohlc,
                                              as_of, m_ret20, taiex)
    sdates = sorted(d for d in ((sector_store or {}).get("days") or {}) if d <= as_of)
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
        "breadth_history": _breadth_history(sectors, sdates),
        "rotation_dates": sdates[-ROTATION_SESSIONS:],
        "chips": _chips(chips_store, as_of),
    }


def sample_chips(taiex, seed=11):
    """Synthetic chips store aligned to a sample TAIEX (offline sample path)."""
    rng = random.Random(seed)
    days, lots = {}, 8_400_000
    for d in sorted(taiex)[-120:]:
        f, t, de = rng.gauss(0, 120), rng.gauss(0, 30), rng.gauss(0, 20)
        lots += int(rng.gauss(0, 25_000))
        days[d] = {"foreign": round(f, 2), "trust": round(t, 2), "dealer": round(de, 2),
                   "total": round(f + t + de, 2), "margin_lots": lots, "short_lots": 200_000,
                   "margin_amt": round(lots / 2000, 2)}
    return {"days": days}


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
