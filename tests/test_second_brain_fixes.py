"""Regression tests for upstream bugs surfaced by the Obsidian_Library Second Brain audit."""
import datetime
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import pytest

from core.data import divination
from Financial_Intelligence.obsidian_writer import build_note_content as fin_md
from Innovation_Intelligence import analysis as inno_a
from Investigation_Intelligence.obsidian_writer import _md as inv_md
from Spiritual_Intelligence.obsidian_writer import ObsidianVaultWriter


def test_spiritual_execute_writeback_uses_rendered_systems_from_data(tmp_path):
    """execute_writeback(date, data=...) must pass _systems_rendered into the detail MD."""
    writer = ObsidianVaultWriter(vault_path=str(tmp_path))
    rendered = [{
        "id": "SYS_HD", "title": "人類圖",
        "spotlight": "📍 流日太陽閘門 58.4《兌為澤》・兌悅",
        "system_data_summary": "流日太陽閘門 58 兌為澤｜線 4",
        "what": "今日真實流日覺察",
        "content_source": "template",
    }]
    detail_path = writer.execute_writeback("2026-12-29", data={"_systems_rendered": rendered})
    text = open(detail_path, encoding="utf-8").read()
    assert "58.4《兌為澤》" in text
    assert "4.2 閘門" not in text


def test_ziwei_motto_keywords_and_classic_match_ziwei_transit_with_natal_branch():
    """Passing natal_cmd_branch aligns SYS_ZW across ziwei_transit, motto_keywords, daily_classic."""
    pytest.importorskip("lunar_python")
    ds, natal_branch = "2026-12-29", "戌"
    zt = divination.ziwei_transit(ds, natal_cmd_branch=natal_branch)
    kw = divination.motto_keywords(ds, natal_cmd_branch=natal_branch)
    cl = divination.daily_classic(ds, "SYS_ZW", natal_cmd_branch=natal_branch)
    expected_palace = divination.zw_palace_for(zt["day_branch"], natal_branch)
    assert f"落本命{expected_palace}" in zt["system_data_summary"]
    assert f"流日命宮{expected_palace}" in kw["SYS_ZW"]
    assert f"落於{expected_palace}" in cl


@pytest.mark.parametrize("ds,expected_jie", [
    ("2026-10-08", "寒露"),
    ("2026-11-07", "立冬"),
    ("2026-12-07", "大雪"),
])
def test_bazi_transitions_report_exact_solar_term_not_previous(ds, expected_jie):
    """Month-pillar solar-term transitions must report the Jie that starts the new month."""
    pytest.importorskip("lunar_python")
    hits = divination.transitions(ds)
    assert any(f"交{expected_jie}" in h for h in hits), hits


def test_meihua_covers_beyond_8_adjacent_hexagrams_and_liuyao_has_odd_lines():
    """Meihua must not lock to 8 adjacent trigrams; Liu Yao must produce odd & even lines."""
    pytest.importorskip("lunar_python")
    start = datetime.date(2026, 10, 1)
    meihua_hexes = set()
    liuyao_lines = set()
    for offset in range(60):
        ds = (start + datetime.timedelta(days=offset)).isoformat()
        mh = divination.iching_transit(ds)
        ly = divination.liuyao_transit(ds)
        meihua_hexes.add(mh["system_data_summary"].split("｜")[0])
        liuyao_lines.add(ly["moving_line"])
    assert len(meihua_hexes) > 12, f"Meihua collapsed to {len(meihua_hexes)} hexagrams"
    assert {1, 3, 5} & liuyao_lines, f"Liu Yao never produced odd moving lines: {liuyao_lines}"
    assert {2, 4, 6} & liuyao_lines, f"Liu Yao never produced even moving lines: {liuyao_lines}"


def test_investigation_md_never_renders_raw_none_or_nonex():
    """Missing turnover/vol_ratio must render as 待補, never None / Nonex."""
    data = {
        "as_of": "2026-12-08",
        "market": {
            "now": {"close": 38500.0, "chg_pct": -0.5, "ret20": -2.1,
                    "turnover": None, "vol_ratio": None},
            "entry": ("sell", "不宜買進・空頭趨勢"),
            "ma_arr": None, "macd_state": None,
        },
        "breadth": {"bull": 2, "range": 10, "bear": 20},
        "sectors": [],
    }
    md = inv_md(data, "2026-12-08")
    assert "None" not in md
    assert "成交金額 待補（量比 待補）" in md


def test_financial_obsidian_table_is_dynamic_not_static_boilerplate():
    """Financial MD 5-market table must reflect _market_verdicts, not hardcoded boilerplate."""
    data = {
        "tw_margin_balance": 9_965_000,   # high leverage → sell (減碼)
        "vix": 14.82,                      # low volatility → hold (低波動觀望), NOT 恐慌買點
        "spread_10y2y": None,              # missing → neutral (數據待補)
        "dxy": 106.4,                      # strong USD → hold (美元強勢)
        "fear_and_greed": 72,              # greed → hold (貪婪區)
        "treasury_10y": 3.85,              # not in _live_keys & no Treasury in _source → (樣本)
        "usdtwd": 33.10, "gold": 3600, "btc": 48000,
        "_live_keys": ["vix", "dxy", "usdtwd", "gold", "btc"],
        "_source": "Yahoo+TWSE",
        "signal_score": 55, "signal_rating": "🟡 中性觀望 / 等待訊號確認",
    }
    md = fin_md(data, "2026-12-29")
    assert "恐慌指數攀升至買點" not in md
    assert "融資洗盤完畢" not in md
    assert "亞幣匯率止跌回升" not in md
    assert "🔴 減碼" in md
    assert "🟡 低波動觀望" in md
    assert "⚪ 數據待補" in md
    assert "3.85% (樣本)" in md


def test_innovation_gdacs_outage_does_not_retrigger_new_alerts():
    """A transient GDACS outage (None) must not cause ongoing alerts to re-fire as 'new'."""
    alert = {"id": "DR100", "type": "DR", "alert": "Orange", "country": "Brazil", "name": "Drought"}
    day1 = inno_a.build({}, datetime.date(2026, 12, 21))
    day1["gdacs"] = [alert]
    day2_outage = inno_a.build({}, datetime.date(2026, 12, 22))
    day2_outage["gdacs"] = None
    day3_recover = inno_a.build({}, datetime.date(2026, 12, 23))
    day3_recover["gdacs"] = [alert]

    state = {"snapshots": {
        "2026-12-21": inno_a.snapshot(day1),
        "2026-12-22": inno_a.snapshot(day2_outage),
    }}
    assert state["snapshots"]["2026-12-22"]["gdacs"] is None
    _, changes = inno_a.diff_with_previous(day3_recover, state)
    assert not any("新增橙色災害警報" in txt for _, txt in changes), changes


def test_digest_meta_uses_null_for_missing_source_chain():
    """Missing source_chain must serialize as JSON null, never empty string."""
    from core.obsidian_writer import digest_meta
    assert digest_meta("global", "2026-12-31")["source_chain"] is None
    assert digest_meta("global", "2026-12-31", "")["source_chain"] is None
    assert digest_meta("global", "2026-12-31", "RSS+Gemini")["source_chain"] == "RSS+Gemini"


def test_retrieval_ingest_filters_literal_test_posts_without_dropping_real_news():
    """Literal test posts must be dropped at ingest while real tech test news passes."""
    from core.retrieval.ingest import is_noise
    for bad in ("test", "Test Post", "[TEST]", "測試", "測試文章"):
        assert is_noise(bad), f"expected noise: {bad!r}"
    for good in ("SpaceX test flight reaches orbit", "AI testing frameworks benchmark"):
        assert not is_noise(good), f"false positive noise: {good!r}"


def test_financial_dxy_above_resistance_wording_and_offline_sample_flag():
    """DXY > 104.5 says 突破阻力 (not 逼近), and offline sample_data is explicitly flagged."""
    from Financial_Intelligence.cloud_daily_financial_report_scheduler import FinancialReportScheduler
    from Financial_Intelligence.obsidian_writer import build_digest as fin_digest
    from Financial_Intelligence.pdf_generator import _market_verdicts

    v_above = _market_verdicts({"dxy": 106.98})["forex"]
    assert "突破阻力 104.5" in v_above[3]
    assert "逼近" not in v_above[3]

    sample = FinancialReportScheduler(date_str="2026-12-31").sample_data()
    assert sample.get("_sample") is True
    dig = fin_digest(sample, "2026-12-31")
    assert dig["sample"] is True
    assert dig["meta"]["source_chain"] == "sample"
    md = fin_md(sample, "2026-12-31")
    assert "離線樣本" in md
    assert "TWSE MI_MARGN 即時加總" not in md


def test_spiritual_fallback_templates_do_not_contradict_live_readings():
    """Editorial fallback copy for Astro/Ziwei/I-Ching must not hardcode stale transits or hexagrams."""
    from Spiritual_Intelligence.systems_data import SYSTEMS_CONFIG
    by_id = {s["id"]: s for s in SYSTEMS_CONFIG}
    assert "火星方相月亮" not in by_id["SYS_AST"]["what"]
    assert "天機化祿" not in by_id["SYS_ZW"]["what"]
    assert "太陽化忌" not in by_id["SYS_ZW"]["what"]
    assert "澤山咸" not in by_id["SYS_ICHING"]["what"]
    assert "澤山咸" not in by_id["SYS_ICHING"]["harmony_note"]



def test_spiritual_fallback_config_has_no_stale_hardcoded_transits():
    """Offline fallback spotlight/summary must not freeze a specific day's transit or hexagram."""
    from Spiritual_Intelligence.systems_data import SYSTEMS_CONFIG
    blob = "\n".join(f"{s['spotlight']}\n{s['system_data_summary']}" for s in SYSTEMS_CONFIG)
    for stale in ("4.2 閘門", "Orb 0.2°", "太陽：白羊座", "乾上坤下", "第五爻", "澤山咸"):
        assert stale not in blob, stale
