#!/usr/bin/env python3
"""Incarnation Intelligence — 靈魂回溯與生成計劃 scheduler (fifth daily report).

Human Design daily transit × natal chart, embodied and made concrete, with a
7-day look back (incl. the private journal) and a 7-day look ahead.

PRIVATE-PDF / PUBLISHABLE-DIGEST split (Galen 2026-12-11「私人但可公開」):
the 7-page PDF may contain journal-derived retrospective text and stays in
``<output>/private/`` — Drive upload only; the CI artifact globs never pick
it up. The markdown note + JSON digest contain chart facts and the forward
plan only (no journal text — pinned by tests/test_incarnation.py) and are
written to the public ``output/obsidian_vault/`` under the Library filename
contract, riding the daily-notes artifact into
Obsidian_Library ``raw/reports/{date}/``.
"""
import os
import sys

_REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if _REPO_ROOT not in sys.path:
    sys.path.insert(0, _REPO_ROOT)

from core.scheduler_base import BaseReportScheduler
from core.dispatch.drive_uploader import upload_to_drive

# Relative to DRIVE_FOLDER_ID (= ScheduleReport): ScheduleReport/spiritual_incarnation
DRIVE_PATH = "spiritual_incarnation"
PRIVATE_SUBDIR = "private"


class IncarnationReportScheduler(BaseReportScheduler):
    report_id = "incarnation"
    report_title = "Incarnation Intelligence 靈魂回溯與生成計劃"
    default_cron = "18 6 * * *"          # same CI job as the other daily reports
    page_count = 7

    @property
    def private_dir(self):
        d = os.path.join(self.output_dir, PRIVATE_SUBDIR)
        os.makedirs(d, exist_ok=True)
        return d

    def _birth(self):
        from core.data import human_design as H
        from core.data.natal import BIRTH_DATE, BIRTH_HOUR_UTC, BIRTH_PLACE
        y, m, d = BIRTH_DATE
        local_h = BIRTH_HOUR_UTC + 8
        label = f"{y}-{m:02d}-{d:02d} {int(local_h):02d}:{round((local_h % 1) * 60):02d} {BIRTH_PLACE}"
        return H.birth_utc(BIRTH_DATE, BIRTH_HOUR_UTC), label

    def fetch_data(self):
        from Incarnation_Intelligence.analysis import build
        birth, label = self._birth()
        data = build(self.date_str, birth)
        data.update({"birth_label": label, "_source": "swisseph"
                     + ("+journal" if data.get("journal") else "")})
        return data

    def sample_data(self):
        # Swiss Ephemeris is local, so fetch_data only fails if pyswisseph is
        # missing — then there is nothing honest to render; let it raise.
        raise RuntimeError("pyswisseph 不可用，無法計算人類圖")

    def render_pdf(self, data):
        from Incarnation_Intelligence.pdf_generator import generate_incarnation_pdf
        path = os.path.join(self.private_dir,
                            f"{self.date_str}_Incarnation_Intelligence_靈魂回溯與生成計劃.pdf")
        generate_incarnation_pdf(path, data, self.date_str)
        return path

    def render_obsidian(self, data):
        from Incarnation_Intelligence.obsidian_writer import write_obsidian_note
        # 私人但可公開（2026-12-11）：MD/JSON 走公開 obsidian_vault →
        # daily-notes artifact → Obsidian_Library raw/reports/（檔名即契約）。
        # PDF 維持私人（render_pdf → output/private/ → Drive only）。
        return write_obsidian_note(data, os.path.join(self.output_dir, "obsidian_vault"),
                                   self.date_str)

    def dispatch(self, pdf_path, data, note_path=None):
        upload_to_drive(pdf_path, folder_id=self.config.get("drive_folder_id"),
                        subfolder=DRIVE_PATH)


def run_daily_pipeline(date_str=None, output_dir=None):
    return IncarnationReportScheduler(date_str=date_str, output_dir=output_dir).run()


if __name__ == "__main__":
    run_daily_pipeline()
