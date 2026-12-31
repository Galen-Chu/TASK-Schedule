#!/usr/bin/env python3
"""Financial Intelligence — daily report scheduler.

Triggered daily at **06:18 Asia/Taipei** (``18 6 * * *``). Built on
:class:`core.scheduler_base.BaseReportScheduler`:

  fetch_data    -> TWSE open API (best-effort, keyless) + overlay onto sample
  synthesize    -> compute the quantitative signal score + rating
  render_pdf    -> Financial_Intelligence/pdf_generator.generate_daily_pdf
  render_obsidian -> Financial_Intelligence/obsidian_writer.write_obsidian_note
  dispatch      -> core.dispatch.drive_uploader (no-op until creds configured)
"""
import datetime
import os
import sys

_REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if _REPO_ROOT not in sys.path:
    sys.path.insert(0, _REPO_ROOT)

from core.scheduler_base import BaseReportScheduler
from core.data.fetchers import (
    fetch_twse_margin, fetch_twse_institutional, fetch_market_snapshot,
    fetch_treasury_yields, fetch_fear_greed,
    fetch_taifex_foreign_futures_oi, fetch_taifex_put_call, fetch_twse_breadth,
)
from core.dispatch.drive_uploader import upload_to_drive
from core.retrieval import CorpusStore, ingest_items, retrieve


def _pick_diverse(pools, k=5, per_domain=2):
    """Pick k retrieval items across domains/sources for the news page.

    ``pools`` = {domain: [items]} ranked by relevance. Round-robin greedy
    pick with two diversity constraints — at most ``per_domain`` items per
    domain and at most one per source host — so five cards never read as
    five versions of the same story. A final unconstrained pass fills any
    remaining slots when the pools are too thin to satisfy the caps.
    """
    from urllib.parse import urlparse as _up
    picked, dom_count, seen_hosts = [], {}, set()

    def _host(it):
        try:
            return _up(it.get("source", "") or it.get("link", "")).netloc
        except ValueError:
            return ""

    for constrained in (True, False):
        progress = True
        while progress and len(picked) < k:
            progress = False
            for dom, items in pools.items():
                if len(picked) >= k:
                    break
                for it in items:
                    if any(it is p for p in picked):
                        continue
                    h = _host(it)
                    if constrained:
                        if dom_count.get(dom, 0) >= per_domain:
                            break              # domain exhausted → next domain
                        if h and h in seen_hosts:
                            continue           # source already on the page
                    picked.append(it)
                    dom_count[dom] = dom_count.get(dom, 0) + 1
                    if h:
                        seen_hosts.add(h)
                    progress = True
                    break                      # next domain, keep balance
    return picked

# Financial news RSS feeds — ingested into the same retrieval corpus as Global,
# but tagged with "financial" domain keywords via the classify_domain logic.
FINANCIAL_FEEDS = [
    # 2026-10-08：finance.yahoo.com/news/rss.xml 已 404（靜默斷流 13 天才被
    # --stats 抓到），換 NYT Business（keyless、當日新鮮、廣度財經）。
    "https://rss.nytimes.com/services/xml/rss/nyt/Business.xml",
    "https://feeds.content.dowjones.io/public/rss/mw_topstories",
    "https://www.cnbc.com/id/100003114/device/rss/rss.html",  # CNBC Top News
    "https://www.ft.com/rss/home",
    "https://seekingalpha.com/market_currents.xml",
]

CORPUS_PATH = os.path.join(_REPO_ROOT, "data", "retrieval", "global_corpus.jsonl")

# Imported lazily inside methods so the module imports cleanly even before
# reportlab/fonts are available (e.g. during `--help`).


class FinancialReportScheduler(BaseReportScheduler):
    report_id = "financial"
    report_title = "Financial Intelligence 每日投資趨勢報告"
    default_cron = "18 6 * * *"          # 06:18 Asia/Taipei
    page_count = 7

    def sample_data(self):
        """Bundled offline dataset (used when the live source is unavailable).

        No ``signal_score``/``signal_rating`` here — the score is ALWAYS
        recomputed in ``synthesize`` (the stale sample 72 leaked into the
        Gemini cross-domain briefing and Obsidian note while the PDF showed
        the live-computed score — 2026-09-08 audit).
        """
        return {
            "_sample": True,
            "tw_margin_balance": 8970000,
            "tw_short_balance": 214000,
            "futures_net_oi": -18500,
            "vix": 28.4,
            "fear_and_greed": 24,
            "treasury_10y": 3.85,
            "treasury_2y": 3.73,
            "spread_10y2y": 0.12,
            "dxy": 102.4,
            "usdtwd": 32.15,
            "gold": 2450,
            "btc": 58500,
            "silver": 29.5,
            "copper": 4.35,
            "natgas": 2.85,
            "wti": 76.5,
            "spx": 5420,
            "ndx": 16950,
            "sox": 4880,
            "usdjpy": 145.2,
            "twii": 22100,
            "commodity_hist": {
                "gold": [{"date": f"{(i % 12) + 1:02d}/15",
                          "v": round(2400 + 30 * i + (25 if i % 7 == 0 else -12), 2)}
                         for i in range(24)],
                "btc": [{"date": f"{(i % 12) + 1:02d}/15",
                         "v": round(58000 + 600 * i - (2500 if i % 5 == 0 else 800), 2)}
                        for i in range(24)],
            },
            "macro": {
                "yield_curve": {
                    "date": "08/13/2026",
                    "curve": {"1M": 3.79, "3M": 3.81, "6M": 3.84, "1Y": 3.92,
                              "2Y": 4.15, "3Y": 4.24, "5Y": 4.35, "7Y": 4.48,
                              "10Y": 4.63, "20Y": 4.90, "30Y": 4.82},
                },
                "us10y_hist": [
                    {"date": (datetime.date(2026, 1, 2) + datetime.timedelta(weeks=i)).strftime("%m/%d/%Y"),
                     "v": round(4.62 - 0.010 * i + (0.05 if i % 7 == 0 else 0), 2)}
                    for i in range(30)
                ],
                "cpi_hist": [{"year": y, "period_name": m,
                              "value": str(round(318.0 + 1.05 * i, 1))}
                             for i, (y, m) in enumerate(zip(
                                 (["2024"] * 4 + ["2025"] * 12 + ["2026"] * 12)[:25],
                                 (["Sep", "Oct", "Nov", "Dec"] +
                                  ["Jan", "Feb", "Mar", "Apr", "May", "Jun",
                                   "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"] * 2)[:25]))],
                "core_cpi_hist": [{"year": y, "period_name": m,
                                   "value": str(round(322.0 + 0.75 * i, 1))}
                                  for i, (y, m) in enumerate(zip(
                                      (["2024"] * 4 + ["2025"] * 12 + ["2026"] * 12)[:25],
                                      (["Sep", "Oct", "Nov", "Dec"] +
                                       ["Jan", "Feb", "Mar", "Apr", "May", "Jun",
                                        "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"] * 2)[:25]))],
                "unemployment": {"value": "4.2", "year": "2026", "period_name": "July"},
            },
        }

    def fetch_data(self):
        """Best-effort real data, layered onto the sample baseline.

        All sources are keyless: Yahoo Finance, Treasury, Fear & Greed, TWSE.
        Also ingests financial news RSS into the retrieval corpus for the
        Market Intelligence page (dynamic cards).
        """
        sources = []
        data = self.sample_data()

        # 0) Financial news RSS → retrieval corpus (for Market Intelligence page)
        try:
            from core.data.fetchers import fetch_rss_items
            store = CorpusStore(CORPUS_PATH)
            # Immediate cleanup of the retired Yahoo feed's backlog (same
            # pattern as the Global scheduler's reddit purge) instead of
            # waiting 30 days for retention decay.
            store.purge_source("finance.yahoo.com")
            import concurrent.futures as _cf
            with _cf.ThreadPoolExecutor(max_workers=4) as pool:
                feeds = list(pool.map(
                    lambda url: (url, fetch_rss_items(url, limit=4)),
                    FINANCIAL_FEEDS
                ))
            for url, items in feeds:
                if items:
                    ingest_items(store, items, source=url)
            store.compact(keep_days=30)
        except Exception as exc:  # noqa: BLE001
            self.logger.warning("financial RSS ingest failed: %s", exc)

        # 1) Yahoo Finance headline quotes (keyless)
        snap = fetch_market_snapshot() or {}
        keymap = {"vix": "vix", "dxy": "dxy", "gold": "gold", "btc": "btc",
                  "wti": "wti", "silver": "silver", "copper": "copper",
                  "natgas": "natgas", "spx": "spx", "ndx": "ndx", "sox": "sox",
                  "usdjpy": "usdjpy", "usdtwd": "usdtwd", "twii": "twii"}
        for k, dk in keymap.items():
            if snap.get(k) is not None:
                data[dk] = snap[k]
        # Verdict-banner / signal-score inputs must fail visibly: None →
        # 「數據待補」. Silently keeping the sample vix=28.4 fabricated a
        # panic-buy verdict on 2026-09-04 while the real reading was ~14.
        data["vix"] = snap.get("vix")
        data["dxy"] = snap.get("dxy")
        # Live-marker set: display fields that did NOT resolve live keep the
        # offline sample value, and the PDF marks them 「(樣本)」 instead of
        # passing 2024-era numbers off as today's (2026-09-08 B案).
        data["_live_keys"] = sorted(k for k in keymap if snap.get(k) is not None)
        if snap:
            sources.append("Yahoo")

        # 1b) Commodity price history for the P5 trend charts (1-day TTL
        #     cache — daily closes don't change intraday for our purpose)
        from core.data.macro_cache import cached as _cached
        from core.data.fetchers import fetch_yahoo_history
        hist = {}
        for key, sym in (("gold", "GC=F"), ("btc", "BTC-USD")):
            series = _cached(f"commodity_{key}", 1, lambda s=sym: fetch_yahoo_history(s))
            if series and len(series) >= 20:
                hist[key] = series
        if hist:
            data["commodity_hist"] = hist

        # 2) U.S. Treasury daily yield curve — 2Y / 10Y / spread (keyless)
        tyc = fetch_treasury_yields() or {}
        if "10y" in tyc:
            data["treasury_10y"] = tyc["10y"]
            data["_live_keys"] = sorted(set(data["_live_keys"]) | {"treasury_10y"})
        if "2y" in tyc:
            data["treasury_2y"] = tyc["2y"]
            data["_live_keys"] = sorted(set(data["_live_keys"]) | {"treasury_2y"})
        for k in ("2y_prev", "10y_prev", "spread_prev"):
            if tyc.get(k) is not None:
                data[f"treasury_{k}"] = tyc[k]
        data["spread_10y2y"] = tyc.get("spread_10y2y")  # verdict input → fail visible
        if tyc:
            sources.append("Treasury")

        # 3) Fear & Greed index (keyless) — alternative.me 加密市場版 F&G，
        #    版面以「加密市場恐貪」如實標示，不冒充全市場情緒。
        fg = fetch_fear_greed()
        data["fear_and_greed"] = fg  # verdict input → fail visible
        if fg is not None:
            sources.append("F&G")

        # 4) TWSE market-wide margin / short balances (keyless, MI_MARGN sum)
        twse = fetch_twse_margin(self.date_str) or {}
        data["tw_margin_balance"] = twse.get("total_margin_balance")  # verdict input
        data["tw_short_balance"] = twse.get("total_short_balance")    # display-honest
        if twse:
            sources.append("TWSE")

        # 4b) TWSE institutional net buy/sell (legacy T86; 單位=股數加總) —
        #     取代寫死的「外資 +125 億 / 投信 +42 億」樣板。缺值 None → 待補。
        inst = fetch_twse_institutional(self.date_str) or {}
        data["tw_foreign_net_shares"] = inst.get("foreign_net_shares")
        data["tw_trust_net_shares"] = inst.get("trust_net_shares")
        data["tw_institutional_date"] = inst.get("date")
        if inst:
            sources.append("T86")

        # 4c) 高收益債信用利差（FRED keyless CSV）＋台股加權指數 MA 乖離 —
        #     取代寫死的「340 bps」與「-2.8% / -4.1%」樣板。全部 None-safe。
        from core.data.macro_cache import cached
        from core.data.fetchers import fetch_fred_series, fetch_yahoo_history
        hy = cached("hy_oas", 1, lambda: fetch_fred_series("BAMLH0A0HYM2"))
        if hy:
            data["hy_oas"] = hy
            sources.append("FRED")
        twii_hist = cached("twii_hist", 1, lambda: fetch_yahoo_history("^TWII", 3))
        if twii_hist and len(twii_hist) >= 60:
            closes = [p["v"] for p in twii_hist]
            last = closes[-1]
            ma20 = sum(closes[-20:]) / 20
            ma60 = sum(closes[-60:]) / 60
            data["twii_bias20"] = round((last - ma20) / ma20 * 100, 2)
            data["twii_bias60"] = round((last - ma60) / ma60 * 100, 2)
            data["twii_hist_last_date"] = twii_hist[-1]["date"]

        # 4d) 外資台指期淨未平倉＋台股籌碼/情緒補強（2026-09-10 上線）：
        #     TAIFEX OpenAPI（09-08 誤判無 API，實為 openapi.taifex.com.tw
        #     /v1——詳見 fetchers.fetch_taifex_foreign_futures_oi）供外資
        #     臺股期貨（TX）多空未平倉淨額與台指選 P/C 比；TWSE MI_INDEX
        #     供上市股票漲跌家數（市場廣度）。verdict 輸入 fail-visible：
        #     缺值 None（不計分、版面待補），離線全樣本模式保留樣本值。
        fut = fetch_taifex_foreign_futures_oi(self.date_str)
        if fut and fut.get("net_oi") is not None:
            data["futures_net_oi"] = fut["net_oi"]
            data["futures_oi_date"] = fut["date"]
            data["futures_trade_net"] = fut.get("trade_net")
            sources.append("TAIFEX")
        else:
            data["futures_net_oi"] = None
        pc = fetch_taifex_put_call(self.date_str)
        if pc and pc.get("pc_oi") is not None:
            data["pc_ratio_oi"] = pc["pc_oi"]
            data["pc_ratio_volume"] = pc.get("pc_volume")
            data["pc_date"] = pc.get("date")
            sources.append("TAIFEX")
        brd = fetch_twse_breadth(self.date_str)
        if brd and brd.get("advance") is not None:
            data["tw_advance"] = brd["advance"]
            data["tw_decline"] = brd["decline"]
            data["tw_breadth_date"] = brd.get("date")
            sources.append("MI_INDEX")

        # 5) Slow macro series behind a TTL cache (BLS monthly / Treasury daily);
        #    the cache file is committed back by CI so it persists across runs.
        from core.data.macro_cache import cached
        from core.data.fetchers import (fetch_treasury_curve, fetch_treasury_10y_series,
                                        fetch_bls_history, _BLS_SERIES)
        macro = {}
        curve = cached("yield_curve", 1, fetch_treasury_curve)
        if curve:
            macro["yield_curve"] = curve
        us10 = cached("us10y_hist", 1, fetch_treasury_10y_series)
        if us10:
            macro["us10y_hist"] = us10
        cpi = cached("cpi_hist", 7,
                     lambda: fetch_bls_history(_BLS_SERIES["cpi_headline"], 25))
        if cpi:
            macro["cpi_hist"] = cpi
        core_cpi = cached("core_cpi_hist", 7,
                          lambda: fetch_bls_history(_BLS_SERIES["cpi_core"], 25))
        if core_cpi:
            macro["core_cpi_hist"] = core_cpi
        unemp = cached("unemployment", 7,
                       lambda: fetch_bls_history(_BLS_SERIES["unemployment"], 1))
        if unemp:
            macro["unemployment"] = unemp[0]
        nfp = cached("nfp", 7,
                     lambda: fetch_bls_history(_BLS_SERIES["nfp"], 1))
        if nfp:
            macro["nfp"] = nfp[0]
        nfp_hist = cached("nfp_hist", 7,
                          lambda: fetch_bls_history(_BLS_SERIES["nfp"], 25))
        if nfp_hist:
            macro["nfp_hist"] = nfp_hist
        if macro:
            data["macro"] = macro
            sources.append("Macro")

        if not sources:
            return None  # triggers full sample fallback in base class
        data.pop("_sample", None)
        data["_source"] = "+".join(sources)
        return data

    def synthesize(self, data):
        from Financial_Intelligence.pdf_generator import calculate_signal_score, rating_from_score
        # ALWAYS recompute on the live-overlaid dict. The old sample carried
        # signal_score=72 and the "if missing" guard skipped the recompute, so
        # the Gemini briefing card (cross_domain.signal_lines) and the
        # Obsidian note kept quoting 72/偏多 while the PDF hero showed the
        # live score (2026-09-08: briefing 72 vs hero 60 on the same page).
        data["signal_score"] = calculate_signal_score(data)
        data["signal_rating"] = rating_from_score(data["signal_score"])

        # Pull financial news for the Market Intelligence page. Wider pools
        # per domain, then _pick_diverse caps 2/domain + 1/source so the
        # cards don't read as multiple versions of one story.
        try:
            store = CorpusStore(CORPUS_PATH)
            pools = {}
            pools["macro"] = retrieve(
                store, query="market stocks bonds federal reserve "
                             "inflation earnings economy finance",
                domain="macro", k=8, days=3) or []
            pools["geopolitics"] = retrieve(
                store, query="tariff war sanctions oil energy "
                             "trade conflict supply chain",
                domain="geopolitics", k=4, days=3) or []
            pools["it_ai"] = retrieve(
                store, query="nvidia tsmc semiconductor ai chip earnings "
                             "datacenter",
                domain="it_ai", k=3, days=3) or []
            items = _pick_diverse(pools, k=8)
            if items:
                data["market_intel"] = items

            # (G) Cross-domain briefing: fuse this report's quantitative
            # signals with the shared corpus' week-over-week trends into one
            # analyst lead card (needs GEMINI_API_KEY; skipped otherwise).
            from core.retrieval.retrieve import domain_trends, trending_keywords
            from core.cross_domain import daily_briefing
            trends = {"domains": domain_trends(store),
                      "keywords": trending_keywords(store)}
            data["trends"] = trends
            briefing = daily_briefing(data, trends, headlines=(items or [])[:3])
            if briefing:
                data["cross_domain_briefing"] = briefing
                data["_source"] = "+".join(p for p in (data.get("_source"), "Gemini") if p)
        except Exception as exc:  # noqa: BLE001
            self.logger.warning("market intel retrieval failed: %s", exc)

        return data

    def render_pdf(self, data):
        from Financial_Intelligence.pdf_generator import generate_daily_pdf
        pdf_path = os.path.join(self.output_dir, f"{self.date_str}_Financial_Intelligence_每日投資趨勢報告.pdf")
        generate_daily_pdf(pdf_path, data=data, date_str=self.date_str)
        return pdf_path

    def render_obsidian(self, data):
        from Financial_Intelligence.obsidian_writer import write_obsidian_note
        vault = os.path.join(self.output_dir, "obsidian_vault")
        return write_obsidian_note(data, output_dir=vault)

    def dispatch(self, pdf_path, data, note_path=None):
        upload_to_drive(pdf_path, folder_id=self.config.get("drive_folder_id"), subfolder=self.report_id)


def run_daily_pipeline(date_str=None, output_dir=None):
    """Convenience entry point (preserves the original public API)."""
    return FinancialReportScheduler(date_str=date_str, output_dir=output_dir).run()


if __name__ == "__main__":
    run_daily_pipeline()
