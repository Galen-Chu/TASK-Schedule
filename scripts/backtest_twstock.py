#!/usr/bin/env python3
"""Backtest the 台股技術趨勢日報 trend / entry model on the stored history.

For every session with enough history, classify the trend (and the entry
light for TAIEX, which has OHLC for KD) and record the forward N-session
return. A useful model shows a clear spread between 多頭 and 空頭 buckets.

    python scripts/backtest_twstock.py            # forward 20 sessions
    python scripts/backtest_twstock.py --horizon 60
"""
import argparse
import os
import statistics
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from core.data import twse_history as H  # noqa: E402
from Investigation_Intelligence import indicators as I  # noqa: E402


def _summ(rows):
    """rows = [(forward return %, worst drawdown within the window %)]."""
    if not rows:
        return "n=0"
    fwd = [r[0] for r in rows]
    mdd = [r[1] for r in rows]
    win = sum(1 for r in fwd if r > 0) / len(fwd) * 100
    p10 = sorted(fwd)[len(fwd) // 10]
    big = sum(1 for m in mdd if m <= -10) / len(mdd) * 100
    return (f"n={len(rows):4d}  mean {statistics.mean(fwd):+6.2f}%  "
            f"median {statistics.median(fwd):+6.2f}%  win {win:5.1f}%  "
            f"P10 {p10:+6.2f}%  avgMDD {statistics.mean(mdd):+6.2f}%  MDD<-10% {big:4.1f}%")


def _fwd(closes, i, h):
    window = [x for x in closes[i + 1:i + h + 1] if x is not None]
    return ((closes[i + h] / closes[i] - 1) * 100,
            (min(window) / closes[i] - 1) * 100 if window else 0.0)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--horizon", type=int, default=20)
    args = ap.parse_args()
    h = args.horizon

    taiex = H.load_store("taiex.json", {})
    dates = sorted(taiex)
    o, hi, lo, c, v = ([taiex[d][j] for d in dates] for j in range(5))
    s = I.analyze(c, v, hi, lo)
    by_trend, by_light, base = {}, {}, []
    for i in range(I.MIN_SESSIONS, len(c) - h):
        fwd = _fwd(c, i, h)
        base.append(fwd)
        t = I.trend_at(s, i)
        if t is None:
            continue
        by_trend.setdefault(t["label"], []).append(fwd)
        light, head = I.entry_verdict(t, I.kd_timing(s, i))
        by_light.setdefault(f"{light:4s} {head}", []).append(fwd)
    print(f"TAIEX {dates[0]}..{dates[-1]}  forward {h} sessions")
    print(f"  全樣本           {_summ(base)}")
    for k in ("多頭", "盤整", "空頭"):
        print(f"  趨勢 {k}        {_summ(by_trend.get(k, []))}")
    for k in sorted(by_light):
        print(f"  {k:<22s} {_summ(by_light[k])}")
    by_year = {}
    for i in range(I.MIN_SESSIONS, len(c) - h):
        t = I.trend_at(s, i)
        if t:
            by_year.setdefault((dates[i][:4], t["label"]), []).append(_fwd(c, i, h))
    for y in sorted({k[0] for k in by_year}):
        print(f"  {y}: " + " | ".join(
            f"{lab} n={len(by_year.get((y, lab), []))} "
            f"{statistics.mean([r[0] for r in by_year[(y, lab)]]):+.1f}%"
            for lab in ("多頭", "盤整", "空頭") if by_year.get((y, lab))))

    store = H.load_store("sectors.json", {"days": {}})
    sdates = sorted(store["days"])
    pooled = {}
    for sec in H.SECTOR_CODES:
        closes = [(store["days"][d].get(sec) or [None])[0] for d in sdates]
        vols = [(store["days"][d].get(sec) or [None, None])[1] for d in sdates]
        ss = I.analyze(closes, vols)
        for i in range(I.MIN_SESSIONS, len(closes) - h):
            t = I.trend_at(ss, i)
            if t is None or closes[i + h] is None:
                continue
            pooled.setdefault(t["label"], []).append(_fwd(closes, i, h))
    if sdates:
        print(f"\n32 類股 pooled {sdates[0]}..{sdates[-1]}  forward {h} sessions")
        for k in ("多頭", "盤整", "空頭"):
            print(f"  趨勢 {k}        {_summ(pooled.get(k, []))}")


if __name__ == "__main__":
    main()
