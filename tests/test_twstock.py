"""台股技術趨勢日報 (twstock): indicators, parsers, store safety, layout."""
import datetime
import os
import re
import tempfile

import pytest

from core.data import twse_history as H
from Investigation_Intelligence import indicators as I
from Investigation_Intelligence.analysis import build_analysis, sample_chips, sample_stores


# ---- indicators -----------------------------------------------------------------
def test_sma_and_ema_basics():
    assert I.sma([1, 2, 3, 4], 2) == [None, 1.5, 2.5, 3.5]
    e = I.ema([10, 10, 10], 5)
    assert e == [10, 10, 10]


def test_macd_sign_follows_trend():
    up = [100 + i for i in range(80)]
    dif, dea, osc = I.macd(up)
    assert dif[-1] > 0 and dea[-1] > 0
    down = [200 - i for i in range(80)]
    assert I.macd(down)[0][-1] < 0


def test_kd_saturates_on_monotonic_rise():
    c = [100 + i for i in range(40)]
    k, d = I.kd([x + 0.5 for x in c], [x - 0.5 for x in c], c)
    assert k[7] is None and k[8] is not None
    assert k[-1] > 90 and d[-1] > 85


def _series(closes, vols):
    return I.analyze(closes, vols, [c * 1.01 for c in closes], [c * 0.99 for c in closes])


def test_trend_bull_bear_and_short_history():
    n = 120
    up = [100 * 1.004 ** i for i in range(n)]
    rising_vol = [100 + i for i in range(n)]
    t = I.trend_at(_series(up, rising_vol), n - 1)
    assert t["key"] == "bull" and t["total"] == 6
    # accelerating decline: a steady % fall shrinks |DIF| with the price, so
    # OSC turns positive (空方收斂) — correct, but not what this test wants
    down = [300 - i - 0.01 * i * i for i in range(n)]
    t = I.trend_at(_series(down, rising_vol), n - 1)
    assert t["key"] == "bear" and t["total"] == -6
    assert I.trend_at(_series(up[:40], rising_vol[:40]), 39) is None


def test_light_volume_gives_no_volume_vote():
    n = 120
    up = [100 * 1.004 ** i for i in range(n)]
    falling_vol = [500 - 3 * i for i in range(n)]
    t = I.trend_at(_series(up, falling_vol), n - 1)
    assert t["votes"]["volume"] == 0 and t["total"] == 5


def test_entry_matrix_and_timing_zones():
    assert I.entry_verdict({"key": "bull"}, {"zone": "low"})[0] == "buy"
    assert I.entry_verdict({"key": "bear"}, {"zone": "mid"})[0] == "sell"
    assert I.entry_verdict({"key": "bear"}, {"zone": "low"})[0] == "hold"
    assert I.entry_verdict(None, None) == ("neutral", "數據待補")
    assert I.entry_verdict({"key": "range"}, None)[1] == I.ENTRY_MATRIX[("range", "mid")][1]
    assert len(I.ENTRY_MATRIX) == 9


# ---- TWSE parsers (payload shapes captured 2026-11-29) ---------------------------
_MI_INDEX = {"stat": "OK", "tables": [
    {"title": "115年11月27日 價格指數(臺灣證券交易所)",
     "data": [["發行量加權股價指數", "39,308.08", "+", "156.27", "0.40", ""],
              ["半導體類指數", "1,344.32", "+", "14.43", "1.09", ""],
              ["電子工業類指數", "2,436.71", "+", "16.89", "0.70", ""],
              ["航運類指數", "203.11", "-", "2.30", "-1.12", ""],
              ["其他電子類指數", "218.57", "-", "0.01", "--", ""]]},
    {"title": "報酬指數(臺灣證券交易所)", "data": [["半導體類報酬指數", "9", "", "", "", ""]]},
]}


def test_parse_sector_closes_excludes_aggregates_and_return_indices():
    out = H.parse_sector_closes(_MI_INDEX)
    assert out == {"半導體": 1344.32, "航運": 203.11, "其他電子": 218.57}
    assert H.parse_sector_closes({"stat": "很抱歉，沒有符合條件的資料!"}) == {}


def test_parse_sector_turnover_normalizes_names():
    payload = {"stat": "OK", "data": [
        ["航運業類指數        ", "156,486,830", "12,218,295,095", "77,304", "-2.30"],
        ["電子類指數          ", "1", "523,524,594,354", "1", "1"],
        ["半導體類指數        ", "1", "222,466,004,468", "1", "1"]]}
    assert H.parse_sector_turnover(payload) == {"航運": 122.18, "半導體": 2224.66}


def test_parse_taiex_month_roc_dates_and_turnover():
    ohlc = {"stat": "OK", "data": [["115/11/27", "39,168.57", "39,495.41", "38,890.53", "39,308.08"]]}
    turn = {"stat": "OK", "data": [["115/11/27", "8,674,737,476", "694,660,790,531", "3,317,924",
                                    "39,308.08", "156.27"]]}
    assert H.parse_taiex_month(ohlc, turn) == {
        "2026-11-27": [39168.57, 39495.41, 38890.53, 39308.08, 6946.61]}


def test_leaders_pick_largest_market_cap():
    companies = [
        {"公司代號": "1301", "公司簡稱": "台塑", "產業別": "03", "已發行普通股數或TDR原股發行股數": "6365740781"},
        {"公司代號": "1303", "公司簡稱": "南亞", "產業別": "03", "已發行普通股數或TDR原股發行股數": "7930821589"},
    ]
    quotes = [{"Code": "1301", "ClosingPrice": "60.1"}, {"Code": "1303", "ClosingPrice": "241.0"}]
    best = H.leaders_from_openapi(companies, quotes)
    assert best["塑膠"]["code"] == "1303"


def test_fetch_failure_is_never_recorded_as_holiday(monkeypatch, tmp_path):
    """TWSE answers over-rate clients with 307; that must not become no_trade."""
    monkeypatch.setattr(H, "STORE_DIR", str(tmp_path))
    monkeypatch.setattr(H, "_get_json", lambda url, timeout=30: None)
    monkeypatch.setattr(H.time, "sleep", lambda s: None)
    day = datetime.date(2026, 11, 26)          # a Thursday
    store, added = H.update_sectors(day, start_date=day, today=datetime.date(2026, 11, 29))
    assert added == 0 and store["no_trade"] == []

    monkeypatch.setattr(H, "_get_json", lambda url, timeout=30: {"stat": "很抱歉，沒有符合條件的資料!"})
    store, added = H.update_sectors(day, start_date=day, today=datetime.date(2026, 11, 29))
    assert store["no_trade"] == ["2026-11-26"]


# ---- analysis + PDF layout ----------------------------------------------------------
def _sample():
    taiex, sectors, leader_ohlc = sample_stores("2026-08-12")
    leaders = {s: {"code": c, "name": n, "cap": 1234} for s, (c, n) in H.FALLBACK_LEADERS.items()}
    return build_analysis(taiex, sectors, leaders, leader_ohlc, "2026-08-12", sample_chips(taiex))


# ---- 籌碼（2026-12-17）-----------------------------------------------------------------
_BFI = {"stat": "OK", "data": [
    ["自營商(自行買賣)", "1", "1", "719,245,445"], ["自營商(避險)", "1", "1", "-186,090,869"],
    ["投信", "1", "1", "-19,870,215,438"], ["外資及陸資(不含外資自營商)", "1", "1", "-8,976,774,451"],
    ["外資自營商", "0", "0", "0"], ["合計", "1", "1", "-28,313,835,313"]]}
_MARGN = {"stat": "OK", "tables": [{"title": "信用交易統計", "data": [
    ["融資(交易單位)", "237,357", "234,135", "9,618", "8,468,585", "8,462,189"],
    ["融券(交易單位)", "27,628", "17,467", "1,587", "215,368", "203,620"],
    ["融資金額(仟元)", "1", "1", "1", "1", "418,046,497"]]}]}


def test_chips_parsers_match_twse_shapes():
    assert H.parse_bfi82u(_BFI) == {"dealer": 5.33, "trust": -198.7, "foreign": -89.77, "total": -283.14}
    assert H.parse_margin_summary(_MARGN) == {"margin_lots": 8462189, "short_lots": 203620,
                                             "margin_amt": 4180.46}
    assert H.parse_bfi82u({"stat": "很抱歉"}) is None and H.parse_margin_summary({}) is None


def test_chips_failure_stops_and_late_margin_is_filled(monkeypatch, tmp_path):
    monkeypatch.setattr(H, "STORE_DIR", str(tmp_path))
    monkeypatch.setattr(H.time, "sleep", lambda s: None)
    monkeypatch.setattr(H, "_get_json_retry", lambda url, **k: None)
    store, n = H.update_chips(["2026-12-15", "2026-12-16"])
    assert n == 0 and store["days"] == {}                       # transport failure → nothing faked

    def first_run(url, **k):                                  # margin table not yet published
        return _BFI if "BFI82U" in url else {"stat": "很抱歉，沒有符合條件的資料"}
    monkeypatch.setattr(H, "_get_json_retry", first_run)
    store, n = H.update_chips(["2026-12-16"])
    assert n == 1 and "margin_lots" not in store["days"]["2026-12-16"]
    monkeypatch.setattr(H, "_get_json_retry", lambda url, **k: _BFI if "BFI82U" in url else _MARGN)
    store, n = H.update_chips(["2026-12-16"])
    assert n == 0 and store["days"]["2026-12-16"]["margin_lots"] == 8462189


def test_history_breadth_levels_rotation_present():
    d = _sample()
    assert len(d["market"]["history"]) == 60 and len(d["breadth_history"]) == 60
    assert all(sum(b[k] for k in ("bull", "range", "bear")) <= 32 for b in d["breadth_history"])
    lv = d["market"]["levels"]
    assert lv["rows"] and (lv["support"] or lv["resistance"])
    assert len(d["rotation_dates"]) == 20 and all(len(x["rotation"]) == 20 for x in d["sectors"])
    assert d["chips"]["foreign_20"] is not None


def test_build_analysis_covers_all_sectors():
    data = _sample()
    assert len(data["sectors"]) == 32
    assert data["market"]["trend"] is not None
    assert sum(data["breadth"][k] for k in ("bull", "range", "bear", "na")) == 32
    assert data["backtest"]["all"]["n"] > 0


def test_worst_case_layout_stays_seven_pages():
    """Long leader names + crosses + trend flips on every row must not spill a page."""
    from core import fonts
    try:
        fonts.ensure_fonts()
    except RuntimeError as exc:
        pytest.skip(f"no CJK font: {exc}")
    from Investigation_Intelligence.pdf_generator import generate_twstock_pdf
    data = _sample()
    for x in data["sectors"]:
        x["leader"]["name"] = "鴻華先進-創新板KY"     # rendered capped at 6 chars
        if x["leader"].get("timing"):
            x["leader"]["timing"]["cross"] = "golden"
        if x["trend"]:
            x["trend_prev"] = dict(x["trend"], key="bear" if x["trend"]["key"] != "bear" else "bull")
        x["macd_state"] = "零軸上・黃金交叉"
    data["leader_missing"] = [str(1000 + i) for i in range(32)]
    out = os.path.join(tempfile.mkdtemp(), "twstock.pdf")
    generate_twstock_pdf(out, data, "2026-08-12")
    pages = len(re.findall(rb"/Type\s*/Page[^s]", open(out, "rb").read()))
    assert pages == 7


def test_drive_path_is_relative_to_root(monkeypatch):
    """DRIVE_FOLDER_ID is the ScheduleReport folder itself: the report path
    must be one level under it, never re-nesting the root name."""
    from core.dispatch import drive_uploader as D
    from Investigation_Intelligence.cloud_daily_twstock_report_scheduler import DRIVE_PATH
    assert DRIVE_PATH == "financial_investigation"
    made = []
    monkeypatch.setattr(D, "_ensure_subfolder", lambda parent, name: made.append(name) or f"{parent}/{name}")
    assert D._ensure_path("ROOT", "a/b") == "ROOT/a/b"
    assert made == ["a", "b"]
