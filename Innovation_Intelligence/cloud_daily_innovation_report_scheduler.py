#!/usr/bin/env python3
"""Innovation Intelligence — 全球生態脈動與轉折報告 scheduler (sixth daily report).

Earth-system pulse (atmosphere, greenhouse gases, ocean, ice, geosphere,
space weather), turning-point detection with a Gymnasium back-test sandbox,
the human response (energy transition, emissions) and the Taiwan local
layer (weather, air quality, rivers). Public report — no private data.
"""
import datetime
import os
import sys

_REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if _REPO_ROOT not in sys.path:
    sys.path.insert(0, _REPO_ROOT)

from core.scheduler_base import BaseReportScheduler, today_str
from core.dispatch.drive_uploader import upload_to_drive

DRIVE_PATH = "global_innovation"        # relative to DRIVE_FOLDER_ID (= ScheduleReport)


class InnovationReportScheduler(BaseReportScheduler):
    report_id = "innovation"
    report_title = "Innovation Intelligence 全球生態脈動與轉折報告"
    default_cron = "18 6 * * *"
    page_count = 7

    def _finish(self, data, raw_keys_ok, total):
        from Innovation_Intelligence import analysis as A
        data["sources_ok_n"] = len(raw_keys_ok)
        data["sources_total"] = total
        data["sources_missing"] = data.get("sources_missing") or []
        state = A.load_state()
        since, changes = A.diff_with_previous(data, state)
        data["changes"], data["changes_since"] = changes, since
        data["trajectory"] = A.trajectory(state, data)
        # persist only for today's real run with live data (tests, back-dated
        # runs and all-sources-failed runs never write — an empty snapshot
        # would make tomorrow report every event as "new")
        if self.date_str == today_str() and raw_keys_ok:
            state.setdefault("snapshots", {})[self.date_str] = A.snapshot(data)
            A.save_state(state)
        return data

    def fetch_data(self):
        from Innovation_Intelligence import analysis as A
        day = datetime.date.fromisoformat(self.date_str)
        raw = A.collect(day)
        data = A.build(raw, day)
        data["sources_missing"] = sorted(k for k, v in raw.items() if not v)
        data["_source"] = f"{len(data['sources_ok'])}/{len(raw)} sources"
        return self._finish(data, data["sources_ok"], len(raw))

    def sample_data(self):
        """Every source failed: render the full layout with 「數據待補」."""
        from Innovation_Intelligence import analysis as A
        day = datetime.date.fromisoformat(self.date_str)
        data = A.build({}, day)
        data["sources_missing"] = ["全部"]
        data["_source"] = "none"
        return self._finish(data, [], 21)

    def render_pdf(self, data):
        from Innovation_Intelligence.pdf_generator import generate_pdf
        path = os.path.join(self.output_dir, f"{self.date_str}_Innovation_Intelligence_全球生態脈動與轉折報告.pdf")
        generate_pdf(path, data, self.date_str)
        return path

    def render_obsidian(self, data):
        from Innovation_Intelligence.obsidian_writer import write_obsidian_note
        return write_obsidian_note(data, os.path.join(self.output_dir, "obsidian_vault"), self.date_str)

    def dispatch(self, pdf_path, data, note_path=None):
        upload_to_drive(pdf_path, folder_id=self.config.get("drive_folder_id"), subfolder=DRIVE_PATH)


def run_daily_pipeline(date_str=None, output_dir=None):
    return InnovationReportScheduler(date_str=date_str, output_dir=output_dir).run()


if __name__ == "__main__":
    run_daily_pipeline()
