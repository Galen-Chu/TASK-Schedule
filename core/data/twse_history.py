"""TWSE price/turnover history store for the 台股技術趨勢日報 (twstock).

Moving averages / MACD / KD need 60–240 sessions of history, but the keyless
TWSE endpoints serve one day (sector indices) or one month (TAIEX) per call.
So the history is ACCUMULATED: ``data/twstock/*.json`` is committed back by
the CI workflow (same ``git add data/`` step as the retrieval corpus), each
daily run only fetches the sessions it is missing, and the one-time deep
backfill runs locally via ``scripts/backfill_twstock.py``.

Sources (all keyless, verified 2026-11-29):

* TAIEX OHLC   — ``/rwd/zh/TAIEX/MI_5MINS_HIST?date=YYYYMM01`` (one month)
* TAIEX 成交值 — ``/rwd/zh/afterTrading/FMTQIK?date=YYYYMM01`` (one month)
* 類股收盤     — ``/rwd/zh/afterTrading/MI_INDEX?date=YYYYMMDD&type=IND``
* 類股成交值   — ``/rwd/zh/afterTrading/BFIAMU?date=YYYYMMDD``
* 龍頭股市值   — openapi ``t187ap03_L`` (已發行股數) × ``STOCK_DAY_ALL`` (收盤)

Store layout (dates ISO, turnover in 億元):

* ``taiex.json``   {"YYYY-MM-DD": [open, high, low, close, turnover]}
* ``sectors.json`` {"days": {"YYYY-MM-DD": {sector: [close, turnover]}},
                    "no_trade": ["YYYY-MM-DD", ...]}
* ``leaders.json`` {"as_of": "YYYY-MM-DD", "map": {sector: {code,name,cap}}}

Every fetch returns None on failure; callers render 「待補」 rather than
inventing values (fail-visible doctrine, CLAUDE.md 地雷 7).
"""
import datetime
import json
import logging
import os
import time
import urllib.error
import urllib.request

log = logging.getLogger("twse_history")

_REPO_ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
STORE_DIR = os.path.join(_REPO_ROOT, "data", "twstock")
_TWSE = "https://www.twse.com.tw/rwd/zh"
_OPENAPI = "https://openapi.twse.com.tw/v1"
_UA = {"User-Agent": "Mozilla/5.0 (SparkSchedule/2.0)"}

# 32 TWSE 產業類股指數 (MI_INDEX type=IND 的「類指數」去尾) → t187ap03_L 產業別.
# The five aggregate indices (水泥窯製/塑膠化工/機電/化學生技醫療/電子工業)
# are excluded — they double-count their member sectors.
SECTOR_CODES = {
    "水泥": "01", "食品": "02", "塑膠": "03", "紡織纖維": "04",
    "電機機械": "05", "電器電纜": "06", "玻璃陶瓷": "08", "造紙": "09",
    "鋼鐵": "10", "橡膠": "11", "汽車": "12", "建材營造": "14",
    "航運": "15", "觀光餐旅": "16", "金融保險": "17", "貿易百貨": "18",
    "其他": "20", "化學": "21", "生技醫療": "22", "油電燃氣": "23",
    "半導體": "24", "電腦及週邊設備": "25", "光電": "26", "通信網路": "27",
    "電子零組件": "28", "電子通路": "29", "資訊服務": "30", "其他電子": "31",
    "綠能環保": "35", "數位雲端": "36", "運動休閒": "37", "居家生活": "38",
}

# Report grouping (依產業整理) — page order of the sector pages.
SECTOR_GROUPS = [
    ("電子科技", ["半導體", "電腦及週邊設備", "電子零組件", "光電", "通信網路",
                  "電子通路", "資訊服務", "其他電子", "數位雲端"]),
    ("傳產原物料", ["塑膠", "化學", "鋼鐵", "水泥", "玻璃陶瓷", "造紙",
                    "橡膠", "紡織纖維", "油電燃氣"]),
    ("製造與內需消費", ["電機機械", "電器電纜", "汽車", "生技醫療", "食品",
                        "貿易百貨", "觀光餐旅", "運動休閒", "居家生活"]),
    ("金融・營建・航運", ["金融保險", "建材營造", "航運", "綠能環保", "其他"]),
]
assert sorted(s for _, ss in SECTOR_GROUPS for s in ss) == sorted(SECTOR_CODES)

# Last-known leaders (market-cap, computed 2026-11-29) — used only when the
# monthly openapi refresh fails AND no leaders.json exists yet.
FALLBACK_LEADERS = {
    "水泥": ("1101", "台泥"), "食品": ("1216", "統一"), "塑膠": ("1303", "南亞"),
    "紡織纖維": ("1402", "遠東新"), "電機機械": ("1590", "亞德客-KY"),
    "電器電纜": ("1605", "華新"), "玻璃陶瓷": ("1802", "台玻"),
    "造紙": ("1907", "永豐餘"), "鋼鐵": ("2002", "中鋼"), "橡膠": ("2105", "正新"),
    "汽車": ("2207", "和泰車"), "建材營造": ("2542", "興富發"),
    "航運": ("2603", "長榮"), "觀光餐旅": ("2707", "晶華"),
    "金融保險": ("2881", "富邦金"), "貿易百貨": ("2912", "統一超"),
    "其他": ("5871", "中租-KY"), "化學": ("1717", "長興"),
    "生技醫療": ("6446", "藥華藥"), "油電燃氣": ("6505", "台塑化"),
    "半導體": ("2330", "台積電"), "電腦及週邊設備": ("2382", "廣達"),
    "光電": ("3008", "大立光"), "通信網路": ("2412", "中華電"),
    "電子零組件": ("2308", "台達電"), "電子通路": ("3036", "文曄"),
    "資訊服務": ("6214", "精誠"), "其他電子": ("2317", "鴻海"),
    "綠能環保": ("6944", "兆聯實業"), "數位雲端": ("8454", "富邦媒"),
    "運動休閒": ("9904", "寶成"), "居家生活": ("8464", "億豐"),
}
LEADER_TTL_DAYS = 30


# ---- low-level helpers ------------------------------------------------------
def _get_json(url, timeout=30):
    try:
        req = urllib.request.Request(url, headers=_UA)
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            return json.loads(resp.read().decode("utf-8"))
    except (urllib.error.URLError, urllib.error.HTTPError, ValueError, OSError) as exc:
        log.info("GET %s failed: %s", url, exc)
        return None


def _get_json_retry(url, retries=2, backoff=20):
    """_get_json with backoff. TWSE answers over-rate clients with HTTP 307
    (redirect to a block page) — a transient failure, NOT a no-data day."""
    for attempt in range(retries + 1):
        if attempt:
            log.info("TWSE 限流/失敗，%ds 後重試（%d/%d）", backoff * attempt, attempt, retries)
            time.sleep(backoff * attempt)
        data = _get_json(url)
        if data is not None:
            return data
    return None


def _num(text):
    """'39,308.08' → 39308.08; '--' / '' / junk → None."""
    try:
        return float(str(text).replace(",", "").strip())
    except (TypeError, ValueError):
        return None


def _roc_to_iso(roc):
    """'115/11/27' → '2026-11-27' (民國年 + 1911)."""
    try:
        y, m, d = str(roc).strip().split("/")
        return f"{int(y) + 1911:04d}-{int(m):02d}-{int(d):02d}"
    except (ValueError, AttributeError):
        return None


def _sector_name(raw):
    """'半導體類指數' / '航運業類指數  ' → '半導體' / '航運'; non-sector → None."""
    name = str(raw).strip().replace(" ", "")
    if not name.endswith("類指數"):
        return None
    name = name[:-3]
    if name == "航運業":
        name = "航運"
    return name if name in SECTOR_CODES else None


# ---- parsers (pure; unit-tested against captured payload shapes) ------------
def parse_sector_closes(payload):
    """MI_INDEX type=IND → {sector: close}. Empty dict on a no-trade day."""
    out = {}
    for tb in (payload or {}).get("tables") or []:
        if "價格指數(臺灣證券交易所)" not in (tb.get("title") or ""):
            continue
        for row in tb.get("data") or []:
            sec = _sector_name(row[0]) if row else None
            close = _num(row[1]) if sec and len(row) > 1 else None
            if sec and close is not None:
                out[sec] = close
    return out


def parse_sector_turnover(payload):
    """BFIAMU → {sector: 成交金額 億元}."""
    out = {}
    if (payload or {}).get("stat") != "OK":
        return out
    for row in payload.get("data") or []:
        sec = _sector_name(row[0]) if row else None
        val = _num(row[2]) if sec and len(row) > 2 else None
        if sec and val is not None:
            out[sec] = round(val / 1e8, 2)
    return out


def parse_taiex_month(ohlc_payload, turnover_payload):
    """MI_5MINS_HIST + FMTQIK (same month) → {date: [o, h, l, c, turnover]}."""
    turnover = {}
    if (turnover_payload or {}).get("stat") == "OK":
        for row in turnover_payload.get("data") or []:
            d = _roc_to_iso(row[0])
            v = _num(row[2]) if len(row) > 2 else None
            if d and v is not None:
                turnover[d] = round(v / 1e8, 2)
    out = {}
    if (ohlc_payload or {}).get("stat") == "OK":
        for row in ohlc_payload.get("data") or []:
            d = _roc_to_iso(row[0])
            vals = [_num(x) for x in row[1:5]]
            if d and None not in vals:
                out[d] = vals + [turnover.get(d)]
    return out


def leaders_from_openapi(companies, quotes):
    """t187ap03_L + STOCK_DAY_ALL → {sector: {code, name, cap(億)}} by market cap."""
    px = {}
    for q in quotes or []:
        c = _num(q.get("ClosingPrice"))
        if c:
            px[str(q.get("Code", "")).strip()] = c
    code_to_sector = {v: k for k, v in SECTOR_CODES.items()}
    best = {}
    for co in companies or []:
        sec = code_to_sector.get(str(co.get("產業別", "")).strip())
        code = str(co.get("公司代號", "")).strip()
        shares = _num(co.get("已發行普通股數或TDR原股發行股數"))
        if not sec or not shares or code not in px:
            continue
        cap = shares * px[code] / 1e8
        if sec not in best or cap > best[sec]["cap"]:
            best[sec] = {"code": code, "name": str(co.get("公司簡稱", "")).strip(),
                         "cap": round(cap)}
    return best


# ---- store I/O ---------------------------------------------------------------
def _path(name):
    return os.path.join(STORE_DIR, name)


def load_store(name, default):
    try:
        with open(_path(name), encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return default


def _is_date_keyed(obj):
    return isinstance(obj, dict) and bool(obj) and all(
        isinstance(k, str) and len(k) == 10 and k[4] == "-" for k in obj)


def _dumps(obj, indent=""):
    """Sorted JSON with one session per line, so the daily git diff is just
    the appended dates instead of a rewritten single-line blob. Dicts nest
    line by line until a date-keyed level; below that, values are compact."""
    compact = dict(ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    if not isinstance(obj, dict) or not obj:
        return json.dumps(obj, **compact)
    inner = indent + " "
    parts = []
    for k in sorted(obj):
        v = obj[k]
        nest = isinstance(v, dict) and not _is_date_keyed(obj)
        body = _dumps(v, inner) if nest else json.dumps(v, **compact)
        parts.append(f"{inner}{json.dumps(k, ensure_ascii=False)}:{body}")
    return "{\n" + ",\n".join(parts) + "\n" + indent + "}"


def save_store(name, obj):
    os.makedirs(STORE_DIR, exist_ok=True)
    tmp = _path(name) + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        f.write(_dumps(obj) + "\n")
    os.replace(tmp, _path(name))


# ---- fetch + accumulate --------------------------------------------------------
def _month_starts(start, end):
    d = start.replace(day=1)
    while d <= end:
        yield d
        d = (d.replace(day=28) + datetime.timedelta(days=4)).replace(day=1)


def update_taiex(end_date, start_date=None, pause=1.0):
    """Fetch TAIEX months [start..end] that are missing or still open.

    Without ``start_date`` only the end month (and the previous one when the
    store has no row for it) is refreshed — a daily run costs 2–4 calls.
    Returns (store, n_new_rows).
    """
    store = load_store("taiex.json", {})
    if start_date is None:
        prev = end_date.replace(day=1) - datetime.timedelta(days=1)
        has_prev = any(k.startswith(prev.strftime("%Y-%m")) for k in store)
        start_date = end_date if has_prev else prev
    before = len(store)
    for i, m in enumerate(_month_starts(start_date, end_date)):
        if i:
            time.sleep(pause)
        ymd = m.strftime("%Y%m01")
        ohlc = _get_json_retry(f"{_TWSE}/TAIEX/MI_5MINS_HIST?date={ymd}&response=json")
        time.sleep(pause)
        turn = _get_json_retry(f"{_TWSE}/afterTrading/FMTQIK?date={ymd}&response=json")
        if ohlc is None or turn is None:
            log.warning("TAIEX %s 抓取失敗，留待下次補齊", m.strftime("%Y-%m"))
            continue
        store.update(parse_taiex_month(ohlc, turn))
    save_store("taiex.json", store)
    return store, len(store) - before


def update_sectors(end_date, start_date=None, max_calls=20, pause=1.0, today=None):
    """Fetch the per-day sector closes + turnover for sessions not yet stored.

    Weekends are skipped without a call; weekday holidays are remembered in
    ``no_trade`` so they are queried once only. ``end_date`` == today is
    never marked no_trade (the close may simply not be published yet).
    Returns (store, n_new_days).
    """
    store = load_store("sectors.json", {"days": {}, "no_trade": []})
    days, no_trade = store["days"], set(store.get("no_trade", []))
    today = today or datetime.date.today()
    if start_date is None:
        last = max(days) if days else None
        start_date = (datetime.date.fromisoformat(last) + datetime.timedelta(days=1)
                      if last else end_date - datetime.timedelta(days=10))
    added, calls = 0, 0
    d = start_date
    while d <= end_date:
        iso = d.isoformat()
        if d.weekday() >= 5 or iso in days or iso in no_trade:
            d += datetime.timedelta(days=1)
            continue
        if calls >= max_calls:
            log.warning("類股回補達單次上限 %d 次，剩餘日期留待下次（%s 起）", max_calls, iso)
            break
        if calls:
            time.sleep(pause)
        ymd = d.strftime("%Y%m%d")
        raw = _get_json_retry(f"{_TWSE}/afterTrading/MI_INDEX?date={ymd}&type=IND&response=json")
        calls += 1
        if raw is None:
            # fetch failure (throttle/outage) — never record it as a holiday
            log.warning("類股 %s 抓取失敗，停止本次回補（下次續補）", iso)
            break
        closes = parse_sector_closes(raw)
        if closes:
            time.sleep(pause)
            turn_raw = _get_json_retry(f"{_TWSE}/afterTrading/BFIAMU?date={ymd}&response=json")
            calls += 1
            turn = parse_sector_turnover(turn_raw)
            days[iso] = {s: [c, turn.get(s)] for s, c in closes.items()}
            added += 1
        elif d < today:
            no_trade.add(iso)       # TWSE answered: no session that day
        d += datetime.timedelta(days=1)
    store["no_trade"] = sorted(no_trade)[-60:]
    save_store("sectors.json", store)
    return store, added


# ---- 籌碼：三大法人買賣超＋融資融券（2026-12-16 加入） -------------------------
# BFI82U (amounts, NTD) and MI_MARGN selectType=MS (market summary) are both
# per-day. The trading calendar comes from sectors.json (only sessions the
# store already knows are fetched — no holiday logic needed). MI_MARGN is
# published hours after BFI82U, so a session may first be stored with
# institutional flows only; later runs fill its margin (CHIPS_MARGIN_RECHECK).
CHIPS_MARGIN_RECHECK = 10      # recent sessions re-tried for a late margin table


def parse_bfi82u(payload):
    """BFI82U → {"foreign","trust","dealer","total"} net buy in 億元, or None."""
    if (payload or {}).get("stat") != "OK":
        return None
    net = {}
    for row in payload.get("data") or []:
        if len(row) < 4:
            continue
        name, v = str(row[0]), _num(row[3])
        if v is None:
            continue
        if name.startswith("外資"):
            net["foreign"] = net.get("foreign", 0.0) + v
        elif name.startswith("投信"):
            net["trust"] = net.get("trust", 0.0) + v
        elif name.startswith("自營商"):
            net["dealer"] = net.get("dealer", 0.0) + v
        elif name.startswith("合計"):
            net["total"] = v
    if "total" not in net:
        return None
    return {k: round(v / 1e8, 2) for k, v in net.items()}


def parse_margin_summary(payload):
    """MI_MARGN selectType=MS → {"margin_lots","short_lots","margin_amt"(億)} or None."""
    if (payload or {}).get("stat") != "OK":
        return None
    out = {}
    for tb in payload.get("tables") or []:
        for row in tb.get("data") or []:
            if not row or len(row) < 6:
                continue
            name, bal = str(row[0]), _num(row[5])
            if bal is None:
                continue
            if name.startswith("融資(交易單位)"):
                out["margin_lots"] = int(bal)
            elif name.startswith("融券(交易單位)"):
                out["short_lots"] = int(bal)
            elif name.startswith("融資金額"):
                out["margin_amt"] = round(bal / 1e5, 2)        # 仟元 → 億元
    return out if "margin_lots" in out else None


def update_chips(sessions, max_calls=20, pause=1.0):
    """Fill chips.json for the given trading-day ISO dates (oldest first).

    Fetches BFI82U for sessions not yet stored, and MI_MARGN for stored
    sessions still missing margin (late publication). A transport failure
    stops the run — never recorded as "no data". Returns (store, n_new).
    """
    store = load_store("chips.json", {"days": {}})
    days = store["days"]
    recheck = set(sorted(sessions)[-CHIPS_MARGIN_RECHECK:])
    calls, added = 0, 0
    for iso in sorted(sessions):
        have = days.get(iso) or {}
        need_inst = "total" not in have
        need_margin = "margin_lots" not in have and (need_inst or iso in recheck)
        if not (need_inst or need_margin):
            continue
        if calls >= max_calls:
            log.warning("籌碼回補達單次上限 %d 次，剩餘日期留待下次（%s 起）", max_calls, iso)
            break
        ymd = iso.replace("-", "")
        if need_inst:
            if calls:
                time.sleep(pause)
            raw = _get_json_retry(f"{_TWSE}/fund/BFI82U?dayDate={ymd}&type=day&response=json")
            calls += 1
            if raw is None:
                log.warning("三大法人 %s 抓取失敗，停止本次回補", iso)
                break
            inst = parse_bfi82u(raw)
            if inst:
                have.update(inst)
                added += 1
        if need_margin:
            time.sleep(pause)
            raw = _get_json_retry(f"{_TWSE}/marginTrading/MI_MARGN?date={ymd}&selectType=MS&response=json")
            calls += 1
            if raw is None:
                log.warning("融資 %s 抓取失敗，停止本次回補", iso)
                if have:
                    days[iso] = have
                break
            mg = parse_margin_summary(raw)
            if mg:
                have.update(mg)
        if have:
            days[iso] = have
    save_store("chips.json", store)
    return store, added


def update_leaders(today=None, force=False):
    """Market-cap leader per sector, refreshed every LEADER_TTL_DAYS."""
    today = today or datetime.date.today()
    store = load_store("leaders.json", {})
    try:
        age = (today - datetime.date.fromisoformat(store.get("as_of", ""))).days
    except ValueError:
        age = None
    if not force and age is not None and age < LEADER_TTL_DAYS and store.get("map"):
        return store
    companies = _get_json(f"{_OPENAPI}/opendata/t187ap03_L", timeout=60)
    quotes = _get_json(f"{_OPENAPI}/exchangeReport/STOCK_DAY_ALL", timeout=60)
    fresh = leaders_from_openapi(companies, quotes)
    if len(fresh) >= len(SECTOR_CODES) - 2:     # tolerate a sector or two missing
        store = {"as_of": today.isoformat(), "map": fresh}
        save_store("leaders.json", store)
    elif not store.get("map"):
        store = {"as_of": "", "map": {s: {"code": c, "name": n, "cap": None}
                                      for s, (c, n) in FALLBACK_LEADERS.items()}}
        log.warning("龍頭股市值更新失敗，使用內建名單（2026-11-29 版）")
    return store
