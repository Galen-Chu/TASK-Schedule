#!/usr/bin/env python3
"""Spiritual Intelligence — daily report scheduler.

Triggered daily at **06:18 Asia/Taipei** (``18 6 * * *``). Built on
:class:`core.scheduler_base.BaseReportScheduler`.

All five occult systems are now computed live each day (Swiss Ephemeris for
Western astrology + Human Design gates; lunar_python for Bazi/Ziwei; Mei Hua
for I-Ching) via :mod:`core.data.divination`. Any system that fails to compute
keeps its static sample entry. Personal data (name, email, Drive folder) is
read from config / environment — never committed in source.
"""
import os
import sys

_REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if _REPO_ROOT not in sys.path:
    sys.path.insert(0, _REPO_ROOT)

from core.scheduler_base import BaseReportScheduler
from core.data import divination
from core.dispatch.drive_uploader import upload_to_drive
from core.dispatch.gmail_dispatcher import send_digest
from core.retrieval import CorpusStore, ingest_items, retrieve

# Spiritual/wellness RSS — ingested into the shared corpus (Phase 3 H1)
SPIRITUAL_FEEDS = [
    "https://www.biddytarot.com/blog/feed/",
    "https://www.mindful.org/feed/",
    "https://www.elephantjournal.com/feed/",
    "https://astrostyle.com/feed/",
]
CORPUS_PATH = os.path.join(_REPO_ROOT, "data", "retrieval", "global_corpus.jsonl")


class SpiritualReportScheduler(BaseReportScheduler):
    report_id = "spiritual"
    report_title = "Spiritual Intelligence 每日覺察運勢報告"
    default_cron = "18 6 * * *"             # 06:18 Asia/Taipei
    page_count = 7

    # ---- config (no PII in source) ----------------------------------------
    def _profile(self):
        """Load birth/natal profile from config, with a sanitized fallback."""
        path = self.config.get("birth_profile_path") or os.path.join(
            _REPO_ROOT, "config", "birth-profile.yaml"
        )
        if os.path.isfile(path):
            try:
                import yaml
                with open(path, "r", encoding="utf-8") as f:
                    return yaml.safe_load(f) or {}
            except Exception as exc:  # noqa: BLE001
                self.logger.warning("birth-profile.yaml 載入失敗 (%s)；使用預設值。", exc)
        return {
            "user": {"name": "(本命設定檔未提供)", "timezone": "Asia/Taipei"},
            "location": "臺北市",
        }

    # ---- stages -----------------------------------------------------------
    def sample_data(self):
        from Spiritual_Intelligence.systems_data import spotlight_map
        return {"transit": spotlight_map()}

    def fetch_data(self):
        """Compute live readings for all systems + ingest spiritual RSS (Phase 3 H1).

        Returns a dict whose ``systems`` field maps system_id -> spotlight/
        summary strings. Spiritual/wellness RSS items are ingested into the
        shared retrieval corpus. Returns None only if nothing computed AND
        no RSS items (full sample fallback).
        """
        # Phase 3 H1: ingest spiritual RSS into the shared corpus
        try:
            from core.data.fetchers import fetch_rss_items
            store = CorpusStore(CORPUS_PATH)
            for url in SPIRITUAL_FEEDS:
                items = fetch_rss_items(url, limit=4)
                if items:
                    ingest_items(store, items, source=url)
            store.compact(keep_days=30)
        except Exception as exc:  # noqa: BLE001
            self.logger.warning("spiritual RSS ingest failed: %s", exc)

        # 示範本命（Galen）：紫微流日命宮以本命十二宮對照；占星摘要的上升
        # 以本命上升取代「(預設)」。任何 natal 失敗都不影響流日計算。
        from core.data import natal as _natal
        natal_zw = _natal.natal_ziwei() or {}
        natal_cmd = natal_zw.get("cmd_branch")
        natal_bz = _natal.natal_bazi() or {}
        day_master = natal_bz.get("day_master")      # 示範本命日主（十神對照用）

        transits = divination.all_transits(self.date_str, natal_cmd_branch=natal_cmd,
                                           day_master=day_master)
        if not transits:
            return None
        natal_astro = _natal.natal_astro() or {}
        if natal_astro.get("asc") is not None and transits.get("SYS_AST"):
            from core.data.natal import _sign_zh
            old_sum = transits["SYS_AST"].get("system_data_summary", "")
            transits["SYS_AST"]["system_data_summary"] = old_sum.replace(
                "上升 獅子座・預設", f"上升 {_sign_zh(natal_astro['asc'])}・本命")
        return {"_source": "divination", "systems": transits}

    def synthesize(self, data):
        """Phase 3 H1: retrieve spiritual domain items for the PDF news section."""
        try:
            store = CorpusStore(CORPUS_PATH)
            items = retrieve(store, query="spiritual meditation tarot astrology mindfulness wellness",
                              domain="spiritual", k=4, days=7)
            if items:
                data["spiritual_intel"] = items
        except Exception as exc:  # noqa: BLE001
            self.logger.warning("spiritual retrieval failed: %s", exc)
        # 當日關鍵詞（與 spotlight 同源）＋示範本命對照＋轉換點偵測——皆 None-safe
        try:
            from core.data import natal as _natal
            dm = (_natal.natal_bazi() or {}).get("day_master")
            natal_cmd = (_natal.natal_ziwei() or {}).get("cmd_branch")
            data["motto_keywords"] = divination.motto_keywords(
                self.date_str, day_master=dm, natal_cmd_branch=natal_cmd)
            data["natal_section"] = _natal.build_natal_section(self.date_str)
            data["transitions"] = divination.transitions(self.date_str)
        except Exception as exc:  # noqa: BLE001
            self.logger.warning("natal/keywords/transitions failed: %s", exc)

        # 本日經典：大環境流日的白話註腳（LLM 主、daily_classic 確定性
        # fallback）。2026-09-10 起每系統一則——七種角度看同一個大環境，
        # 干支前綴移除；LLM 路徑每日 7 呼叫（+6），仍在額度守門 60 內。
        try:
            from core import llm
            from core.text_clean import strip_html
            from Spiritual_Intelligence.systems_data import SYSTEMS_CONFIG
            from core.data import natal as _natal
            dm = (_natal.natal_bazi() or {}).get("day_master")
            natal_cmd = (_natal.natal_ziwei() or {}).get("cmd_branch")
            classics = {}
            systems = (data or {}).get("systems") or {}
            for cfg in SYSTEMS_CONFIG:
                sid = cfg["id"]
                line = divination.daily_classic(
                    self.date_str, sid, day_master=dm, natal_cmd_branch=natal_cmd)
                if llm.is_available():
                    spot = strip_html(
                        (systems.get(sid) or {}).get("spotlight", cfg["spotlight"]))
                    llm_line = llm.spiritual_daily_classic(
                        cfg["title"], spot, (data or {}).get("transitions") or [])
                    if llm_line:
                        line = llm_line
                    else:
                        self.logger.warning("LLM classic missing (fallback kept): %s", sid)
                if line:
                    classics[sid] = line
            if classics:
                data["daily_classic"] = classics
        except Exception as exc:  # noqa: BLE001
            self.logger.warning("daily classic failed: %s", exc)

        # 五維度論述與三段式導引：LLM 依「流日×本命」生成（無 key / 失敗 /
        # 解析不全 → 保留編輯樣板，絕不半空渲染——2026-08-31 空回應教訓）。
        try:
            from core import llm
            from core.text_clean import strip_html
            from Spiritual_Intelligence.systems_data import SYSTEMS_CONFIG
            if llm.is_available():
                briefs = {}
                for cfg in SYSTEMS_CONFIG:
                    sid = cfg["id"]
                    systems = (data or {}).get("systems") or {}
                    spot = strip_html((systems.get(sid) or {}).get("spotlight", cfg["spotlight"]))
                    nat = (data.get("natal_section") or {}).get(sid) or {}
                    brief = llm.spiritual_system_brief(
                        cfg["title"], cfg["subtitle"], spot,
                        strip_html(nat.get("params", "")),
                        strip_html(nat.get("compare", "")),
                        (data.get("motto_keywords") or {}).get(sid, ""))
                    if brief:
                        briefs[sid] = brief
                        self.logger.info("LLM brief ok: %s", sid)
                    else:
                        self.logger.warning("LLM brief missing (template kept): %s", sid)
                if briefs:
                    data["llm_briefs"] = briefs
                    data["_source"] = (data.get("_source") or "") + "+Gemini論述"
        except Exception as exc:  # noqa: BLE001
            self.logger.warning("spiritual LLM briefs failed: %s", exc)
        return data

    def render_pdf(self, data):
        import copy
        from Spiritual_Intelligence.pdf_generator import generate_pdf_report
        from Spiritual_Intelligence.systems_data import SYSTEMS_CONFIG

        profile = self._profile()
        location = profile.get("location") or "臺北市"

        # Overlay today's computed spotlight/summary onto whichever systems
        # resolved; the rest keep their static sample entry. LLM briefs（流日×
        # 本命）覆蓋五維度與三段式，缺者保留樣板並標示來源（AI/樣板分明）。
        systems = SYSTEMS_CONFIG
        overlay = (data or {}).get("systems") or {}
        briefs = (data or {}).get("llm_briefs") or {}
        if overlay or briefs:
            systems = copy.deepcopy(SYSTEMS_CONFIG)
            for cfg in systems:
                hit = overlay.get(cfg["id"])
                if hit:
                    cfg["spotlight"] = hit["spotlight"]
                    cfg["system_data_summary"] = hit["system_data_summary"]
                brief = briefs.get(cfg["id"])
                if brief:
                    dims = []
                    for (title, _old_text), new_text in zip(cfg["dimensions"], brief["dimensions"]):
                        dims.append((title, new_text))
                    if len(dims) == len(cfg["dimensions"]):
                        cfg["dimensions"] = dims
                    cfg["what"] = brief["what"]
                    cfg["why"] = brief["why"]
                    if brief.get("action"):
                        cfg["action"] = [f"{i}. {t}" for i, t in enumerate(brief["action"], 1)]
                    cfg["harmony_note"] = brief["harmony_note"]
                    cfg["content_source"] = "AI"
                else:
                    cfg["content_source"] = "template"

        # The Obsidian JSON digest serializes exactly what the PDF renders
        # (live overlay + LLM briefs applied), not the static SYSTEMS_CONFIG.
        data["_systems_rendered"] = systems
        data["_render_location"] = location

        pdf_path = os.path.join(self.output_dir, f"{self.date_str}_Spiritual_Intelligence_每日覺察運勢報告.pdf")
        generate_pdf_report(
            pdf_path, date_str=self.date_str, location=location, systems=systems,
            spiritual_intel=(data or {}).get("spiritual_intel"),
            keywords=(data or {}).get("motto_keywords") or {},
            natal=(data or {}).get("natal_section") or {},
            trans=(data or {}).get("transitions") or [],
            classic=(data or {}).get("daily_classic"))
        return pdf_path

    def render_obsidian(self, data):
        from Spiritual_Intelligence.obsidian_writer import ObsidianVaultWriter
        vault = os.path.join(self.output_dir, "obsidian_vault")
        writer = ObsidianVaultWriter(vault_path=vault)
        return writer.execute_writeback(self.date_str, data=data)

    def dispatch(self, pdf_path, data, note_path=None):
        link = upload_to_drive(pdf_path, folder_id=self.config.get("drive_folder_id"), subfolder=self.report_id)
        profile = self._profile()
        email = self.config.get("notify_email") or profile.get("user", {}).get("email")
        if email:
            send_digest(
                email,
                f"Spiritual Intelligence 每日覺察運勢報告 ({self.date_str})",
                f"今日報告已產出：{os.path.basename(pdf_path)}" + (f"\nDrive: {link}" if link else ""),
                attachments=[pdf_path],
            )


def run_daily_pipeline(date_str=None, output_dir=None):
    """Convenience entry point (preserves the original public API)."""
    return SpiritualReportScheduler(date_str=date_str, output_dir=output_dir).run()


if __name__ == "__main__":
    run_daily_pipeline()
