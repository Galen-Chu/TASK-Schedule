#!/usr/bin/env python3
"""One-time deep backfill of the 台股技術趨勢日報 history store.

The daily run only fetches the sessions it is missing (≤20 calls), so a
fresh store must be seeded once — locally, because ~1 year of per-day
sector data is ~500 throttled TWSE calls (≈20 min), too slow for CI:

    python scripts/backfill_twstock.py                 # defaults below
    python scripts/backfill_twstock.py --sectors-from 2025-10-01 --taiex-from 2023-10-01

Progress is saved month by month, so an interrupted run resumes where it
stopped. Commit ``data/twstock/`` afterwards.
"""
import argparse
import datetime
import logging
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from core.data import twse_history as H  # noqa: E402


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--taiex-from", default="2023-10-01",
                    help="TAIEX 起始月（MA240＋回測需 >1 年）")
    ap.add_argument("--sectors-from", default="2025-10-01", help="類股起始日")
    ap.add_argument("--to", default=datetime.date.today().isoformat())
    ap.add_argument("--pause", type=float, default=2.0, help="每次呼叫間隔秒數（TWSE 限流）")
    ap.add_argument("--chips-only", action="store_true",
                    help="只回補籌碼（三大法人＋融資），交易日取自既有 sectors.json")
    args = ap.parse_args()
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(message)s")
    if args.chips_only:
        sessions = sorted(H.load_store("sectors.json", {"days": {}})["days"])
        for i in range(0, len(sessions), 20):          # save every 20 sessions (resumable)
            store, n = H.update_chips(sessions[:i + 20], max_calls=60, pause=args.pause)
            print(f"chips through {sessions[min(i + 19, len(sessions) - 1)]}: +{n}, total "
                  f"{len(store['days'])}", flush=True)
        return

    end = datetime.date.fromisoformat(args.to)
    store, n = H.update_taiex(end, datetime.date.fromisoformat(args.taiex_from), pause=args.pause)
    print(f"TAIEX: +{n} rows, total {len(store)} ({min(store)} .. {max(store)})", flush=True)

    lead = H.update_leaders(force=True)
    print(f"leaders: {len(lead.get('map', {}))} sectors as of {lead.get('as_of')}", flush=True)

    start = datetime.date.fromisoformat(args.sectors_from)
    for m in H._month_starts(start, end):
        nxt = (m.replace(day=28) + datetime.timedelta(days=4)).replace(day=1)
        m_end = min(end, nxt - datetime.timedelta(days=1))
        store, n = H.update_sectors(m_end, start_date=max(m, start), max_calls=100,
                                    pause=args.pause)
        print(f"sectors {m:%Y-%m}: +{n} days, total {len(store['days'])}", flush=True)


if __name__ == "__main__":
    main()
