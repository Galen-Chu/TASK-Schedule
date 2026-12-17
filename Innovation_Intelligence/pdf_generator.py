#!/usr/bin/env python3
"""Innovation Intelligence — 全球生態脈動與轉折報告 PDF (7-page A4).

Visual-first (Galen, 2026-11-29: maps and charts, avoid text-only pages):

  P1 今日地球脈動        比昨天多了什麼・12 格世界狀態儀表板・轉折訊號
  P2 自然生態事件        世界事件地圖・編號警報表・地震規模時間圖・火山週報
  P3 大氣與溫室氣體      逐年全球氣溫 vs 1.5°C・CO2 年增率・CH4
  P4 海洋與冰            ENSO 長條・南北極海冰 vs 常態範圍 vs 紀錄年・珊瑚白化
  P5 轉折偵測            斷點標記・早期警訊・Gymnasium 偵測器回測
  P6 人類的回應 × 台灣   再生能源占比・排放・台灣空品/天氣/河川
  P7 方法論              世界狀態 → 偵測 → 回測 流程圖・資料來源・限制

Colour: data marks use core.charts.CAT (validated); chrome keeps the brand.
Status (常態/偏離/極端) always ships icon + label, never colour alone.
"""
import datetime
import os
import sys

_REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if _REPO_ROOT not in sys.path:
    sys.path.insert(0, _REPO_ROOT)

from reportlab.graphics.shapes import Circle, Drawing, Line, Polygon, Rect, String
from reportlab.lib import colors
from reportlab.lib.styles import ParagraphStyle
from reportlab.platypus import PageBreak, Paragraph, Spacer, Table, TableStyle

from core import charts as Ch
from core import design_tokens as T
from core.data.earth import GDACS_TYPES, OWID_ZH, TW_CITIES, TW_RIVERS
from core.fonts import FONT_CJK
from core.pdf_engine import en, footer_factory, make_title_row, new_doc, standard_styles
from Innovation_Intelligence.analysis import pm_band

ACCENT = T.TEAL
W = T.PRINTABLE_WIDTH
DISCLAIMER = "本報告彙整公開地球系統資料與自動化轉折偵測，僅供理解趨勢參考；偵測結果非預測。"
_PAGE_TOTAL = 7
TYPE_COLOR = {"FL": Ch.CAT["blue"], "WF": Ch.CAT["orange"], "ICE": Ch.CAT["aqua"],
              "DR": Ch.CAT["yellow"], "VO": Ch.CAT["magenta"], "CORAL": Ch.CAT["green"],
              "TC": Ch.CAT["violet"], "EQ": Ch.HEX("#4B5566")}
TYPE_ZH = dict(GDACS_TYPES, ICE="海冰/湖冰", CORAL="珊瑚白化")
STATUS_LABEL = {"normal": "常態", "high": "偏離", "extreme": "極端"}


def _P(text, st):
    return Paragraph(en(text), st)


def _styles():
    s = standard_styles()
    base = dict(fontName=FONT_CJK, textColor=T.TEXT_BODY)
    s["cell"] = ParagraphStyle("cell", fontSize=7.4, leading=9.6, **base)
    s["cell_c"] = ParagraphStyle("cell_c", parent=s["cell"], alignment=1)
    s["th_s"] = ParagraphStyle("th_s", fontName=FONT_CJK, fontSize=7.5, leading=9.8, textColor=T.WHITE, alignment=1)
    s["note"] = ParagraphStyle("note", fontName=FONT_CJK, fontSize=7.2, leading=10, textColor=T.TEXT_SUB)
    s["tt"] = ParagraphStyle("tt", fontName=FONT_CJK, fontSize=7.2, leading=9.2, textColor=T.TEXT_SUB)
    s["tv"] = ParagraphStyle("tv", fontName=FONT_CJK, fontSize=12.5, leading=15, textColor=T.INK)
    s["td"] = ParagraphStyle("td", fontName=FONT_CJK, fontSize=7, leading=9, textColor=T.TEXT_SUB)
    s["tp"] = ParagraphStyle("tp", fontName=FONT_CJK, fontSize=6.2, leading=7.8, textColor=T.TEXT_MUTED)
    s["h2"] = ParagraphStyle("h2", fontName=FONT_CJK, fontSize=10, leading=13, textColor=T.NAVY,
                             spaceBefore=4, spaceAfter=3)
    return s


def _chip(status, label=None):
    """Status = icon + label + colour (never colour alone)."""
    return (f'<font color="{Ch.STATUS_HEX[status]}">{Ch.STATUS_ICON[status]} '
            f'{label or STATUS_LABEL[status]}</font>')


def _table(rows, widths, s, bg=None, extra=None):
    t = Table(rows, colWidths=widths, repeatRows=1)
    t.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), bg or ACCENT), ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("GRID", (0, 0), (-1, -1), 0.4, Ch.GRID), ("BACKGROUND", (0, 1), (-1, -1), T.BG_CARD),
        ("LEFTPADDING", (0, 0), (-1, -1), 3), ("RIGHTPADDING", (0, 0), (-1, -1), 3),
        ("TOPPADDING", (0, 0), (-1, -1), 2), ("BOTTOMPADDING", (0, 0), (-1, -1), 2),
    ] + (extra or [])))
    return t


def _th(labels, s):
    return [_P(f"<b>{x}</b>", s["th_s"]) for x in labels]


def _side(*flows, widths=None):
    widths = widths or [W / len(flows)] * len(flows)
    t = Table([list(flows)], colWidths=widths)
    t.setStyle(TableStyle([("VALIGN", (0, 0), (-1, -1), "TOP"), ("LEFTPADDING", (0, 0), (-1, -1), 0),
                           ("RIGHTPADDING", (0, 0), (-1, -1), 4)]))
    return t


def _header(story, title, sub, date_str, s, eyebrow=None, first=False):
    if not first:
        story.append(PageBreak())
    story.extend(make_title_row(title, sub, date_str, ACCENT, s, eyebrow_text=eyebrow))


def _month_labels(n=366):
    starts = [1, 32, 60, 91, 121, 152, 182, 213, 244, 274, 305, 335]
    return {d + 14: f"{i + 1}月" for i, d in enumerate(starts) if d + 14 < n}


def _by_doy(points, n=366):
    arr = [None] * n
    for doy, v in points:
        if 1 <= doy <= n:
            arr[doy - 1] = v
    return arr


# ---- P1 -------------------------------------------------------------------------------------
def _tile(s, title, value, delta, status, spark, period):
    return [_P(title, s["tt"]), _P(f"<b>{value}</b>", s["tv"]),
            _P(f"{delta}　{_chip(status)}", s["td"]), spark, _P(period, s["tp"])]


def _tiles(data, s):
    tw, th = W / 4 - 10, 30
    out = []
    t = data.get("temp")
    if t:
        (d, v), (_, pv) = t["latest"], t["prev"]
        out.append(_tile(s, "全球地表氣溫（相對工業化前）", f"{v:.2f}°C", f"較前日 {v - pv:+.2f}",
                         "extreme" if v >= 1.5 else "high" if v >= 1.2 else "normal",
                         Ch.sparkline(t["spark"], tw, th, ref=1.5), f"近 90 日・虛線 1.5°C・{d:%m-%d}"))
    co = data.get("co2")
    if co:
        out.append(_tile(s, "大氣 CO2（Mauna Loa）", f"{co['latest'][1]:.1f} ppm",
                         f"年增 {co['yoy']:+.1f} ppm" if co["yoy"] else "—", "high",
                         Ch.sparkline(co["spark"], tw, th), f"近 365 日・{co['latest'][0]:%m-%d}"))
    ch = data.get("ch4")
    if ch:
        out.append(_tile(s, "甲烷 CH4（全球月均）", f"{ch['latest'][1]:,.0f} ppb", f"年增 {ch['yoy']:+.1f} ppb",
                         "high", Ch.sparkline(ch["spark"], tw, th), f"近 5 年・{ch['latest'][0]:%Y-%m}"))
    en_ = data.get("enso")
    if en_:
        v = en_["latest"][2]
        out.append(_tile(s, "聖嬰指數 ONI", f"{v:+.2f}", en_["phase"],
                         "extreme" if abs(v) >= 1.5 else "high" if abs(v) >= 0.5 else "normal",
                         Ch.sparkline([x[2] for x in en_["series"][-36:]], tw, th, kind="diverging"),
                         f"近 36 期・{en_['latest'][0]}"))
    for key, nm in (("ice_n", "北極海冰"), ("ice_s", "南極海冰")):
        ice = data.get(key)
        if ice:
            out.append(_tile(s, f"{nm}（距 1991–2020 同日）", f"{ice['anom']:+.2f} 百萬km²",
                             f"面積 {ice['latest'][1]:.2f}・z {ice['z']:+.1f}", _sz(ice["z"]),
                             Ch.sparkline(ice["spark"], tw, th, ref=0), "近 365 日距平・虛線＝常態"))
    ao = data.get("ao")
    if ao:
        v = ao["latest"][1]
        out.append(_tile(s, "北極振盪 AO", f"{v:+.2f}", "負值易有寒潮南下", _sz(v),
                         Ch.sparkline(ao["spark"], tw, th, kind="diverging"), f"近 24 月・{ao['latest'][0]:%Y-%m}"))
    kp = data.get("kp")
    if kp:
        out.append(_tile(s, "地磁擾動 Kp", f"{kp['latest'][1]:.1f}", f"7 日最高 {kp['max7']:.1f}（≥5 磁暴）",
                         "extreme" if kp["max7"] >= 5 else "normal", Ch.sparkline(kp["spark"], tw, th, kind="bars"),
                         "近 7 日・每 3 小時"))
    q = data.get("quakes")
    if q is not None:
        days = {}
        for x in q:
            days[x["time"][:10]] = days.get(x["time"][:10], 0) + 1
        mx = max((x["mag"] for x in q), default=0)
        out.append(_tile(s, "全球地震（M4.5+）", f"{len(q)} 次", f"最大 M{mx:.1f}",
                         "extreme" if mx >= 7 else "high" if mx >= 6 else "normal",
                         Ch.sparkline([days[k] for k in sorted(days)], tw, th, kind="bars", color=Ch.GRAYS[3]),
                         "近 7 日・每日次數"))
    g = data.get("gdacs")
    if g is not None:
        red = sum(1 for x in g if x["alert"] == "Red")
        out.append(_tile(s, "災害警報（GDACS 橙/紅）", f"{len(g)} 件", f"紅色 {red} 件",
                         "extreme" if red else "high" if g else "normal",
                         _P("・".join(f"{TYPE_ZH[k]} {sum(1 for x in g if x['type'] == k)}"
                                      for k in sorted({x['type'] for x in g})) or "無", s["td"]),
                         "近 7 日仍在更新的事件"))
    air = data.get("tw_air")
    if air:
        series = [sum(c[i][1] for c in air.values()) / len(air) for i in range(min(len(c) for c in air.values()))]
        label, st = pm_band(series[-1])
        out.append(_tile(s, "台灣 PM2.5（四城日均）", f"{series[-1]:.0f} μg/m³", label, st,
                         Ch.sparkline(series, tw, th, ref=15), "近 30 日・虛線 15"))
    rv = data.get("tw_rivers")
    if rv:
        worst = max(rv.values(), key=lambda r: {"normal": 0, "high": 1, "extreme": 2}[r["status"]])
        name = next(k for k, r in rv.items() if r is worst)
        out.append(_tile(s, "台灣主要河川（7 日峰值）", f"{name} {worst['peak7']:,.0f} m³/s",
                         f"警戒線 {worst['p99']:,.0f}", worst["status"],
                         Ch.sparkline([v for _, v in worst["series"]], tw, th, ref=worst["p90"]),
                         "近 30 日＋預報 7 日・虛線 P90"))
    if not out:
        return Ch.no_data(W, 120, "儀表板數據待補（本次所有資料源皆無回應）")
    while len(out) % 4:
        out.append([_P("", s["tt"])])
    rows = [[Table([[x] for x in out[r * 4 + c]], colWidths=[tw]) for c in range(4)]
            for r in range(len(out) // 4)]
    t = Table(rows, colWidths=[W / 4] * 4)
    t.setStyle(TableStyle([("BOX", (0, 0), (-1, -1), 0.5, Ch.GRID), ("INNERGRID", (0, 0), (-1, -1), 0.5, Ch.GRID),
                           ("BACKGROUND", (0, 0), (-1, -1), T.BG_CARD), ("VALIGN", (0, 0), (-1, -1), "TOP"),
                           ("TOPPADDING", (0, 0), (-1, -1), 4), ("BOTTOMPADDING", (0, 0), (-1, -1), 3)]))
    return t


def _sz(z):
    a = abs(z or 0)
    return "extreme" if a >= 2 else "high" if a >= 1 else "normal"


def _page_pulse(story, data, date_str, s):
    _header(story, "今日地球脈動", f"{data.get('sources_ok_n', 0)}/{data.get('sources_total', 0)} 個公開資料源｜"
            "儀表板每格＝現值・變化・偏離程度・走勢", date_str, s, eyebrow="Innovation Intelligence", first=True)
    icon = {"new": ("◆", Ch.STATUS_HEX["extreme"]), "up": ("▲", Ch.STATUS_HEX["high"]),
            "down": ("▼", Ch.STATUS_HEX["normal"]), "info": ("○", Ch.STATUS_HEX["normal"])}
    changes = data.get("changes") or []
    since = data.get("changes_since")
    rows = [[_P(f'<font color="{icon[k][1]}"><b>{icon[k][0]}</b></font> {txt}', s["cell"])]
            for k, txt in changes[:7]]
    if len(changes) > 7:
        rows.append([_P(f"…另有 {len(changes) - 7} 項，見 P2／P5", s["note"])])
    box = Table([[_P(f"<b>比昨天多了什麼</b>" + (f"（對照 {since}）" if since else ""), s["h2"])]] + rows,
                colWidths=[W])
    box.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, -1), colors.HexColor(T.RAMP_TEAL[0])),
                             ("LINEBEFORE", (0, 0), (0, -1), 3.5, ACCENT),
                             ("LEFTPADDING", (0, 0), (-1, -1), 9), ("TOPPADDING", (0, 0), (-1, -1), 1.5),
                             ("BOTTOMPADDING", (0, 0), (-1, -1), 1.5)]))
    story += [box, Spacer(1, 6), _tiles(data, s), Spacer(1, 6)]
    sig = data.get("signals") or []
    story.append(_P("<b>轉折訊號</b>　斷點＝突然跳階・折返點＝方向反轉・轉捩點＝逼近臨界或跨越門檻", s["h2"]))
    rows = [_th(("類型", "指標", "訊號", "程度"), s)]
    for kind, title, detail, st in sig[:8]:
        rows.append([_P(f"<b>{kind}</b>", s["cell_c"]), _P(title, s["cell"]), _P(detail, s["cell"]),
                     _P(_chip(st), s["cell_c"])])
    if len(rows) == 1:
        rows.append([_P("—", s["cell_c"]), _P("數據待補", s["cell"]), _P("", s["cell"]), _P("", s["cell"])])
    story.append(_table(rows, [52, 160, W - 272, 60], s))


# ---- P2 -------------------------------------------------------------------------------------
def _quake_strip(quakes, width, height=92):
    if not quakes:
        return Ch.no_data(width, height)
    d = Drawing(width, height)
    left, bottom, pw, ph = 30, 14, width - 40, height - 26
    t0 = datetime.datetime.strptime(quakes[0]["time"], "%Y-%m-%d %H:%M")
    t1 = datetime.datetime.strptime(quakes[-1]["time"], "%Y-%m-%d %H:%M")
    span = (t1 - t0).total_seconds() or 1
    lo, hi = 4.5, max(7.0, max(q["mag"] for q in quakes) + 0.2)
    for m in range(5, int(hi) + 1):
        y = bottom + (m - lo) / (hi - lo) * ph
        d.add(Line(left, y, left + pw, y, strokeColor=Ch.GRID, strokeWidth=0.4))
        d.add(String(left - 3, y - 2.4, f"M{m}", fontName=FONT_CJK, fontSize=6.3, fillColor=T.TEXT_MUTED,
                     textAnchor="end"))
    boxes = []
    for q in sorted(quakes, key=lambda q: -q["mag"]):
        t = datetime.datetime.strptime(q["time"], "%Y-%m-%d %H:%M")
        x = left + (t - t0).total_seconds() / span * pw
        y = bottom + (q["mag"] - lo) / (hi - lo) * ph
        d.add(Circle(x, y, 1.6 + (q["mag"] - 4.5) * 1.3, fillColor=None, strokeColor=Ch.HEX("#4B5566"),
                     strokeWidth=0.7))
        if q["mag"] >= 6 and len(boxes) < 4:
            txt = f"M{q['mag']} {q['place'].split(',')[-1].split(' - ')[0].strip()[:14]}"
            ly, lx = y - 2.4, min(x + 5, left + pw - len(txt) * 3.4)
            while any(abs(ly - by) < 8 and abs(lx - bx) < 70 for bx, by in boxes):
                ly -= 8.5
            boxes.append((lx, ly))
            d.add(String(lx, ly, txt, fontName=FONT_CJK, fontSize=6.3, fillColor=T.INK))
    for k in range(0, 8):
        t = t0 + datetime.timedelta(days=k)
        if t > t1:
            break
        d.add(String(left + (t - t0).total_seconds() / span * pw, 2, f"{t:%m-%d}", fontName=FONT_CJK,
                     fontSize=6.3, fillColor=T.TEXT_MUTED, textAnchor="middle"))
    d.add(String(left, height - 9, "地震規模 × 時間（近 7 日 M4.5+）", fontName=FONT_CJK, fontSize=7.6,
                 fillColor=T.NAVY))
    return d


def _page_events(story, data, date_str, s):
    _header(story, "自然生態事件", "全球災害警報、野火、海冰、珊瑚白化與地震｜編號＝橙/紅色災害警報（詳見下表）",
            date_str, s)
    pts, numbered, events = [], [], []
    for q in data.get("quakes") or []:
        pts.append((q["lon"], q["lat"], 1.2 + (q["mag"] - 4.5) * 1.6, None, TYPE_COLOR["EQ"]))
    for c in data.get("coral") or []:
        if c[3] >= 3:
            pts.append((c[1], c[2], 1.8, TYPE_COLOR["CORAL"], None))
    for e in data.get("eonet") or []:
        k = {"wildfires": "WF", "seaLakeIce": "ICE", "volcanoes": "VO", "severeStorms": "TC",
             "floods": "FL"}.get(e["category"])
        if k:
            pts.append((e["lon"], e["lat"], 2.2, TYPE_COLOR[k], None))
    for i, g in enumerate(sorted(data.get("gdacs") or [], key=lambda x: (x["alert"] != "Red", x["type"])), 1):
        numbered.append((g["lon"], g["lat"], i, TYPE_COLOR[g["type"]]))
        events.append((i, g))
    story.append(Ch.world_map(W, pts, numbered))
    story.append(Ch.legend([("dot", TYPE_COLOR[k], TYPE_ZH[k]) for k in ("FL", "WF", "ICE", "DR", "VO", "CORAL", "TC")]
                           + [("ring", TYPE_COLOR["EQ"], "地震（圈大小＝規模）")], W, size=6.8))
    story.append(Spacer(1, 4))
    rows = [_th(("#", "類型", "警報", "地點", "影響", "期間"), s)]
    for i, g in events[:9]:
        rows.append([_P(str(i), s["cell_c"]), _P(TYPE_ZH[g["type"]], s["cell"]),
                     _P(_chip("extreme", "紅色") if g["alert"] == "Red" else _chip("high", "橙色"), s["cell_c"]),
                     _P((g["country"] or g["name"])[:46], s["cell"]), _P(g["severity"][:60] or "—", s["cell"]),
                     _P(f"{g['from'][5:]}～{g['to'][5:]}", s["cell_c"])])
    if len(rows) == 1:
        rows.append([_P("—", s["cell_c"])] + [_P("近 7 日沒有橙／紅色災害警報" if j == 2 else "", s["cell"])
                                              for j in range(5)])
    story.append(_table(rows, [18, 46, 46, 170, W - 352, 72], s))
    story.append(Spacer(1, 4))
    vol = data.get("volcano") or []
    vrows = [[_P("<b>火山週報（Smithsonian）</b>", s["cell"])]]
    for v in vol[:9]:
        parts = v["title"].split(" - ")
        vrows.append([_P(f"{parts[0]}｜{parts[-1] if len(parts) > 2 else ''}", s["cell"])])
    vt = Table(vrows if vol else vrows + [[_P("數據待補", s["cell"])]], colWidths=[W * 0.42 - 6])
    vt.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, -1), T.BG_CARD), ("TOPPADDING", (0, 0), (-1, -1), 1),
                            ("BOTTOMPADDING", (0, 0), (-1, -1), 1)]))
    story.append(_side(_quake_strip(data.get("quakes"), W * 0.58 - 6), vt, widths=[W * 0.58, W * 0.42]))


# ---- P3 -------------------------------------------------------------------------------------
def _page_atmos(story, data, date_str, s):
    _header(story, "大氣與溫室氣體", "ERA5 全球每日氣溫（相對工業化前 1850–1900）・NOAA 溫室氣體觀測", date_str, s)
    t = data.get("temp")
    if t:
        years = sorted(t["years"])
        lines = []
        for i, yr in enumerate(years):
            cur = yr == years[-1]
            col = Ch.EMPH if cur else Ch.GRAYS[min(i, 2)]
            lines.append((f"{yr}" + (f" {t['years'][yr][-1][1]:.2f}°C" if cur else ""),
                          _by_doy(t["years"][yr]), col, 2.0 if cur else 1.0))
        story.append(Ch.ts_panel(W, 230, 366, lines=lines, refs=[(1.5, "1.5°C 門檻")],
                                 x_labels=_month_labels(), title="全球地表氣溫，逐年對照（7 日平均）",
                                 unit="°C", fmt="{:.1f}"))
        rec_hi, _ = t["records365"]
        c = t["cross15"] or {}
        kp = [("最新日值", f"{t['latest'][1]:.2f}°C（{t['latest'][0]:%m-%d}"
                         + ("，初值" if t["status_flag"] == "PRELIMINARY" else "") + "）"),
              ("近 365 日均值", f"{c.get('running_mean', 0):.2f}°C" + ("，高於 1.5°C" if c.get("above") else "")),
              ("近 365 日創同日新高", f"{rec_hi} 天"),
              ("今日", "創同日歷史新高" if t["record"] == "high" else "未創紀錄")]
        story.append(_table([_th([k for k, _ in kp], s), [_P(f"<b>{v}</b>", s["cell_c"]) for _, v in kp]],
                            [W / 4] * 4, s))
    else:
        story.append(Ch.no_data(W, 230))
    story.append(Spacer(1, 8))
    co, ch = data.get("co2"), data.get("ch4")
    half = W / 2 - 4
    if co:
        g = co["growth"]
        b = co["break"]
        vm = [(next(i for i, (d, _) in enumerate(g) if d >= b["date"]), f"斷點 {b['date']:%Y-%m}")] \
            if b and b.get("date") and b["date"] >= g[0][0] else []
        left = Ch.ts_panel(half, 190, len(g), bars=("年增", [v for _, v in g], Ch.CAT["blue"], Ch.CAT["orange"]),
                           x_labels={i: f"{d:%Y}" for i, (d, _) in enumerate(g) if d.month == 1 and d.year % 5 == 0},
                           title="CO2 年增率（12 個月差）", unit="ppm/年", end_labels=False, zero=True, vmarks=vm)
    else:
        left = Ch.no_data(half, 190)
    if ch:
        sr = ch["series"]
        right = Ch.ts_panel(half, 190, len(sr), lines=[("CH4", [v for _, v in sr], Ch.CAT["violet"], 1.4)],
                            x_labels={i: f"{d:%Y}" for i, (d, _) in enumerate(sr) if d.month == 1 and d.year % 5 == 0},
                            title="甲烷 CH4 全球月均", unit="ppb", fmt="{:,.0f}", end_labels=False)
    else:
        right = Ch.no_data(half, 190)
    story.append(_side(left, right))
    if t:
        annual = {}
        for d_, v in t["monthly"]:
            annual.setdefault(d_.year, []).append(v)
        yrs = sorted(annual)
        vals = [sum(annual[y]) / len(annual[y]) for y in yrs]
        story.append(Spacer(1, 8))
        story.append(Ch.stripes(vals, {i: str(y) for i, y in enumerate(yrs) if y % 10 == 0}, W, 64,
                                title=f"暖化條紋：{yrs[0]}–{yrs[-1]} 年均氣溫（藍＝低於期間平均・紅＝高於；"
                                      f"{yrs[-1]} 年至今 {vals[-1]:.2f}°C）"))
    if co:
        story.append(_P(f"CO2 {co['latest'][1]:.1f} ppm（{co['latest'][0]:%Y-%m-%d}），已越過 {co['milestone']} ppm"
                        + (f"（首次於 {co['milestone_first']:%Y-%m-%d}）" if co["milestone_first"] else "")
                        + f"；近一年增加 {co['yoy']:+.1f} ppm。", s["note"]))


# ---- P4 -------------------------------------------------------------------------------------
def _ice_panel(ice, width, title):
    if not ice:
        return Ch.no_data(width, 150)
    band = ice["band"]
    lo = [band.get(k, (None,))[0] for k in range(1, 367)]
    hi = [band.get(k, (None, None, None))[2] for k in range(1, 367)]
    med = [band.get(k, (None, None, None))[1] for k in range(1, 367)]
    lines = [("1991–2020 中位", med, Ch.GRAYS[1], 1.0)]
    if ice["record_year"]:
        lines.append((f"{ice['record_year']}（紀錄低）", _by_doy(ice["record_year_series"]), Ch.GRAYS[3], 1.0))
    lines.append((f"{ice['latest'][0].year}", _by_doy(ice["this_year"]), Ch.EMPH, 2.0))
    return Ch.ts_panel(width, 150, 366, lines=lines, band=(lo, hi, Ch.HEX("#ECEFF3")),
                       x_labels={k: v for k, v in _month_labels().items() if int(v[:-1]) % 2 == 1},
                       title=title, unit="百萬km²", fmt="{:.0f}")


def _page_ocean(story, data, date_str, s):
    _header(story, "海洋與冰", "NOAA OISST 海溫距平・ENSO 指數・NSIDC 南北極海冰（灰帶＝1991–2020 範圍）", date_str, s)
    sg = data.get("sst_grid")
    if sg:
        story.append(Ch.heatmap_world(W, sg["cells"], 2.5, 3,
                                      title=f"海表溫度距平 {sg['date']}（相對 1991–2020）"))
        story.append(_P(f"海洋網格中 {sg['warm_share']}% 偏暖 ≥ +1°C、{sg['cold_share']}% 偏冷 ≤ −1°C；"
                        + (f"Niño 3.4 區平均 {sg['nino34']:+.2f}°C（赤道東太平洋暖舌即聖嬰的樣貌）。"
                           if sg["nino34"] is not None else ""), s["note"]))
    else:
        story.append(Ch.no_data(W, 280, "海溫距平圖待補（NOAA ERDDAP 無回應）"))
    story.append(Spacer(1, 4))
    en_ = data.get("enso")
    if en_:
        sr = en_["series"]
        story.append(Ch.ts_panel(W, 110, len(sr), bars=("ONI", [v for _, _, v in sr], Ch.DIV_POS, Ch.DIV_NEG),
                                 refs=[(0.5, "+0.5 聖嬰"), (-0.5, "−0.5 反聖嬰")], zero=True,
                                 x_labels={i: lab.split()[1] for i, (lab, _, _) in enumerate(sr) if lab.startswith("DJF")},
                                 title=f"聖嬰指數 ONI（近 {len(sr)} 期）・目前：{en_['phase']}", fmt="{:+.1f}"))
    else:
        story.append(Ch.no_data(W, 110))
    story.append(Spacer(1, 4))
    half = W / 2 - 4
    story.append(_side(_ice_panel(data.get("ice_n"), half, "北極海冰面積"),
                       _ice_panel(data.get("ice_s"), half, "南極海冰面積")))
    story.append(Spacer(1, 4))
    rows = [_th(("", "今日面積", "距常態", "z", "今日紀錄", "近期折返"), s)]
    for key, nm in (("ice_n", "北極"), ("ice_s", "南極")):
        ice = data.get(key)
        if not ice:
            continue
        r = ice["reversal"] or {}
        rows.append([_P(f"<b>{nm}</b>", s["cell_c"]), _P(f"{ice['latest'][1]:.2f} 百萬km²", s["cell_c"]),
                     _P(f"{ice['anom']:+.2f}", s["cell_c"]), _P(f"{ice['z']:+.1f} {_chip(_sz(ice['z']))}", s["cell_c"]),
                     _P({"low": "同日最低", "high": "同日最高"}.get(ice["record"], "—"), s["cell_c"]),
                     _P(f"{'高峰' if r.get('kind') == 'peak' else '低谷'} {r['date']:%m-%d}，之後 {r['since']:+.2f}"
                        if r.get("kind") else "—", s["cell_c"])])
    story.append(_table(rows, [40, 100, 70, 90, 80, W - 380], s))
    coral = data.get("coral")
    if coral:
        hot = sum(1 for c in coral if c[3] >= 3)
        story.append(_P(f"珊瑚白化：{len(coral)} 個觀測站中 {hot} 站達警戒等級 1 以上（位置見 P2 地圖綠點）。", s["note"]))


# ---- P5 -------------------------------------------------------------------------------------
def _page_turns(story, data, date_str, s):
    _header(story, "轉折偵測：斷點・折返點・轉捩點", "去趨勢後的跳階偵測、早期警訊，以及 Gymnasium 偵測器歷史回測",
            date_str, s)
    t = data.get("temp")
    half = W / 2 - 4
    if t:
        from Innovation_Intelligence.detect import change_points, detrend
        m = t["monthly"][-360:]
        resid, _ = detrend([v for _, v in m])
        cps = change_points(resid)
        left = Ch.ts_panel(half, 170, len(m), lines=[("", resid, Ch.GRAYS[2], 0.8)], zero=True,
                           vmarks=[(i, f"{m[i][0]:%Y-%m}") for i in cps],
                           x_labels={i: f"{d:%Y}" for i, (d, _) in enumerate(m) if d.month == 1 and d.year % 10 == 0},
                           title="全球氣溫月距平（去 30 年趨勢）＋斷點", unit="°C", end_labels=False, fmt="{:+.1f}")
        e = t["ews"]
        if e:
            v = e["var_series"]
            right = Ch.ts_panel(half, 170, len(v), lines=[("", e["ac1_series"], Ch.CAT["violet"], 1.2)],
                                title=f"早期警訊：滾動 lag-1 自相關（{e['ac1_trend']}）", end_labels=False,
                                fmt="{:.2f}")
        else:
            right = Ch.no_data(half, 170)
        story.append(_side(left, right))
    story.append(Spacer(1, 4))
    rows = [_th(("類型", "指標", "訊號", "程度"), s)]
    for kind, title, detail, st in data.get("signals") or []:
        rows.append([_P(f"<b>{kind}</b>", s["cell_c"]), _P(title, s["cell"]), _P(detail, s["cell"]),
                     _P(_chip(st), s["cell_c"])])
    story.append(_table(rows, [52, 160, W - 272, 60], s))
    story.append(Spacer(1, 6))
    sb = data.get("sandbox")
    story.append(_P("<b>Gymnasium 偵測器回測</b>　把歷史逐月重播成 gymnasium.Env；偵測器每步只能看到過去 24 個月，"
                    "決定「現在是否轉折」。準確且越早越高分，誤報扣分。", s["h2"]))
    if not sb:
        story.append(_P("回測待補（gymnasium 未安裝或資料不足）。", s["note"]))
        return
    for key in ("enso_onset", "temp_break"):
        task = sb.get(key)
        if not task:
            continue
        rows = [_th(("偵測器", "得分", "命中", "平均延遲", "每十年誤報", "最近訊號"), s)]
        for r in task["rows"]:
            rows.append([_P(r["policy"], s["cell"]), _P(f"<b>{r['score']:+.1f}</b>", s["cell_c"]),
                         _P(f"{r['detected']}/{r['truths']}（{r['hit_rate']}%）", s["cell_c"]),
                         _P(f"{r['mean_delay']} 月" if r["mean_delay"] is not None else "—", s["cell_c"]),
                         _P(f"{r['false_alarms_per_decade']}", s["cell_c"]),
                         _P((f"{r['last_alarm']}" + ("（近 3 月）" if r["alarm_recent"] else "")) if r["last_alarm"] else "—",
                            s["cell_c"])])
        tb = _table(rows, [74, 34, 70, 46, 48, 66], s, bg=T.INK)
        chart = Ch.hbars([r["policy"] for r in task["rows"]], [r["score"] for r in task["rows"]],
                         W - 346, row_h=11, title="得分（越高越好）")
        story.append(_P(f"<b>{task['title']}</b>　{task['span']}・正確答案 {len(task['truths'])} 次"
                        f"（最近：{'、'.join(task['truths'][-3:])}）・容許延遲 {task['horizon']} 個月", s["cell"]))
        story.append(_side(tb, chart, widths=[342, W - 342]))
        story.append(Spacer(1, 3))
    story.append(_P("聖嬰的正確答案依 NOAA 官方規則；氣溫跳階的正確答案為全歷史事後斷點（對平均值跳階型偵測器有利）。"
                    "誤報多代表單月訊號需等待確認。", s["note"]))


# ---- P6 -------------------------------------------------------------------------------------
def _owid_lines(series, entities, colors_):
    years = sorted({y for e in entities for y, _ in series.get(e, []) if y >= 2000})
    if not years:
        return None, None
    idx = {y: i for i, y in enumerate(years)}
    lines = []
    for e, col in zip(entities, colors_):
        arr = [None] * len(years)
        for y, v in series.get(e, []):
            if y in idx:
                arr[idx[y]] = v
        lines.append((OWID_ZH.get(e, e), arr, col, 1.8 if e == "Taiwan" else 1.2))
    return years, lines


def _page_human(story, data, date_str, s):
    _header(story, "人類的回應 × 台灣在地", "Our World in Data（年資料）・Open-Meteo 台灣天氣／空氣品質／GloFAS 河川流量",
            date_str, s)
    half = W / 2 - 4
    ren, co2 = data.get("owid_renew") or {}, data.get("owid_co2") or {}
    ents = ["World", "Taiwan", "China", "United States", "European Union (27)"]
    cols = [Ch.GRAYS[3], Ch.EMPH, Ch.CAT["blue"], Ch.CAT["violet"], Ch.CAT["aqua"]]
    years, lines = _owid_lines(ren, ents, cols)
    left = (Ch.ts_panel(half, 190, len(years), lines=lines, title="再生能源發電占比", unit="%", fmt="{:.0f}",
                        x_labels={i: str(y) for i, y in enumerate(years) if y % 5 == 0})
            if years else Ch.no_data(half, 190))
    years2, lines2 = _owid_lines(co2, ["World"], [Ch.GRAYS[3]])
    if years2:
        lines2 = [(n, [v / 1e9 if v is not None else None for v in arr], c, w) for n, arr, c, w in lines2]
        right = Ch.ts_panel(half, 190, len(years2), lines=lines2, title="全球 CO2 排放", unit="十億噸", fmt="{:.0f}",
                            x_labels={i: str(y) for i, y in enumerate(years2) if y % 5 == 0}, end_labels=False)
    else:
        right = Ch.no_data(half, 190)
    story.append(_side(left, right))
    tw = co2.get("Taiwan") or []
    if tw:
        peak = max(tw, key=lambda x: x[1])
        story.append(_P(f"台灣 CO2 排放：{tw[-1][0]} 年 {tw[-1][1] / 1e6:,.0f} 百萬噸（峰值 {peak[0]} 年 {peak[1] / 1e6:,.0f}）；"
                        f"再生能源占比 {dict(ren.get('Taiwan', [])).get(years[-1], 0):.1f}%（全球 "
                        f"{dict(ren.get('World', [])).get(years[-1], 0):.1f}%，{years[-1]}）。", s["note"]))
    story.append(Spacer(1, 6))

    air, wx, rv = data.get("tw_air") or {}, data.get("tw_weather") or {}, data.get("tw_rivers") or {}
    pts = []
    for name, lat, lon in TW_CITIES:
        if air.get(name):
            v = air[name][-1][1]
            label, st = pm_band(v)
            pts.append((lon, lat, Ch.HEX(Ch.STATUS_HEX[st]), f"{name} {v:.0f}（{label}）"))
    for name, lat, lon in TW_RIVERS:
        r = rv.get(name)
        if r:
            pts.append((lon, lat, Ch.CAT["blue"], f"{name}", "left"))
    tmap = Ch.taiwan_map(170, 215, pts)
    rows = [_th(("城市", "PM2.5", "等級", "未來 7 日 高/低溫", "7 日雨量"), s)]
    for name, _, _ in TW_CITIES:
        a, w = air.get(name), wx.get(name)
        if a:
            label, st = pm_band(a[-1][1])
        fut = None
        if w and w.get("time"):
            i0 = next((i for i, t in enumerate(w["time"]) if t >= data["date"]), 0)
            hi = [v for v in w["temperature_2m_max"][i0:] if v is not None]
            lo = [v for v in w["temperature_2m_min"][i0:] if v is not None]
            rain = sum(v for v in w["precipitation_sum"][i0:] if v is not None)
            fut = (max(hi) if hi else None, min(lo) if lo else None, rain)
        rows.append([_P(f"<b>{name}</b>", s["cell_c"]), _P(f"{a[-1][1]:.0f}" if a else "待補", s["cell_c"]),
                     _P(_chip(st, label) if a else "—", s["cell_c"]),
                     _P(f"{fut[0]:.0f}° / {fut[1]:.0f}°" if fut and fut[0] is not None else "待補", s["cell_c"]),
                     _P(f"{fut[2]:.0f} mm" if fut else "待補", s["cell_c"])])
    rrows = [_th(("河川", "今日 m³/s", "7 日峰值", "警戒 P99", "狀態"), s)]
    for name, _, _ in TW_RIVERS:
        r = rv.get(name)
        if not r:
            rrows.append([_P(name, s["cell_c"])] + [_P("待補", s["cell_c"])] * 4)
            continue
        rrows.append([_P(f"<b>{name}</b>", s["cell_c"]), _P(f"{r['today']:,.0f}", s["cell_c"]),
                      _P(f"{r['peak7']:,.0f}", s["cell_c"]), _P(f"{r['p99']:,.0f}", s["cell_c"]),
                      _P(_chip(r["status"], {"normal": "正常", "high": "偏高", "extreme": "洪水警戒"}[r["status"]]),
                         s["cell_c"])])
    tw_ = W - 180
    right = Table([[_table(rows, [46, 42, 92, 90, tw_ - 270], s)], [Spacer(1, 6)],
                   [_table(rrows, [52, 64, 64, 64, tw_ - 244], s, bg=Ch.CAT["blue"])],
                   [_P("PM2.5 等級依環境部 AQI 分段（≤15.4 良好、≤35.4 普通、≤54.4 對敏感族群不健康）；"
                       "河川警戒線＝該格點近 3 年日流量第 99 百分位（GloFAS）。", s["note"])]],
                  colWidths=[tw_])
    right.setStyle(TableStyle([("LEFTPADDING", (0, 0), (-1, -1), 0)]))
    story.append(_side(tmap, right, widths=[180, tw_]))
    if rv:
        story.append(Spacer(1, 6))
        cells = []
        for name, _, _ in TW_RIVERS:
            r = rv.get(name)
            if not r:
                cells.append(Ch.no_data(W / 4 - 4, 110))
                continue
            sr = r["series"]
            today_i = max(i for i, (t_, _) in enumerate(sr) if t_ <= data["date"])
            cells.append(Ch.ts_panel(W / 4 - 4, 110, len(sr), lines=[("", [v for _, v in sr], Ch.CAT["blue"], 1.2)],
                                     refs=[(r["p90"], "P90")], vmarks=[(today_i, "今天")], zero=True,
                                     title=f"{name}流量", unit="m³/s", fmt="{:,.0f}"))
        story.append(_side(*cells))
        story.append(_P("近 30 日＋未來 7 日預報（紫線＝今天）；虛線＝近 3 年第 90 百分位（偏高門檻）。", s["note"]))
    cl = data.get("tw_climate")
    if cl and cl.get("annual"):
        yrs = [y for y, _ in cl["annual"]]
        story.append(Spacer(1, 6))
        story.append(Ch.stripes([v for _, v in cl["annual"]], {i: str(y) for i, y in enumerate(yrs) if y % 10 == 0},
                                W, 58, title=f"台灣暖化條紋：{cl['point']} {yrs[0]}–{yrs[-1]} 年均溫"
                                              f"（ERA5；{yrs[-1]} 年較 1991–2020 {cl['annual_anom_last']:+.2f}°C）"))

        def pct_label(p):
            if p is None:
                return "待補"
            return f"{p}%（{'明顯偏乾' if p < 50 else '偏乾' if p < 80 else '正常' if p <= 120 else '偏濕'}）"
        story.append(_P(
            f"截至 {cl['as_of']}：近 30 日雨量 {cl['precip_30']} mm＝常年 {pct_label(cl['precip_pct_30'])}；"
            f"近 90 日 {cl['precip_90']} mm＝常年 {pct_label(cl['precip_pct_90'])}；"
            f"近 30 日氣溫較常年 {cl['temp_anom_30']:+.2f}°C。最暖三年："
            + "、".join(f"{y}（{v:.2f}°C）" for y, v in cl["warmest"]) + "。", s["note"]))


# ---- P7 -------------------------------------------------------------------------------------
def _flow_diagram(width, height=120):
    d = Drawing(width, height)
    boxes = [("世界狀態向量", "12 項指標＋事件\n（每日觀測）"), ("轉折偵測", "斷點・折返點\n轉捩點／早期警訊"),
             ("Gymnasium 回測", "歷史逐月重播\n偵測器計分"), ("今日報告", "比昨天多了什麼\n＋可信度")]
    bw, gap = (width - 3 * 26) / 4, 26
    for i, (t, sub) in enumerate(boxes):
        x = i * (bw + gap)
        d.add(Rect(x, 30, bw, 70, rx=6, ry=6, fillColor=T.BG_CARD, strokeColor=ACCENT, strokeWidth=1))
        d.add(String(x + bw / 2, 80, t, fontName=FONT_CJK, fontSize=9, fillColor=T.NAVY, textAnchor="middle"))
        for j, line in enumerate(sub.split("\n")):
            d.add(String(x + bw / 2, 60 - j * 11, line, fontName=FONT_CJK, fontSize=7, fillColor=T.TEXT_SUB,
                         textAnchor="middle"))
        if i < 3:
            ax = x + bw + 4
            d.add(Line(ax, 65, ax + gap - 8, 65, strokeColor=ACCENT, strokeWidth=1.2))
            d.add(Polygon([ax + gap - 8, 69, ax + gap - 3, 65, ax + gap - 8, 61], fillColor=ACCENT, strokeColor=None))
    d.add(String(width / 2, 10, "Gymnasium 的觀念：觀測（observation）→ 決策（action：是否宣告轉折）→ 回饋（reward：早且準）",
                 fontName=FONT_CJK, fontSize=7.2, fillColor=T.TEXT_SUB, textAnchor="middle"))
    return d


def _page_method(story, data, date_str, s):
    _header(story, "訊號軌跡・方法論・資料來源", "近兩週的世界狀態變化，以及這份報告怎麼觀測、偵測、回測",
            date_str, s)
    tr = data.get("trajectory") or []
    if len(tr) >= 2:
        story.append(_P("<b>【近兩週訊號軌跡】</b>每日快照逐日對照——看趨勢是否延續，而不只看今天", s["h2"]))
        rows = [_th(("日期", "全球氣溫", "ONI・ENSO", "北極海冰", "南極海冰", "紅/橙警報", "M6+ 地震",
                     "河川偏高", "偵測器訊號"), s)]
        for r in tr:
            rows.append([_P(r["date"][5:], s["cell_c"]),
                         _P(f"{r['temp']:.2f}°C" if r["temp"] is not None else "—", s["cell_c"]),
                         _P((f"{r['oni']:+.2f} " if r["oni"] is not None else "") + (r["phase"] or "—"), s["cell_c"]),
                         _P(f"{r['ice_n']:.2f}" if r["ice_n"] is not None else "—", s["cell_c"]),
                         _P(f"{r['ice_s']:.2f}" if r["ice_s"] is not None else "—", s["cell_c"]),
                         _P(f"{r['red']}/{r['orange']}", s["cell_c"]), _P(str(r["quakes6"]), s["cell_c"]),
                         _P(str(r["rivers_alert"]), s["cell_c"]), _P(str(r["alarms"]), s["cell_c"])])
        story.append(_table(rows, [40, 60, 92, 58, 58, 58, 54, 54, W - 474], s))
        story.append(_P("海冰單位：百萬 km²。一列＝一天的快照；同一欄連續數日同向變化，比單日數值更有參考意義。", s["note"]))
        story.append(Spacer(1, 6))
    story.append(_flow_diagram(W))
    story.append(Spacer(1, 6))
    rows = [_th(("面向", "資料（全部免金鑰）", "頻率／歷史"), s)]
    for a, b, c in [
        ("大氣", "Copernicus ERA5 全球地表氣溫（Climate Pulse）", "每日・1940 起"),
        ("溫室氣體", "NOAA GML：Mauna Loa CO2 日值、全球 CH4 月均", "每日・1974 起／每月"),
        ("海洋", "NOAA OISST 海溫距平網格（ERDDAP 伺服器端取 2.5°）；NOAA CPC ONI、Niño 3.4；Coral Reef Watch",
         "每日（延遲約 2 日）／每月"),
        ("冰凍圈", "NSIDC Sea Ice Index v4 南北極海冰面積", "每日・1978 起"),
        ("大氣環流／太空", "NOAA CPC 北極振盪 AO；NOAA SWPC 地磁 Kp", "每月／每 3 小時"),
        ("地圈與災害", "USGS 地震、GDACS 災害警報、NASA EONET、Smithsonian 火山週報", "即時～每週"),
        ("人類的回應", "Our World in Data：再生能源占比、CO2 排放", "每年"),
        ("台灣在地", "Open-Meteo：天氣、空氣品質、GloFAS 河川流量（近 3 年＋7 日預報）；ERA5 歷史（台北 1940 起）",
         "每小時～每日"),
    ]:
        rows.append([_P(f"<b>{a}</b>", s["cell"]), _P(b, s["cell"]), _P(c, s["cell"])])
    story.append(_table(rows, [80, W - 200, 120], s))
    story.append(Spacer(1, 6))
    rows = [_th(("方法", "做法"), s)]
    for a, b in [
        ("異常", "與 1991–2020 同日（或同月）平均比較，以標準差倍數 z 表示；|z|≥1 偏離、≥2 極端。"),
        ("斷點", "先去除線性趨勢（暖化本身不算斷點），再以二元分割找平均值跳階；最小區段 24 個月、懲罰 3·σ²·ln n。"),
        ("折返點", "平滑序列的最近一次確認峰／谷（離開極值超過門檻才算數）。"),
        ("轉捩點", "門檻穿越（1.5°C 365 日均、ENSO ±0.5）；早期警訊＝滾動變異與 lag-1 自相關的 Kendall τ 趨勢（研究級，只當觀察）。"),
        ("回測", "gymnasium.Env 逐月重播：在真正轉折後容許期內宣告得 1 分＋提早加分，誤報 −0.5；與隨機基準比較。"),
        ("比昨天", "每日保存快照（新警報、M6+ 地震、火山、狀態與偵測器訊號），與前一日比對。"),
    ]:
        rows.append([_P(f"<b>{a}</b>", s["cell"]), _P(b, s["cell"])])
    story.append(_table(rows, [60, W - 60], s, bg=T.INK))
    story.append(Spacer(1, 6))
    story.append(_P(f"本次執行：{data.get('sources_ok_n', 0)}/{data.get('sources_total', 0)} 個來源成功"
                    + (f"；缺漏：{'、'.join(data.get('sources_missing'))}（相關圖表標示待補）" if data.get("sources_missing") else "")
                    + "。海溫熱力圖經 NOAA ERDDAP 在伺服器端降為 2.5° 網格以 CSV 取得（約 470 KB），無需金鑰與 NetCDF；"
                      "陸地氣溫月網格（GISTEMP）評估可行，暫未納入。"
                    "資料配色經色盲可辨識度驗證；燈號一律附圖示與文字。", s["note"]))


def generate_pdf(filename, data, date_str):
    s = _styles()
    story = []
    for page in (_page_pulse, _page_events, _page_atmos, _page_ocean, _page_turns, _page_human, _page_method):
        page(story, data, date_str, s)
    doc = new_doc(filename, title="Innovation Intelligence 全球生態脈動與轉折報告",
                  subject="Earth-system pulse, turning points and human response")
    doc.build(story, onFirstPage=footer_factory(DISCLAIMER, _PAGE_TOTAL),
              onLaterPages=footer_factory(DISCLAIMER, _PAGE_TOTAL))
    return filename
