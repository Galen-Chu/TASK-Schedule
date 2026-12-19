"""靈魂回溯與生成計劃 (incarnation): HD engine, journal privacy, layout."""
import datetime
import os
import re
import tempfile

import pytest

swe = pytest.importorskip("swisseph")

from core.data import human_design as H  # noqa: E402
from Incarnation_Intelligence import content as C  # noqa: E402
from Incarnation_Intelligence import journal as J  # noqa: E402


# ---- chart structure ---------------------------------------------------------------
def test_tables_are_complete():
    assert len(H.GATE_CENTER) == 64 and len(H.CHANNELS) == 36
    assert set(C.GATES) == set(range(1, 65))
    assert set(C.CHANNELS) == set(H.CHANNELS)
    assert set(C.CENTERS) == set(H.CENTER_GATES)


@pytest.mark.parametrize("gates,ctype,auth", [
    ([], "reflector", "lunar"),
    ([1, 8], "projector", "self_projected"),         # G–throat, no motor
    ([21, 45], "manifestor", "ego_manifested"),      # heart (motor)–throat
    ([20, 34], "manifesting_generator", "sacral"),   # sacral–throat
    ([5, 15], "generator", "sacral"),                # sacral–G only
    ([6, 59, 5, 15], "generator", "emotional"),      # emotional outranks sacral
    ([24, 61], "projector", "mental"),               # head–ajna only
])
def test_type_and_authority_rules(gates, ctype, auth):
    chans = H.channels_from_gates(gates)
    centers = H.defined_centers(chans)
    t = H.chart_type(centers, chans)
    assert t == ctype
    assert H.authority(centers, chans, t) == auth


def test_definition_counts_components():
    chans = H.channels_from_gates([7, 31, 24, 61, 34, 57])
    assert H.definition(H.defined_centers(chans), chans) == "triple_split"
    chans = H.channels_from_gates([1, 8, 20, 34])         # throat links both
    assert H.definition(H.defined_centers(chans), chans) == "single"


# Galen's official chart (screenshot supplied 2026-11-29), order:
# sun, earth, moon, north node, south node, mercury … pluto.
_ORDER = ["sun", "earth", "moon", "north_node", "south_node", "mercury", "venus",
          "mars", "jupiter", "saturn", "uranus", "neptune", "pluto"]
_OFFICIAL = {
    "design": ["60.1", "56.1", "31.1", "44.5", "24.5", "13.3", "9.5", "59.2", "9.3",
               "37.5", "60.1", "61.3", "14.6"],
    "personality": ["42.5", "32.5", "57.6", "28.4", "27.4", "42.6", "22.5", "7.3", "5.4",
                    "22.3", "60.5", "61.6", "34.1"],
}


def test_matches_official_chart_all_26_activations():
    """26/26 gate.line equal to the official chart. The node lines (28.4 /
    44.5) only match with the TRUE node — the mean node gives 28.5 / 44.4."""
    c = H.natal_chart(datetime.datetime(1995, 4, 15, 4, 52))
    for side, expected in _OFFICIAL.items():
        got = [f"{c[side][b]['gate']}.{c[side][b]['line']}" for b in _ORDER]
        assert got == expected, side


def test_galen_natal_chart():
    """1995-04-15 12:52 Taipei (04:52 UT); verified against the official chart."""
    c = H.natal_chart(datetime.datetime(1995, 4, 15, 4, 52))
    assert c["type"] == "generator" and c["authority"] == "sacral"
    assert c["profile"] == (5, 1) and c["definition"] == "triple_split"
    assert c["cross"] == {"angle": "left_angle", "gates": (42, 32, 60, 56)}
    assert set(c["open_centers"]) == {"heart", "solar", "root"}
    assert set(c["channels"]) == {(7, 31), (24, 61), (34, 57)}


def test_moon_timeline_covers_the_whole_day_and_slow_themes_window():
    from Incarnation_Intelligence.analysis import moon_timeline, slow_themes
    natal = H.natal_chart(datetime.datetime(1995, 4, 15, 4, 52))
    tl = moon_timeline(natal, datetime.date(2026, 12, 17))
    assert tl[0]["from"] == "00:00" and tl[-1]["to"] == "24:00"
    assert all(a["to"] == b["from"] for a, b in zip(tl, tl[1:]))
    assert [s["gate"] for s in tl] == [22, 36, 25]
    th = {t["body"]: t for t in slow_themes(natal, datetime.date(2026, 12, 17))}
    # Uranus sits in gate 20 for a year → the "every day the same" 20-34 / 20-57 of the old retro table
    assert th["uranus"]["gate"] == 20 and {tuple(c) for c in th["uranus"]["completes"]} == {(20, 34), (20, 57)}
    assert th["uranus"]["since"] < datetime.date(2026, 12, 17) < th["uranus"]["until"]


def test_overlay_classifies_completed_and_collective():
    natal = {"gates": [34], "channels": [], "open_centers": ["throat", "sacral"]}
    tr = {"a": {"gate": 20}, "b": {"gate": 12}, "c": {"gate": 22}}
    ov = H.overlay(natal, tr)
    assert ov["completed_channels"] == [(20, 34)]           # transit 20 + natal 34
    assert ov["collective_channels"] == [(12, 22)]          # both from transit
    assert "throat" in ov["conditioned_open_centers"]


# ---- journal privacy ----------------------------------------------------------------
_LIFE = """---
type: life
date: "2026-11-28"
mood: 平靜
energy: 7
---

# 🌱 Life · 2026-11-28

## Moment Worth Remembering

- 黃昏的海

## How I Felt

-

## Grateful For

- 一杯好咖啡
"""


def _journal(tmp_path):
    for rel, text in (("daily/life/2026-11-28.md", _LIFE),
                      ("daily/dreams/dream_2026-11-27.md",
                       "---\nclarity: vivid\nemotion: 好奇\nsymbols: 門\n---\n## What I Remember\n- 一扇門\n"),
                      ("daily/work/2026-11-28.md", "---\ntype: work\n---\n## Focus Today\n- CONFIDENTIAL\n")):
        p = tmp_path / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(text, encoding="utf-8")
    return str(tmp_path)


def test_journal_reads_life_and_dreams_only(tmp_path):
    root = _journal(tmp_path)
    out = J.read_range(datetime.date(2026, 11, 22), datetime.date(2026, 11, 29), root=root)
    assert set(out) == {"2026-11-27", "2026-11-28"}
    life = out["2026-11-28"]["life"]
    assert life["mood"] == "平靜" and life["grateful"] == ["一杯好咖啡"] and life["felt"] == []
    assert out["2026-11-27"]["dream"]["emotion"] == "好奇"
    assert "CONFIDENTIAL" not in repr(out)                   # work entries never read


def test_pdf_stays_private_and_digest_has_no_journal_text(tmp_path, monkeypatch):
    from core import fonts
    try:
        fonts.ensure_fonts()
    except RuntimeError as exc:
        pytest.skip(f"no CJK font: {exc}")
    import json
    monkeypatch.setenv("JOURNAL_DIR", _journal(tmp_path / "j"))
    from Incarnation_Intelligence.cloud_daily_incarnation_report_scheduler import (
        DRIVE_PATH, IncarnationReportScheduler)
    assert DRIVE_PATH == "spiritual_incarnation"
    out = tmp_path / "out"
    pdf = IncarnationReportScheduler(output_dir=str(out), date_str="2026-11-29").run()
    assert os.path.dirname(pdf) == str(out / "private")
    assert not list(out.glob("*.pdf"))
    # 私人但可公開（2026-12-11）：MD/JSON 走公開 obsidian_vault（Library 契約檔名）
    notes = sorted(p.name for p in (out / "obsidian_vault").glob("*"))
    assert notes == ["2026-11-29_Incarnation_Intelligence_靈魂回溯與生成計劃.json",
                     "2026-11-29_Incarnation_Intelligence_靈魂回溯與生成計劃.md"]
    digest = next((out / "obsidian_vault").glob("*.json"))
    text = digest.read_text(encoding="utf-8")
    assert json.loads(text)["journal_days"] == 2
    assert "一杯好咖啡" not in text and "黃昏" not in text
    md_text = (out / "obsidian_vault" / "2026-11-29_Incarnation_Intelligence_靈魂回溯與生成計劃.md").read_text(encoding="utf-8")
    assert "一杯好咖啡" not in md_text and "黃昏" not in md_text


# ---- layout -----------------------------------------------------------------------------
def test_worst_case_layout_stays_seven_pages(tmp_path, monkeypatch):
    """8 completed channels (2026-12-21) + a long journal entry every day."""
    from core import fonts
    try:
        fonts.ensure_fonts()
    except RuntimeError as exc:
        pytest.skip(f"no CJK font: {exc}")
    long = "很長的一句感受，" * 12
    for k in range(8):
        d = (datetime.date(2026, 12, 14) + datetime.timedelta(days=k)).isoformat()
        p = tmp_path / "daily" / "life" / f"{d}.md"
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(f"---\nmood: 非常非常好的心情\nenergy: 9\n---\n## How I Felt\n- {long}\n"
                     f"## Grateful For\n- {long}\n## Moment Worth Remembering\n- {long}\n",
                     encoding="utf-8")
        q = tmp_path / "daily" / "dreams" / f"dream_{d}.md"
        q.parent.mkdir(parents=True, exist_ok=True)
        q.write_text(f"---\nemotion: 混合著好奇與不安\nsymbols: {long}\n---\n", encoding="utf-8")
    monkeypatch.setenv("JOURNAL_DIR", str(tmp_path))
    from Incarnation_Intelligence.cloud_daily_incarnation_report_scheduler import IncarnationReportScheduler
    pdf = IncarnationReportScheduler(output_dir=tempfile.mkdtemp(), date_str="2026-12-21").run()
    pages = len(re.findall(rb"/Type\s*/Page[^s]", open(pdf, "rb").read()))
    assert pages == 7


@pytest.mark.parametrize("day", ["2026-12-19", "2026-12-30"])
def test_known_tight_days_stay_seven_pages(day, tmp_path, monkeypatch):
    """2026-12-19 CI failure: 4 moon segments + two sun-gate shifts + 7-channel
    plan rows spilled P6 onto an 8th page. 12-30 was the next-tightest day."""
    from core import fonts
    try:
        fonts.ensure_fonts()
    except RuntimeError as exc:
        pytest.skip(f"no CJK font: {exc}")
    monkeypatch.setenv("JOURNAL_DIR", str(tmp_path))
    from Incarnation_Intelligence.cloud_daily_incarnation_report_scheduler import IncarnationReportScheduler
    pdf = IncarnationReportScheduler(output_dir=str(tmp_path / "o"), date_str=day).run()
    assert len(re.findall(rb"/Type\s*/Page[^s]", open(pdf, "rb").read())) == 7

