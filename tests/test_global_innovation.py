"""全球生態脈動與轉折報告 (innovation): parsers, detectors, sandbox, diff, layout."""
import datetime
import math
import os
import re
import tempfile

import pytest

from core.data import earth as E
from Innovation_Intelligence import analysis as A
from Innovation_Intelligence import detect as Dt


# ---- parsers (payload shapes captured 2026-11-29) ------------------------------------------
def test_parse_era5_adds_preindustrial_offset():
    text = ("# header\ndate,2t,clim_91-20,ano_91-20,status\n"
            "2026-11-26,14.336,13.042,1.295,FINAL\n2026-11-27,14.387,13.015,1.372,PRELIMINARY\n")
    out = E.parse_era5(text)
    assert out[-1] == (datetime.date(2026, 11, 27), 2.252, "PRELIMINARY")


def test_parse_misc_text_formats():
    assert E.parse_co2_daily("# c\n2026,11,28,2026.9068,430.80\n")[-1][1] == 430.80
    assert E.parse_nsidc("Year, Month, Day, Extent\n2026,    11,  28,      9.536,  0.0, x\n")[-1][1] == 9.536
    oni = E.parse_oni("SEAS  YR   TOTAL   ANOM\n  ASO 2026  29.23   2.46\n")
    assert oni == [("ASO 2026", datetime.date(2026, 9, 15), 2.46)]
    n34 = E.parse_sstoi("YR MON a b c d e f g h\n2026  10 1 2 3 4 5 6 27.9 3.25\n")
    assert n34 == [(datetime.date(2026, 10, 15), 3.25)]


def test_lonlat_handles_points_and_polygons():
    assert E._lonlat({"type": "Point", "coordinates": [121.5, 25.0]}) == (121.5, 25.0)
    assert E._lonlat({"type": "Polygon", "coordinates": [[[10, 20], [11, 21]]]}) == (10.0, 20.0)
    assert E._lonlat({"type": "MultiPolygon", "coordinates": [[[[1, 2], [3, 4]]]]}) == (1.0, 2.0)
    assert E._lonlat({}) is None


def test_parse_gdacs_cleans_country_and_reads_polygon():
    payload = {"features": [{"geometry": {"type": "Polygon", "coordinates": [[[-66.2, 7.0], [-65, 8]]]},
                             "properties": {"eventtype": "DR", "eventid": 1, "alertlevel": "Orange",
                                            "country": "Aruba, , Brazil", "fromdate": "2022-09-21T00:00:00",
                                            "todate": "2026-11-27T00:00:00", "iscurrent": "false",
                                            "severitydata": {"severitytext": "Medium impact"}}}]}
    g = E.parse_gdacs(payload)[0]
    assert g["country"] == "Aruba, Brazil" and (g["lon"], g["lat"]) == (-66.2, 7.0)
    assert g["to"] == "2026-11-27" and g["current"] is False


def test_parse_erddap_grid_drops_land_cells():
    text = ("time,zlev,latitude,longitude,anom\nUTC,m,degrees_north,degrees_east,degree_C\n"
            "2026-11-27T12:00:00Z,0.0,0.125,-150.0,2.4\n2026-11-27T12:00:00Z,0.0,10.0,20.0,NaN\n")
    assert E.parse_erddap_grid(text) == ("2026-11-27", [(-150.0, 0.125, 2.4)])
    assert E.parse_erddap_grid("") is None
    ncei = ("time,depth,latitude,longitude,anom\nUTC,m,degrees_north,degrees_east,Celsius\n"
            "2026-11-28T12:00:00Z,0.0,0.125,210.125,2.1\n")
    assert E.parse_erddap_grid(ncei)[1] == [(-149.875, 0.125, 2.1)]       # 0–360 → ±180


def test_sst_grid_falls_through_mirrors(monkeypatch):
    seen = []

    def fake_get(url, timeout=60, retries=1):
        seen.append(url)
        if "upwell" in url:
            return ("time,zlev,latitude,longitude,anom\nUTC,m,n,e,C\n"
                    "2026-11-28T12:00:00Z,0.0,0.125,-150.0,2.0\n")
        return None                                   # NCEI down / CoastWatch 403
    monkeypatch.setattr(E, "_get", fake_get)
    assert E.fetch_sst_grid() == ("2026-11-28", [(-150.0, 0.125, 2.0)])
    assert "ncei" in seen[0] and "upwell" in seen[1] and len(seen) == 2


def test_sst_grid_second_round_after_reload_window(monkeypatch):
    """2026-12-16: every mirror 404'd at once (ERDDAP reload) — round 2 recovers."""
    calls = []

    def fake_get(url, timeout=60, retries=1):
        calls.append(url)
        if len(calls) > len(E.SST_MIRRORS) and "coastwatch" in url:
            return ("time,zlev,latitude,longitude,anom\nUTC,m,n,e,C\n"
                    "2026-12-14T12:00:00Z,0.0,0.125,-150.0,1.5\n")
        return None
    monkeypatch.setattr(E, "_get", fake_get)
    assert E.fetch_sst_grid(pause=0) == ("2026-12-14", [(-150.0, 0.125, 1.5)])
    assert len(calls) == len(E.SST_MIRRORS) + 3            # full round 1, then ncei/upwell/coastwatch
    monkeypatch.setattr(E, "_get", lambda *a, **k: None)
    assert E.fetch_sst_grid(pause=0) is None


def test_parse_owid_keeps_requested_entities():
    text = "entity,code,year,share\nWorld,OWID_WRL,2024,32.1\nTaiwan,TWN,2024,11.0\nMars,,2024,1\n"
    assert E.parse_owid(text) == {"World": [(2024, 32.1)], "Taiwan": [(2024, 11.0)]}


# ---- detectors ------------------------------------------------------------------------------
def _dates(n):
    return [datetime.date(2000, 1, 15) + datetime.timedelta(days=30 * i) for i in range(n)]


def test_change_points_find_a_step_not_a_trend():
    trend = [0.01 * i for i in range(200)]
    noise = [0.05 * math.sin(i * 1.7) for i in range(200)]
    assert Dt.change_points(Dt.detrend([a + b for a, b in zip(trend, noise)])[0]) == []
    step = [a + b + (0.6 if i >= 150 else 0) for i, (a, b) in enumerate(zip(trend, noise))]
    b = Dt.latest_break(list(zip(_dates(200), step)))
    assert b["date"] == _dates(200)[150] and b["shift"] > 0.3


def test_last_reversal_and_thresholds():
    s = list(zip(_dates(60), [math.sin(i / 6) for i in range(60)]))
    r = Dt.last_reversal(s, smooth=1, min_move=0.5)
    assert r["kind"] in ("peak", "trough") and r["date"] < s[-1][0]
    assert Dt.enso_phase(2.46) == "聖嬰（極強）" and Dt.enso_phase(-0.7) == "反聖嬰（弱）"
    assert Dt.enso_phase(0.1) == "中性"
    days = [(datetime.date(2020, 1, 1) + datetime.timedelta(days=i), 1.4 + i / 2000) for i in range(900)]
    c = Dt.threshold_crossing(days, 1.5)
    assert c["above"] and c["crossed_on"] is not None


def test_record_status_by_day_of_year():
    s = [(datetime.date(y, 6, 1), float(y - 2000)) for y in range(2000, 2027)]
    assert Dt.record_status(s) == "high"


# ---- Gymnasium sandbox -------------------------------------------------------------------------
def test_sandbox_env_passes_checker_and_rules_beat_random():
    gym = pytest.importorskip("gymnasium")
    from gymnasium.utils.env_checker import check_env
    from Innovation_Intelligence import sandbox as Sb
    x = [0.0] * 60 + [3.0] * 60 + [0.0] * 60 + [-3.0] * 60
    env = Sb.TurningPointEnv(x, [60, 120, 180], window=24, horizon=6)
    check_env(env, skip_render_check=True)
    scores = {P.__name__: Sb.run_policy(env, P())["score"] for P in Sb.POLICIES}
    assert scores["CusumPolicy"] > scores["RandomPolicy"]
    assert Sb.run_policy(env, Sb.ZScorePolicy())["detected"] >= 2


def test_enso_truth_uses_five_season_rule():
    from Innovation_Intelligence import sandbox as Sb
    months = _dates(20)
    oni = [(f"s{i}", months[i], v) for i, v in enumerate([0, 0.6, 0.7, 0.8, 0.9, 1.0, 0.2, 0.6, 0.6, 0, 0] + [0] * 9)]
    assert Sb.enso_truth(oni, [(d, 0) for d in months]) == [1]          # 4-season run ignored


# ---- 比昨天多了什麼 ----------------------------------------------------------------------------
def _data(**kw):
    d = A.build({}, datetime.date(2026, 11, 29))
    d.update(kw)
    return d


def test_first_run_and_new_events_diff():
    data = _data(gdacs=[{"id": "TC1", "type": "TC", "alert": "Red", "country": "Philippines", "name": "X"}],
                 quakes=[{"id": "q1", "mag": 6.8, "place": "Near Taiwan"}],
                 enso={"latest": ("ASO 2026", None, 2.4), "phase": "聖嬰（極強）"})
    since, ch = A.diff_with_previous(data, {"snapshots": {}})
    assert since is None and ch[0][0] == "info"
    prev = {"values": {"enso_phase": "中性"}, "gdacs": {}, "quakes6": [], "volcano": [], "rivers": {}, "alarms": {}}
    since, ch = A.diff_with_previous(data, {"snapshots": {"2026-11-28": prev}})
    text = " ".join(t for _, t in ch)
    assert since == "2026-11-28"
    assert "紅色災害警報" in text and "M6.8" in text and "ENSO 狀態改變" in text


def test_one_failing_source_never_sinks_the_others(monkeypatch):
    import http.client
    calls = []

    def fake_fetch(key):
        calls.append(key)
        if key == "coral":
            raise http.client.IncompleteRead(b"x" * 10, 99)
        return None
    monkeypatch.setattr(E, "fetch", fake_fetch)
    for name in ("fetch_volcano", "fetch_taiwan_weather", "fetch_taiwan_air"):
        monkeypatch.setattr(E, name, lambda: None)
    monkeypatch.setattr(E, "fetch_taiwan_rivers", lambda today: None)
    monkeypatch.setattr(E, "fetch_taiwan_climate", lambda today: None)
    monkeypatch.setattr(A, "_owid", lambda key: None)
    monkeypatch.setattr(E, "fetch_sst_grid", lambda: None)
    raw = A.collect(datetime.date(2026, 11, 29))
    assert raw["coral"] is None and "era5" in calls and "quakes" in calls
    assert len(raw) == 21


def test_state_written_only_for_todays_run(tmp_path, monkeypatch):
    monkeypatch.setenv("GI_STATE_DIR", str(tmp_path))
    monkeypatch.setattr(A, "collect", lambda today: {})
    from Innovation_Intelligence.cloud_daily_innovation_report_scheduler import InnovationReportScheduler
    from core import fonts
    try:
        fonts.ensure_fonts()
    except RuntimeError as exc:
        pytest.skip(f"no CJK font: {exc}")
    InnovationReportScheduler(output_dir=str(tmp_path / "o"), date_str="2026-08-12").run()
    assert not (tmp_path / "state.json").exists()


# ---- layout ------------------------------------------------------------------------------------
def _pages(path):
    return len(re.findall(rb"/Type\s*/Page[^s]", open(path, "rb").read()))


def test_layout_seven_pages_with_no_data_and_with_worst_case():
    from core import fonts
    try:
        fonts.ensure_fonts()
    except RuntimeError as exc:
        pytest.skip(f"no CJK font: {exc}")
    from Innovation_Intelligence.pdf_generator import generate_pdf
    out = tempfile.mkdtemp()
    empty = _data(changes=[("info", "x")], sources_ok_n=0, sources_total=19, sources_missing=["全部"])
    assert _pages(generate_pdf(os.path.join(out, "e.pdf"), empty, "2026-11-29")) == 7
    long = "Very Long Country Name, Another Country, Third Country, Fourth"
    worst = _data(
        gdacs=[{"id": f"TC{i}", "type": ["TC", "FL", "EQ", "DR", "VO", "WF"][i % 6], "alert": "Red",
                "country": long, "name": long, "from": "2026-11-20", "to": "2026-11-28", "current": True,
                "severity": "x" * 120, "lon": -170 + i * 17, "lat": -40 + i * 4} for i in range(20)],
        quakes=[{"id": f"q{i}", "mag": 6.0 + (i % 10) / 10, "place": "Somewhere very far away, Region",
                 "time": f"2026-11-{22 + i % 7:02d} {i % 24:02d}:00", "lon": i * 7.0, "lat": 0.0, "tsunami": False}
                for i in range(40)],
        volcano=[{"title": f"Volcano {i} (Country) - Report - New Eruptive Activity", "published": ""}
                 for i in range(30)],
        changes=[("new", "新增紅色災害警報：" + long)] * 15,
        sources_ok_n=19, sources_total=19)
    worst["signals"] = [("斷點", "指標" * 10, "訊號" * 30, "extreme")] * 12
    assert _pages(generate_pdf(os.path.join(out, "w.pdf"), worst, "2026-11-29")) == 7
