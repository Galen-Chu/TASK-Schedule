#!/usr/bin/env python3
"""Investigation Intelligence — 台股技術趨勢日報 scheduler (fourth daily report).

Pipeline: accumulate TWSE history (missing sessions only) → leader-stock
OHLC from Yahoo → indicators + rule-based trend/entry model → 7-page PDF +
markdown + JSON digest → Drive ``ScheduleReport/financial_investigation`` (DRIVE_FOLDER_ID = ScheduleReport).

Runs in the same 06:18 Taipei CI job as the other daily reports, so the
newest session is the previous trading day's close. Deterministic — no LLM.
"""
import datetime
import os
import sys
import time

_REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if _REPO_ROOT not in sys.path:
    sys.path.insert(0, _REPO_ROOT)

from core.scheduler_base import BaseReportScheduler, today_str
from core.data import twse_history as H
from core.data.fetchers import fetch_yahoo_ohlc
from core.dispatch.drive_uploader import upload_to_drive
from Investigation_Intelligence.analysis import build_analysis, sample_chips, sample_stores

# Relative to DRIVE_FOLDER_ID, which IS the ScheduleReport folder — the
# file lands in ScheduleReport/financial_investigation.
DRIVE_PATH = "financial_investigation"


class TWStockReportScheduler(BaseReportScheduler):
    report_id = "twstock"
    report_title = "Investigation Intelligence 台股技術趨勢日報"
    default_cron = "18 6 * * *"          # same CI job as the other daily reports
    page_count = 7

    def sample_data(self):
        taiex, sectors, leader_ohlc = sample_stores(self.date_str)
        leaders = {s: {"code": c, "name": n, "cap": None}
                   for s, (c, n) in H.FALLBACK_LEADERS.items()}
        data = build_analysis(taiex, sectors, leaders, leader_ohlc, self.date_str,
                              sample_chips(taiex))
        data.update({"_sample": True, "_source": "sample", "leaders_as_of": ""})
        return data

    def fetch_data(self):
        report_day = datetime.date.fromisoformat(self.date_str)
        today = datetime.date.fromisoformat(today_str())
        end = min(report_day, today)
        sources, notes = [], []

        try:
            taiex, n = H.update_taiex(end)
            sources.append("TWSE")
            notes.append(f"TAIEX +{n}")
        except Exception as exc:  # noqa: BLE001 — stale store still renders
            self.logger.warning("TAIEX 更新失敗（%s），沿用歷史庫", exc)
            taiex = H.load_store("taiex.json", {})
        try:
            sectors, n = H.update_sectors(end, max_calls=20, today=today)
            notes.append(f"sectors +{n}")
        except Exception as exc:  # noqa: BLE001
            self.logger.warning("類股更新失敗（%s），沿用歷史庫", exc)
            sectors = H.load_store("sectors.json", {"days": {}, "no_trade": []})
        try:
            leaders = H.update_leaders(today)
        except Exception as exc:  # noqa: BLE001
            self.logger.warning("龍頭股名單更新失敗（%s）", exc)
            leaders = H.load_store("leaders.json", {})
        lead_map = leaders.get("map") or {s: {"code": c, "name": n, "cap": None}
                                          for s, (c, n) in H.FALLBACK_LEADERS.items()}
        try:
            # 籌碼: the last 40 known sessions — fills new days and late margin tables
            recent = sorted(d for d in sectors.get("days", {}) if d <= end.isoformat())[-40:]
            chips, n = H.update_chips(recent, max_calls=12)
            notes.append(f"chips +{n}")
        except Exception as exc:  # noqa: BLE001 — chips panels render 「待補」
            self.logger.warning("籌碼更新失敗（%s），沿用歷史庫", exc)
            chips = H.load_store("chips.json", {"days": {}})

        if len(taiex) < 70 or not sectors.get("days"):
            self.logger.warning("歷史庫不足（TAIEX %d 日）——請先跑 scripts/backfill_twstock.py",
                                len(taiex))
            return None

        leader_ohlc, missing = {}, []
        for i, (sec, info) in enumerate(lead_map.items()):
            if i:
                time.sleep(0.25)
            rows = fetch_yahoo_ohlc(f"{info['code']}.TW", months=6)
            if rows:
                leader_ohlc[sec] = rows
            else:
                missing.append(info["code"])
        if leader_ohlc:
            sources.append("Yahoo")
        if missing:
            self.logger.warning("龍頭股 OHLC 缺 %d 檔：%s（KD 標待補）", len(missing), ",".join(missing))

        data = build_analysis(taiex, sectors, lead_map, leader_ohlc, end.isoformat(), chips)
        data.update({
            "_sample": False,
            "_source": "+".join(sources) or "store",
            "_update_notes": notes,
            "leaders_as_of": leaders.get("as_of", ""),
            "leader_missing": missing,
        })
        self.logger.info("twstock 資料截至 %s（%s）", data.get("as_of"), "，".join(notes))
        return data

    def render_pdf(self, data):
        from Investigation_Intelligence.pdf_generator import generate_twstock_pdf
        pdf_path = os.path.join(self.output_dir, f"{self.date_str}_Investigation_Intelligence_台股技術趨勢日報.pdf")
        generate_twstock_pdf(pdf_path, data=data, date_str=self.date_str)
        return pdf_path

    def render_obsidian(self, data):
        from Investigation_Intelligence.obsidian_writer import write_obsidian_note
        vault = os.path.join(self.output_dir, "obsidian_vault")
        return write_obsidian_note(data, output_dir=vault, date_str=self.date_str)

    def dispatch(self, pdf_path, data, note_path=None):
        upload_to_drive(pdf_path, folder_id=self.config.get("drive_folder_id"),
                        subfolder=DRIVE_PATH)


def run_daily_pipeline(date_str=None, output_dir=None):
    return TWStockReportScheduler(date_str=date_str, output_dir=output_dir).run()


if __name__ == "__main__":
    run_daily_pipeline()
