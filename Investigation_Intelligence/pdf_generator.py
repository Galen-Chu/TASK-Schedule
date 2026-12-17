#!/usr/bin/env python3
"""Investigation Intelligence — 台股技術趨勢日報 PDF (7-page A4).

  P1 結論總覽    今日買進評估・六項多空投票・趨勢×KD 矩陣・類股多空分布
  P2 大盤技術面  收盤+MA20/60/120・成交金額+均量・MACD・KD 四圖
  P3 電子科技    類股技術表＋20 日漲跌圖
  P4 傳產原物料  同上
  P5 製造消費＋金融營建航運
  P6 產業強弱與輪動  相對大盤強弱排行・趨勢轉換・資金集中度
  P7 方法論      參數與門檻・模型自我回測・龍頭股對照・資料來源

Charts are drawn with plain ReportLab shapes (not the chart widgets) so the
price / volume / MACD / KD panels share one x-geometry and line up session
by session. Price changes are shown as ▲▼ in ink (no red/green): the ● lights
keep the system-wide meaning 綠=偏多 / 黃=觀望 / 紅=偏空, and Taiwan's
紅漲綠跌 price colouring would contradict them on the same row.
"""
import os
import sys

_REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if _REPO_ROOT not in sys.path:
    sys.path.insert(0, _REPO_ROOT)

from reportlab.graphics.shapes import Drawing, Line, PolyLine, Rect, String
from reportlab.lib import colors
from reportlab.lib.styles import ParagraphStyle
from reportlab.platypus import PageBreak, Paragraph, Spacer, Table, TableStyle

from core import design_tokens as T
from core.data.twse_history import SECTOR_GROUPS
from core.fonts import FONT_CJK
from core.pdf_engine import en, footer_factory, make_title_row, new_doc, standard_styles
from Investigation_Intelligence import indicators as I

ACCENT = T.CORAL                       # 台股 — 活力橘紅（與 Financial 台股頁同色）
GROUP_COLORS = {"電子科技": T.TEAL, "傳產原物料": T.AMBER,
                "製造與內需消費": T.SAGE, "金融・營建・航運": T.INK}
DISCLAIMER = "本報告為自動化技術指標監控，指標具落後性，僅供研究參考，不構成任何投資建議。"
_PAGE_TOTAL = 7

_LIGHT = {"buy": T.SIGNAL_BUY, "hold": T.SIGNAL_HOLD, "sell": T.SIGNAL_SELL,
          "neutral": T.TEXT_MUTED}
_LIGHT_TINT = {"buy": T.SIGNAL_BUY_TINT, "hold": T.SIGNAL_HOLD_TINT,
               "sell": T.SIGNAL_SELL_TINT, "neutral": colors.HexColor("#F3F4F6")}
_TREND_LIGHT = {"bull": "buy", "range": "hold", "bear": "sell"}


def _hex(c):
    return "#" + c.hexval()[2:]


def _dot(light):
    return f'<font color="{_hex(_LIGHT[light])}"><b>●</b></font>'


def _arrow(v, unit="%", nd=2):
    if v is None:
        return "—"
    if abs(v) < 10 ** -nd / 2:
        return f"0{unit}"
    return f"{'▲' if v > 0 else '▼'}{abs(v):.{nd}f}{unit}"


def _fmt(v, f="{:,.2f}", dash="待補"):
    return dash if v is None else f.format(v)


def _trend_cell(trend, prev=None):
    if trend is None:
        return f"{_dot('neutral')} 待補"
    light = _TREND_LIGHT[trend["key"]]
    turn = ""
    if prev is not None and prev["key"] != trend["key"]:
        turn = f"<br/>{'↑' if trend['total'] > prev['total'] else '↓'}轉{trend['label']}"
    return f"{_dot(light)} <b>{trend['label']}</b> {trend['total']:+d}{turn}"


def _styles():
    s = standard_styles()
    s["cell"] = ParagraphStyle("cell", fontName=FONT_CJK, fontSize=7.4, leading=9.6,
                               textColor=T.TEXT_BODY)
    s["cell_c"] = ParagraphStyle("cell_c", parent=s["cell"], alignment=1)
    s["th_s"] = ParagraphStyle("th_s", fontName=FONT_CJK, fontSize=7.6, leading=9.8,
                               textColor=T.WHITE, alignment=1)
    s["note"] = ParagraphStyle("note", fontName=FONT_CJK, fontSize=7.4, leading=10.5,
                               textColor=T.TEXT_SUB)
    s["kpi_v"] = ParagraphStyle("kpi_v", fontName=FONT_CJK, fontSize=15, leading=18,
                                textColor=T.NAVY)
    s["kpi_t"] = ParagraphStyle("kpi_t", fontName=FONT_CJK, fontSize=7.8, leading=10,
                                textColor=T.TEXT_SUB)
    s["hero"] = ParagraphStyle("hero", fontName=FONT_CJK, fontSize=14, leading=19,
                               textColor=T.NAVY)
    return s


def _grid_table(rows, widths, header_bg, s, zebra=True, extra=None):
    t = Table(rows, colWidths=widths, repeatRows=1)
    style = [
        ("BACKGROUND", (0, 0), (-1, 0), header_bg),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("GRID", (0, 0), (-1, -1), 0.4, T.BORDER),
        ("BACKGROUND", (0, 1), (-1, -1), T.BG_CARD),
        ("LEFTPADDING", (0, 0), (-1, -1), 3), ("RIGHTPADDING", (0, 0), (-1, -1), 3),
        ("TOPPADDING", (0, 0), (-1, -1), 2.5), ("BOTTOMPADDING", (0, 0), (-1, -1), 2.5),
    ]
    if zebra:
        for r in range(2, len(rows), 2):
            style.append(("BACKGROUND", (0, r), (-1, r), colors.white))
    t.setStyle(TableStyle(style + (extra or [])))
    return t


def _P(text, st):
    return Paragraph(en(text), st)


# ---- shape-drawn charts ----------------------------------------------------------
def _nice_ticks(lo, hi, n=4):
    import math
    if hi <= lo:
        hi = lo + 1
    raw = (hi - lo) / n
    mag = 10 ** math.floor(math.log10(raw))
    step = next(m * mag for m in (1, 2, 2.5, 5, 10) if m * mag >= raw)
    start = math.floor(lo / step) * step
    ticks, v = [], start
    while v < hi + step * 0.999:
        ticks.append(round(v, 10))
        v += step
    return ticks


def _ts_panel(n, lines=(), bars=None, height=120, title="", fmt="{:,.0f}",
              refs=(), x_labels=None, include_zero=False):
    """Time-series panel. ``lines`` = [(name, values, color, width)],
    ``bars`` = (name, values, pos_color, neg_color), ``refs`` = [(value, label)]."""
    W = T.PRINTABLE_WIDTH
    d = Drawing(W, height)
    left, right, bottom, top = 46, 6, 14, 16
    pw, ph = W - left - right, height - bottom - top
    vals = [v for _, vs, _, _ in lines for v in vs if v is not None]
    if bars:
        vals += [v for v in bars[1] if v is not None]
    vals += [r[0] for r in refs]
    if include_zero:
        vals.append(0)
    if not vals:
        d.add(String(W / 2, height / 2, "數據待補", fontName=FONT_CJK, fontSize=8,
                     fillColor=T.TEXT_MUTED, textAnchor="middle"))
        return d
    lo, hi = min(vals), max(vals)
    pad = (hi - lo) * 0.06 or abs(hi) * 0.02 or 1
    # a non-negative series (turnover) never gets a negative axis
    ticks = _nice_ticks(lo - pad if lo < 0 else max(0, lo - pad), hi + pad)
    y0v, y1v = ticks[0], ticks[-1]

    def X(i):
        return left + (i + 0.5) * pw / n

    def Y(v):
        return bottom + (v - y0v) / (y1v - y0v) * ph

    for tv in ticks:
        d.add(Line(left, Y(tv), left + pw, Y(tv), strokeColor=T.BORDER, strokeWidth=0.4))
        d.add(String(left - 3, Y(tv) - 2.5, fmt.format(tv), fontName=FONT_CJK, fontSize=6.3,
                     fillColor=T.TEXT_MUTED, textAnchor="end"))
    for i, lab in (x_labels or {}).items():
        d.add(String(X(i), 3, lab, fontName=FONT_CJK, fontSize=6.3,
                     fillColor=T.TEXT_MUTED, textAnchor="middle"))
    for rv, rl in refs:
        d.add(Line(left, Y(rv), left + pw, Y(rv), strokeColor=T.TEXT_MUTED,
                   strokeWidth=0.6, strokeDashArray=[2, 2]))
        d.add(String(left + pw - 2, Y(rv) + 1.5, rl, fontName=FONT_CJK, fontSize=6,
                     fillColor=T.TEXT_MUTED, textAnchor="end"))
    if bars:
        _, bv, pos_c, neg_c = bars
        bw = pw / n * 0.72
        base = Y(max(y0v, min(0, y1v)))
        for i, v in enumerate(bv):
            if v is None:
                continue
            y = Y(v)
            d.add(Rect(X(i) - bw / 2, min(base, y), bw, abs(y - base) or 0.3,
                       fillColor=pos_c if v >= 0 else neg_c, strokeColor=None))
    for _, vs, color, width in lines:
        seg = []
        for i, v in enumerate(list(vs) + [None]):
            if v is None:
                if len(seg) >= 4:
                    d.add(PolyLine(seg, strokeColor=color, strokeWidth=width))
                seg = []
            else:
                seg += [X(i), Y(v)]
    # title + legend
    d.add(String(left, height - 10, title, fontName=FONT_CJK, fontSize=8,
                 fillColor=T.NAVY))
    lx = left + 8 + len(title) * 8.3
    legend = [(nm, c) for nm, _, c, _ in lines] + ([(bars[0], bars[2])] if bars else [])
    for nm, c in legend:
        d.add(Line(lx, height - 7.5, lx + 10, height - 7.5, strokeColor=c, strokeWidth=2))
        d.add(String(lx + 13, height - 10, nm, fontName=FONT_CJK, fontSize=6.8,
                     fillColor=T.TEXT_SUB))
        lx += 22 + len(nm) * 5.2
    return d


def _hbar_panel(labels, values, ref=None, ref_label="", unit="%", row_h=11.5,
                title=""):
    """Horizontal bars (sorted by caller); ``ref`` draws a dashed vertical line."""
    W = T.PRINTABLE_WIDTH
    n = max(1, len(labels))
    top, bottom, left, right = 16, 8, 78, 40
    gutter = 34 if any(v is not None and v < 0 for v in values) else 0   # room for "-6.1%"
    height = top + bottom + n * row_h
    d = Drawing(W, height)
    pw = W - left - right - gutter
    vals = [v for v in values if v is not None] + [0] + ([ref] if ref is not None else [])
    lo, hi = min(vals), max(vals)
    span = (hi - lo) or 1
    lo, hi = lo - span * 0.04, hi + span * 0.04

    def X(v):
        return left + gutter + (v - lo) / (hi - lo) * pw

    d.add(String(left, height - 10, title, fontName=FONT_CJK, fontSize=8, fillColor=T.NAVY))
    x0 = X(0)
    d.add(Line(x0, bottom, x0, height - top + 2, strokeColor=T.TEXT_MUTED, strokeWidth=0.5))
    for r, (lab, v) in enumerate(zip(labels, values)):
        yc = height - top - (r + 0.5) * row_h
        d.add(String(left - 4, yc - 2.6, lab, fontName=FONT_CJK, fontSize=7,
                     fillColor=T.TEXT_BODY, textAnchor="end"))
        if v is None:
            d.add(String(x0 + 3, yc - 2.6, "待補", fontName=FONT_CJK, fontSize=6.5,
                         fillColor=T.TEXT_MUTED))
            continue
        x1 = X(v)
        d.add(Rect(min(x0, x1), yc - row_h * 0.34, abs(x1 - x0) or 0.4, row_h * 0.68,
                   fillColor=T.TEAL if v >= 0 else T.CORAL, strokeColor=None))
        tx = max(x0, x1) + 3 if v >= 0 else min(x0, x1) - 3
        d.add(String(tx, yc - 2.6, f"{v:+.1f}{unit}", fontName=FONT_CJK, fontSize=6.5,
                     fillColor=T.TEXT_SUB, textAnchor="start" if v >= 0 else "end"))
    if ref is not None:
        xr = X(ref)
        d.add(Line(xr, bottom, xr, height - top + 2, strokeColor=T.NAVY, strokeWidth=0.8,
                   strokeDashArray=[3, 2]))
        d.add(String(xr + 2, bottom - 7, ref_label, fontName=FONT_CJK, fontSize=6.3,
                     fillColor=T.NAVY))
    return d


def _track_panel(history, breadth, width=None, height=118):
    """近 60 日：大盤判定色帶（上）＋多頭／空頭類股家數（下），共用同一條時間軸."""
    W = width or T.PRINTABLE_WIDTH
    n = max(len(history), len(breadth))
    if n < 2:
        return Drawing(W, 10)
    d = Drawing(W, height)
    left, right, bottom = 46, 40, 14
    pw = W - left - right
    strip_y, strip_h = height - 30, 12
    bw = pw / n

    def X(i):
        return left + (i + 0.5) * bw
    d.add(String(left, height - 10, "大盤判定色帶（每日）", fontName=FONT_CJK, fontSize=7.6, fillColor=T.NAVY))
    off = n - len(history)
    for i, h in enumerate(history):
        col = _LIGHT[_TREND_LIGHT[h["key"]]] if h["key"] else T.TEXT_MUTED
        d.add(Rect(left + (i + off) * bw, strip_y, bw + 0.2, strip_h, fillColor=col, strokeColor=None))
    ph = strip_y - 18 - bottom
    top_v = 32

    def Y(v):
        return bottom + v / top_v * ph
    for tv in (0, 8, 16, 24, 32):
        d.add(Line(left, Y(tv), left + pw, Y(tv), strokeColor=T.BORDER, strokeWidth=0.4))
        d.add(String(left - 3, Y(tv) - 2.5, str(tv), fontName=FONT_CJK, fontSize=6.3,
                     fillColor=T.TEXT_MUTED, textAnchor="end"))
    off = n - len(breadth)
    for key, col, lab in (("bull", _LIGHT["buy"], "多頭類股數"), ("bear", _LIGHT["sell"], "空頭類股數")):
        pts = [c for i, b in enumerate(breadth) for c in (X(i + off), Y(b[key]))]
        if len(pts) >= 4:
            d.add(PolyLine(pts, strokeColor=col, strokeWidth=1.5))
            d.add(String(left + pw + 3, pts[-1] - 2.5, f"{lab} {breadth[-1][key]}", fontName=FONT_CJK,
                         fontSize=6.5, fillColor=T.TEXT_BODY))
    d.add(String(left, strip_y - 12, "32 類股中多頭／空頭家數（廣度通常比大盤先轉向）", fontName=FONT_CJK,
                 fontSize=7.2, fillColor=T.NAVY))
    dates = [h["date"] for h in history] or [b["date"] for b in breadth]
    for i in (0, n // 2, n - 1):
        if i < len(dates) and dates[i]:
            d.add(String(X(i + (n - len(dates))), 2, dates[i][5:], fontName=FONT_CJK, fontSize=6.3,
                         fillColor=T.TEXT_MUTED, textAnchor="middle"))
    return d


def _trend_strips(secs, dates, width=None, row_h=9, title=""):
    """各類股近 60 日趨勢色帶（列＝類股，與上表同序；色＝多頭／盤整／空頭）."""
    W = width or T.PRINTABLE_WIDTH
    rows = [x for x in secs if x.get("trend_hist")]
    if not rows:
        return Drawing(W, 4)
    n = max(len(x["trend_hist"]) for x in rows)
    top, bottom, left, right = 16, 12, 78, 46
    H = top + bottom + len(rows) * row_h
    d = Drawing(W, H)
    cw = (W - left - right) / n
    d.add(String(left, H - 10, title, fontName=FONT_CJK, fontSize=7.6, fillColor=T.NAVY))
    d.add(String(W - 2, H - 10, "● 綠＝多頭・黃＝盤整・紅＝空頭", fontName=FONT_CJK, fontSize=6.5,
                 fillColor=T.TEXT_MUTED, textAnchor="end"))
    for r, x in enumerate(rows):
        y = H - top - (r + 1) * row_h
        d.add(String(left - 4, y + row_h * 0.25, x["name"], fontName=FONT_CJK, fontSize=6.8,
                     fillColor=T.TEXT_BODY, textAnchor="end"))
        hist = x["trend_hist"]
        off = n - len(hist)
        for c_, k in enumerate(hist):
            col = _LIGHT[_TREND_LIGHT[k]] if k else T.BORDER
            d.add(Rect(left + (c_ + off) * cw, y + 0.5, cw + 0.15, row_h - 1, fillColor=col, strokeColor=None))
        if hist and hist[-1]:
            d.add(String(left + n * cw + 3, y + row_h * 0.25, I.TREND_LABELS[hist[-1]], fontName=FONT_CJK,
                         fontSize=6.5, fillColor=T.TEXT_SUB))
    ds = dates[-n:] if dates else []
    for c_ in (0, n // 2, n - 1):
        if c_ < len(ds):
            d.add(String(left + (c_ + 0.5) * cw, 2, ds[c_][5:], fontName=FONT_CJK, fontSize=6.3,
                         fillColor=T.TEXT_MUTED, textAnchor="middle"))
    return d


def _rotation_heat(secs, dates, width=None, row_h=9, title=""):
    """類股輪動熱力格：列＝類股（依最新相對強弱排序），欄＝近 20 個交易日；
    格值＝自 20 日前起算的累積報酬 − 加權指數同期報酬（百分點）。"""
    W = width or T.PRINTABLE_WIDTH
    rows = [x for x in secs if x.get("rotation")]
    if not rows:
        return _P("輪動熱力格待補（類股歷史不足 20 日）。", _styles()["note"])
    rows.sort(key=lambda x: -(x["rotation"][-1] or -99))
    ncol = max(len(x["rotation"]) for x in rows)
    top, bottom, left, right = 16, 12, 78, 46
    H = top + bottom + len(rows) * row_h
    d = Drawing(W, H)
    cw = (W - left - right) / ncol
    vals = [abs(v) for x in rows for v in x["rotation"] if v is not None]
    lim = max(3.0, min(12.0, sorted(vals)[int(len(vals) * 0.95)] if vals else 3.0))
    pos, neg, mid = T.TEAL.rgb(), T.CORAL.rgb(), (0.90, 0.90, 0.89)

    def col(v):
        k = max(-1.0, min(1.0, v / lim))
        tgt = pos if k >= 0 else neg
        return colors.Color(*[m + (t - m) * abs(k) for m, t in zip(mid, tgt)])
    d.add(String(left, H - 10, title, fontName=FONT_CJK, fontSize=7.6, fillColor=T.NAVY))
    for r, x in enumerate(rows):
        y = H - top - (r + 1) * row_h
        d.add(String(left - 4, y + row_h * 0.25, x["name"], fontName=FONT_CJK, fontSize=6.8,
                     fillColor=T.TEXT_BODY, textAnchor="end"))
        for c_, v in enumerate(x["rotation"]):
            if v is None:
                continue
            d.add(Rect(left + c_ * cw, y + 0.5, cw - 0.6, row_h - 1, fillColor=col(v), strokeColor=None))
        last = x["rotation"][-1]
        if last is not None:
            d.add(String(left + ncol * cw + 3, y + row_h * 0.25, f"{last:+.1f}pp", fontName=FONT_CJK,
                         fontSize=6.5, fillColor=T.TEXT_SUB))
    for c_ in (0, ncol // 2, ncol - 1):
        if c_ < len(dates):
            d.add(String(left + (c_ + 0.5) * cw, 2, dates[c_][5:], fontName=FONT_CJK, fontSize=6.3,
                         fillColor=T.TEXT_MUTED, textAnchor="middle"))
    d.add(String(W - 2, H - 10, f"青＝強於大盤・橙＝弱於大盤（色階 ±{lim:.0f}pp）", fontName=FONT_CJK,
                 fontSize=6.5, fillColor=T.TEXT_MUTED, textAnchor="end"))
    return d


# ---- page builders ------------------------------------------------------------------
def _header(story, title, sub, date_str, s, eyebrow=None, sample=False):
    if sample:
        sub = "【樣本資料・非即時行情】" + sub
    story.extend(make_title_row(title, sub, date_str, ACCENT, s, eyebrow_text=eyebrow))


def _kpi_row(cards, s):
    cells = []
    for title, value, foot in cards:
        cells.append([_P(title, s["kpi_t"]), _P(value, s["kpi_v"]), _P(foot, s["kpi_t"])])
    w = T.PRINTABLE_WIDTH / len(cards)
    inner = [Table([[p] for p in c], colWidths=[w - 8]) for c in cells]
    for t in inner:
        t.setStyle(TableStyle([("LEFTPADDING", (0, 0), (-1, -1), 0),
                               ("TOPPADDING", (0, 0), (-1, -1), 1),
                               ("BOTTOMPADDING", (0, 0), (-1, -1), 1)]))
    row = Table([inner], colWidths=[w] * len(cards))
    row.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, -1), T.BG_CARD),
        ("BOX", (0, 0), (-1, -1), 0.5, T.BORDER),
        ("LINEBEFORE", (1, 0), (-1, 0), 0.5, T.BORDER),
        ("LEFTPADDING", (0, 0), (-1, -1), 7), ("TOPPADDING", (0, 0), (-1, -1), 6),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 6), ("VALIGN", (0, 0), (-1, -1), "TOP"),
    ]))
    return row


_VOTE_ROWS = [
    ("price_ma20", "收盤 vs 月線 MA20", "收盤 > MA20 → +1"),
    ("ma20_ma60", "月線 vs 季線", "MA20 > MA60 → +1"),
    ("ma60_slope", "季線 MA60 斜率", f"MA60 高於 {I.MA_SLOPE_LAG} 日前 → +1"),
    ("macd_zero", "MACD DIF 零軸", "DIF > 0 → +1"),
    ("macd_osc", "MACD 柱狀體 OSC", "OSC > 0 → +1"),
    ("volume", "量價配合", f"5/20 日均量比 ≥ {I.VOL_CONFIRM:.1f} 時依 5 日漲跌給 ±1，量縮 0"),
]


def _vote_values(m):
    now = m["now"]
    t = m["trend"] or {}
    vr = t.get("vol_ratio_5_20")
    return {
        "price_ma20": f"{_fmt(now.get('close'))} vs {_fmt(now.get('ma20'))}",
        "ma20_ma60": f"{_fmt(now.get('ma20'))} vs {_fmt(now.get('ma60'))}",
        "ma60_slope": f"MA60 {_fmt(now.get('ma60'))}",
        "macd_zero": f"DIF {_fmt(now.get('dif'))}",
        "macd_osc": f"OSC {_fmt(now.get('osc'))}",
        "volume": (f"5 日 {_arrow(now.get('ret5'))}・量比 {vr:.2f}x" if vr is not None else "待補"),
    }


def _page_overview(story, data, date_str, s):
    m = data.get("market")
    sample = data.get("_sample")
    _header(story, "台股技術趨勢日報",
            f"資料截至 {data.get('as_of') or '—'} 收盤｜加權指數 OHLC・成交金額・32 產業類股指數（TWSE）・類股龍頭 KD（Yahoo）",
            date_str, s, eyebrow="Investigation Intelligence", sample=sample)
    if not m:
        story.append(_P("大盤歷史資料不足（需 ≥ 65 個交易日），本日無法判定。", s["body"]))
        return
    now, trend, timing = m["now"], m["trend"], m["timing"]
    light, headline = m["entry"]

    # hero verdict
    reason = (f"加權指數 {_fmt(now.get('close'))}（{_arrow(now.get('chg_pct'))}）"
              f"趨勢判定 <b>{trend['label'] if trend else '待補'}</b>"
              f"（六項投票 {trend['total']:+d}/6）" if trend else "趨勢待補")
    if timing:
        reason += (f"，KD {timing['k']:.0f}/{timing['d']:.0f} 位於<b>{timing['zone_label']}</b>"
                   + ("・黃金交叉" if timing["cross"] == "golden" else
                      "・死亡交叉" if timing["cross"] == "dead" else ""))
    hero = Table([[_P(f"{_dot(light)} <b>今日台股評估：{headline}</b>", s["hero"])],
                  [_P(reason + "。", s["body"])]], colWidths=[T.PRINTABLE_WIDTH])
    hero.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, -1), _LIGHT_TINT[light]),
        ("LINEBEFORE", (0, 0), (0, -1), 4, _LIGHT[light]),
        ("LEFTPADDING", (0, 0), (-1, -1), 10), ("TOPPADDING", (0, 0), (-1, -1), 5),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
    ]))
    story += [hero, Spacer(1, 8)]

    prev = m.get("trend_prev")
    story.append(_kpi_row([
        ("加權指數（收盤）", _fmt(now.get("close")),
         f"{_arrow(now.get('chg_pct'))}・5 日 {_arrow(now.get('ret5'))}・20 日 {_arrow(now.get('ret20'))}"),
        ("多空趨勢（六項投票）",
         f"{trend['label']} {trend['total']:+d}" if trend else "待補",
         f"昨日 {prev['label']} {prev['total']:+d}" if prev else "昨日 待補"),
        ("KD(9,3,3)", f"{timing['k']:.0f} / {timing['d']:.0f}" if timing else "待補",
         f"{timing['zone_label']}區（<{I.KD_LOW} 低檔・>{I.KD_HIGH} 高檔）" if timing else "—"),
        ("成交金額", f"{_fmt(now.get('turnover'), '{:,.0f}')} 億",
         f"量比 {_fmt(now.get('vol_ratio'), '{:.2f}x')}（vs 20 日均量 {_fmt(now.get('turnover_ma20'), '{:,.0f}')} 億）"),
    ], s))
    story.append(Spacer(1, 4))

    # six votes
    story.append(_P("<b>【多空判定】六項技術投票</b>", s["h1"]))
    vals = _vote_values(m)
    votes = (trend or {}).get("votes", {})
    rows = [[_P("<b>判定項目</b>", s["th_s"]), _P("<b>今日數值</b>", s["th_s"]),
             _P("<b>計分規則</b>", s["th_s"]), _P("<b>投票</b>", s["th_s"])]]
    for key, name, rule in _VOTE_ROWS:
        v = votes.get(key)
        lt = "buy" if v == 1 else "sell" if v == -1 else "hold"
        rows.append([_P(name, s["cell"]), _P(vals[key], s["cell"]), _P(rule, s["cell"]),
                     _P(f"{_dot(lt)} {v:+d}" if v is not None else "待補", s["cell_c"])])
    rows.append([_P("<b>合計</b>", s["cell"]),
                 _P(f"<b>{trend['total']:+d} → {trend['label']}</b>" if trend else "待補", s["cell"]),
                 _P(f"≥ {I.TREND_BULL:+d} 多頭・≤ {I.TREND_BEAR:+d} 空頭・其餘盤整", s["cell"]),
                 _P("", s["cell"])])
    story.append(_grid_table(rows, [110, 150, 222, 65.27], ACCENT, s))
    story.append(Spacer(1, 4))

    # trend × timing matrix
    story.append(_P("<b>【買進評估】趨勢 × KD 時機矩陣</b>（框線＝今日位置）", s["h1"]))
    head = [_P("<b>趨勢＼KD 時機</b>", s["th_s"])] + [
        _P(f"<b>{lab}</b>", s["th_s"]) for lab in
        (f"低檔（K<{I.KD_LOW} 或低位金叉）", "中性", f"高檔（K>{I.KD_HIGH}）")]
    mrows, extra = [head], []
    for r, tk in enumerate(("bull", "range", "bear"), start=1):
        row = [_P(f"<b>{I.TREND_LABELS[tk]}</b>", s["cell_c"])]
        for c, zk in enumerate(("low", "mid", "high"), start=1):
            lt, txt = I.ENTRY_MATRIX[(tk, zk)]
            row.append(_P(f"{_dot(lt)} {txt}", s["cell_c"]))
            if trend and trend["key"] == tk and (timing or {}).get("zone", "mid") == zk:
                extra += [("BOX", (c, r), (c, r), 2, _LIGHT[lt]),
                          ("BACKGROUND", (c, r), (c, r), _LIGHT_TINT[lt])]
        mrows.append(row)
    story.append(_grid_table(mrows, [97.27, 150, 150, 150], ACCENT, s, zebra=False, extra=extra))
    story.append(Spacer(1, 4))

    # sector breadth
    b = data.get("breadth") or {}
    secs = [x for x in data.get("sectors") or [] if x["trend"]]
    story.append(_P("<b>【類股多空分布】32 產業類股</b>", s["h1"]))
    share = b.get("bull_turnover_share")
    story.append(_P(
        f"{_dot('buy')} 多頭 <b>{b.get('bull', 0)}</b> 類　{_dot('hold')} 盤整 <b>{b.get('range', 0)}</b> 類　"
        f"{_dot('sell')} 空頭 <b>{b.get('bear', 0)}</b> 類"
        + (f"　待補 {b['na']} 類" if b.get("na") else "")
        + (f"｜多頭類股占全市場成交值 <b>{share:.1f}%</b>" if share is not None else ""),
        s["body"]))
    story.append(Spacer(1, 3))
    rank = sorted(secs, key=lambda x: (x["trend"]["total"], x["rs20"] or -99), reverse=True)
    strong, weak = rank[:5], list(reversed(rank[-5:]))

    def _mini(lst):
        return "　".join(f"{x['name']}（{x['trend']['total']:+d}・20 日 {_arrow(x['ret20'], nd=1)}）"
                        for x in lst) or "—"
    t = Table([[_P("<b>最強 5 類</b>", s["cell"]), _P(_mini(strong), s["cell"])],
               [_P("<b>最弱 5 類</b>", s["cell"]), _P(_mini(weak), s["cell"])]],
              colWidths=[62, T.PRINTABLE_WIDTH - 62])
    t.setStyle(TableStyle([("GRID", (0, 0), (-1, -1), 0.4, T.BORDER),
                           ("BACKGROUND", (0, 0), (0, -1), _LIGHT_TINT["hold"]),
                           ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                           ("TOPPADDING", (0, 0), (-1, -1), 3), ("BOTTOMPADDING", (0, 0), (-1, -1), 3)]))
    story.append(t)
    story.append(Spacer(1, 4))
    story.append(_P("排序依趨勢分數，再依相對大盤 20 日強弱。燈號：● 綠＝偏多/可布局、● 黃＝觀望、"
                    "● 紅＝偏空；▲▼ 僅表漲跌方向。各類股明細與輪動熱力格見 P3–P5，籌碼見 P6。", s["note"]))
    hist, bh = (m or {}).get("history") or [], data.get("breadth_history") or []
    if hist or bh:
        story.append(_P("<b>【近 60 日判定軌跡與類股廣度】</b>", s["h1"]))
        story.append(_track_panel(hist, bh))
        if len(bh) > 20:
            d20 = bh[-1]["bull"] - bh[-21]["bull"]
            story.append(_P(f"多頭類股數 20 日前 {bh[-21]['bull']} → 今日 {bh[-1]['bull']}（{d20:+d}）；"
                            "廣度先於大盤回升，常是底部形成的早期訊號，反之亦然。", s["note"]))


def _x_labels(dates, every=20):
    n = len(dates)
    return {i: dates[i][5:] for i in range(n - 1, -1, -every)}


def _page_market(story, data, date_str, s):
    story.append(PageBreak())
    _header(story, "大盤技術面：均線・量能・MACD・KD",
            f"發行量加權股價指數近 {len((data.get('market') or {}).get('chart', {}).get('dates', []))} 個交易日"
            "｜資料：TWSE MI_5MINS_HIST・FMTQIK", date_str, s, sample=data.get("_sample"))
    m = data.get("market")
    if not m:
        story.append(_P("數據待補。", s["body"]))
        return
    ch, now = m["chart"], m["now"]
    n, xl = len(ch["dates"]), _x_labels(ch["dates"])
    story.append(_ts_panel(n, [("收盤", ch["close"], T.NAVY, 1.3),
                               ("MA20", ch["ma20"], T.AMBER, 1.0),
                               ("MA60", ch["ma60"], T.TEAL, 1.0),
                               ("MA120", ch["ma120"], T.PLUM, 1.0)],
                           height=185, title="收盤與均線", x_labels=xl))
    story.append(Spacer(1, 4))
    story.append(_ts_panel(n, [("20 日均量", ch["vol_ma20"], T.NAVY, 1.0)],
                           bars=("成交金額（億）", ch["vol"], T.RAMP_CORAL[1], T.RAMP_CORAL[1]),
                           height=115, title="成交金額", x_labels=xl, include_zero=True))
    story.append(Spacer(1, 4))
    story.append(_ts_panel(n, [("DIF", ch["dif"], T.NAVY, 1.0), ("DEA", ch["dea"], T.AMBER, 1.0)],
                           bars=("OSC", ch["osc"], T.RAMP_TEAL[1], T.RAMP_CORAL[1]),
                           height=125, title="MACD(12,26,9)", x_labels=xl, include_zero=True))
    story.append(Spacer(1, 4))
    story.append(_ts_panel(n, [("K", ch["k"], T.NAVY, 1.0), ("D", ch["d"], T.AMBER, 1.0)],
                           height=115, title="KD(9,3,3)", fmt="{:.0f}", x_labels=xl,
                           refs=[(I.KD_HIGH, f"{I.KD_HIGH} 高檔"), (I.KD_LOW, f"{I.KD_LOW} 低檔")]))
    story.append(Spacer(1, 6))

    lv = m.get("levels") or {}
    lrows = lv.get("rows") or []
    if lrows:
        w = T.PRINTABLE_WIDTH / (len(lrows) + 1)
        head = [_P("<b>關鍵價位</b>", s["th_s"])] + [_P(f"<b>{r['label']}</b>", s["th_s"]) for r in lrows]
        vals = [_P("價位", s["cell_c"])] + [_P(f"{r['value']:,.0f}", s["cell_c"]) for r in lrows]
        dist = [_P("與收盤", s["cell_c"])] + [
            _P(f"{'收盤高於' if r['dist'] >= 0 else '收盤低於'}<br/>{abs(r['dist']):.1f}%", s["cell_c"]) for r in lrows]
        story.append(_grid_table([head, vals, dist], [w] * (len(lrows) + 1), ACCENT, s))
        sup, res = lv.get("support"), lv.get("resistance")
        story.append(_P(
            f"均線型態：{m['ma_arr']}｜MACD：{m['macd_state']}｜"
            + (f"最近支撐 <b>{sup['label']} {sup['value']:,.0f}</b>（下方 {sup['dist']:.1f}%）" if sup else "下方無支撐參考")
            + "｜"
            + (f"最近壓力 <b>{res['label']} {res['value']:,.0f}</b>（上方 {-res['dist']:.1f}%）" if res else "上方無壓力參考")
            + "。", s["note"]))


_SEC_COLS = [60, 60, 56, 52, 64, 38, 84, 52, 81.27]


def _sector_rows(secs, s):
    head = [_P(f"<b>{h}</b>", s["th_s"]) for h in
            ("類股", "收盤／日漲跌", "5 日／20 日", "均線", "MACD", "量比", "龍頭股 KD", "趨勢", "評估")]
    rows = [head]
    for x in secs:
        lead = x.get("leader") or {}
        tm = lead.get("timing")
        # kept to two lines at 7.4pt: K/D compact, cross without separator,
        # names capped at 6 chars (a third line on 14 rows spills P5)
        cross = {"golden": "金叉", "dead": "死叉"}.get((tm or {}).get("cross"), "")
        kd_txt = (f"K{tm['k']:.0f}/D{tm['d']:.0f} {tm['zone_label']}{cross}" if tm else "KD 待補")
        light, head_txt = x["entry"]
        rows.append([
            _P(f"<b>{x['name']}</b><br/>成交占 {_fmt(x['turnover_share'], '{:.1f}%', '—')}", s["cell"]),
            _P(f"{_fmt(x['close'])}<br/>{_arrow(x['chg1'])}", s["cell_c"]),
            _P(f"{_arrow(x['ret5'], nd=1)}<br/>{_arrow(x['ret20'], nd=1)}", s["cell_c"]),
            _P(x["ma_arr"], s["cell_c"]),
            _P(x["macd_state"].replace("・", "<br/>"), s["cell_c"]),
            _P(_fmt(x["vol_ratio"], "{:.2f}x", "—"), s["cell_c"]),
            _P(f"{(lead.get('name') or '—')[:6]} {lead.get('code', '')}<br/>{kd_txt}", s["cell"]),
            _P(_trend_cell(x["trend"], x.get("trend_prev")), s["cell"]),
            _P(f"{_dot(light)} " + head_txt.replace("・", "<br/>"), s["cell"]),
        ])
    return rows


def _group_summary(name, secs, m_ret20):
    c = {"bull": 0, "range": 0, "bear": 0}
    for x in secs:
        if x["trend"]:
            c[x["trend"]["key"]] += 1
    ranked = sorted([x for x in secs if x["ret20"] is not None], key=lambda x: x["ret20"], reverse=True)
    share = sum(x["turnover_share"] or 0 for x in secs)
    txt = (f"<b>{name}</b> {len(secs)} 類：{_dot('buy')} 多頭 {c['bull']}・{_dot('hold')} 盤整 {c['range']}・"
           f"{_dot('sell')} 空頭 {c['bear']}")
    if ranked:
        best, worst = ranked[0], ranked[-1]
        txt += (f"｜20 日最強 <b>{best['name']}</b> {_arrow(best['ret20'], nd=1)}"
                f"、最弱 <b>{worst['name']}</b> {_arrow(worst['ret20'], nd=1)}"
                f"（大盤 {_arrow(m_ret20, nd=1)}）")
    txt += f"｜占全市場成交值 {share:.1f}%"
    return txt


def _group_block(story, gname, secs, m_ret20, s, chart=True, dates=None, hist_dates=None):
    color = GROUP_COLORS[gname]
    story.append(_P(f"<b>【{gname}】</b>", s["h1"]))
    story.append(_P(_group_summary(gname, secs, m_ret20), s["body"]))
    story.append(Spacer(1, 4))
    story.append(_grid_table(_sector_rows(secs, s), _SEC_COLS, color, s))
    if chart:
        story.append(Spacer(1, 6))
        story.append(_rotation_heat(secs, dates or [], row_h=10,
                                    title=f"{gname}・近 20 日相對大盤強弱軌跡（輪動熱力格）"))
        story.append(Spacer(1, 4))
        story.append(_trend_strips(secs, hist_dates or [], row_h=9,
                                   title=f"{gname}・近 60 日趨勢色帶（看出各類股何時轉多、轉空）"))


def _page_sectors(story, data, date_str, s, groups, title):
    story.append(PageBreak())
    _header(story, title,
            f"類股指數資料截至 {data.get('sector_date') or '—'}（累積 {data.get('sector_sessions', 0)} 個交易日）"
            "｜TWSE MI_INDEX・BFIAMU｜龍頭股＝類股內市值最大",
            date_str, s, sample=data.get("_sample"))
    m_ret20 = ((data.get("market") or {}).get("now") or {}).get("ret20")
    by_name = {x["name"]: x for x in data.get("sectors") or []}
    for gi, (gname, names) in enumerate(groups):
        if gi:
            story.append(Spacer(1, 6))
        _group_block(story, gname, [by_name[n] for n in names if n in by_name], m_ret20, s,
                     chart=len(groups) == 1, dates=data.get("rotation_dates"),
                     hist_dates=[b["date"] for b in data.get("breadth_history") or []])
    if len(groups) > 1:
        secs = [by_name[n] for _, names in groups for n in names if n in by_name]
        story.append(Spacer(1, 6))
        story.append(_rotation_heat(secs, data.get("rotation_dates") or [], row_h=8,
                                    title="本頁類股・近 20 日相對大盤強弱軌跡（輪動熱力格）"))
    story.append(Spacer(1, 4))
    story.append(_P("欄位：均線＝MA5/20/60 排列；MACD＝DIF 相對零軸與柱狀體動能；量比＝當日成交值 ÷ 20 日均值；"
                    "龍頭股 KD 代表類股進場時機；趨勢分數同大盤六項投票（類股無 KD，不影響分數）；"
                    "「↑轉多/↓轉空」＝較前一交易日改變；熱力格每格＝自 20 日前起算的類股報酬 − 大盤報酬，"
                    "顏色由灰轉青代表正在變強、轉橙代表轉弱。", s["note"]))


def _chips_block(story, ch, s):
    if not ch:
        story.append(_P("籌碼資料待補（三大法人／融資歷史尚未累積）。", s["body"]))
        return
    t = ch["today"]
    streak = (f"連續 {ch['foreign_streak']} 日{'買' if ch['foreign_streak_buy'] else '賣'}超"
              if ch["foreign_streak"] else "—")
    mg = ch["margin"][-1] if ch["margin"] else None
    story.append(_kpi_row([
        (f"外資買賣超（{ch['date'][5:]}）", f"{_fmt(t.get('foreign'), '{:+,.1f}')} 億", streak),
        ("外資近 20 日累計", f"{_fmt(ch['foreign_20'], '{:+,.0f}')} 億", f"近 5 日 {_fmt(ch['foreign_5'], '{:+,.0f}')} 億"),
        ("投信近 20 日累計", f"{_fmt(ch['trust_20'], '{:+,.0f}')} 億",
         f"今日 {_fmt(t.get('trust'), '{:+,.1f}')} 億・自營 {_fmt(t.get('dealer'), '{:+,.1f}')} 億"),
        (f"融資餘額（{(ch['margin_date'] or '—')[5:]}）", f"{_fmt(mg / 1e4 if mg else None, '{:,.0f}')} 萬張",
         f"20 日 {_fmt(ch['margin_chg20'] / 1e4 if ch['margin_chg20'] is not None else None, '{:+,.1f}')} 萬張"
         f"・金額 {_fmt(ch['margin_amt'], '{:,.0f}')} 億"),
    ], s))
    story.append(Spacer(1, 4))
    n, xl = len(ch["dates"]), _x_labels(ch["dates"])
    story.append(_ts_panel(n, [("投信", ch["trust"], T.AMBER, 1.2)],
                           bars=("外資（億）", ch["foreign"], T.RAMP_TEAL[1], T.RAMP_CORAL[1]),
                           height=135, title="三大法人每日買賣超（億元）", x_labels=xl, include_zero=True))
    if len(ch["margin"]) >= 2:
        story.append(Spacer(1, 4))
        story.append(_ts_panel(len(ch["margin"]), [("融資餘額（萬張）", [v / 1e4 for v in ch["margin"]], T.NAVY, 1.3)],
                               height=100, title="融資餘額（萬張）", fmt="{:,.0f}",
                               x_labels=_x_labels(ch["margin_dates"])))
    story.append(_P("解讀：外資連續買超且融資未同步暴增＝健康的法人行情；指數下跌時融資不減反增＝散戶接刀、"
                    "籌碼凌亂；融資快速下降常出現在修正末段（斷頭／去槓桿）。", s["note"]))


def _page_rotation(story, data, date_str, s):
    story.append(PageBreak())
    _header(story, "籌碼與資金輪動",
            "三大法人買賣超（TWSE BFI82U，億元）・融資餘額（MI_MARGN）・類股趨勢轉換與成交值集中度",
            date_str, s, sample=data.get("_sample"))
    secs = data.get("sectors") or []
    _chips_block(story, data.get("chips"), s)
    story.append(Spacer(1, 6))

    # trend transitions
    changes = []
    for x in secs:
        t, p1, p5 = x["trend"], x.get("trend_prev"), x.get("trend_prev5")
        if t and ((p1 and p1["key"] != t["key"]) or (p5 and p5["key"] != t["key"])):
            changes.append(x)
    changes.sort(key=lambda x: -(x["trend"]["total"] - ((x.get("trend_prev5") or x["trend"])["total"])))

    def tcell(t):
        return f"{_dot(_TREND_LIGHT[t['key']])} {t['label']} {t['total']:+d}" if t else "待補"
    left = [[_P(f"<b>{h}</b>", s["th_s"]) for h in ("類股", "5 日前", "昨日", "今日")]]
    for x in changes[:10]:
        left.append([_P(x["name"], s["cell"]), _P(tcell(x.get("trend_prev5")), s["cell"]),
                     _P(tcell(x.get("trend_prev")), s["cell"]), _P(tcell(x["trend"]), s["cell"])])
    if len(left) == 1:
        left.append([_P("近 5 日無類股趨勢轉換", s["cell"]), "", "", ""])
    top = sorted([x for x in secs if x["turnover_share"] is not None],
                 key=lambda x: -x["turnover_share"])[:10]
    right = [[_P(f"<b>{h}</b>", s["th_s"]) for h in ("類股", "成交占比", "量比", "趨勢")]]
    for x in top:
        right.append([_P(x["name"], s["cell"]), _P(f"{x['turnover_share']:.1f}%", s["cell_c"]),
                      _P(_fmt(x["vol_ratio"], "{:.2f}x", "—"), s["cell_c"]),
                      _P(tcell(x["trend"]), s["cell"])])
    lt = _grid_table(left, [62, 64, 64, 64], T.INK, s)
    rt = _grid_table(right, [62, 52, 42, 82], T.TEAL, s)
    wrap = Table([[_P("<b>【趨勢轉換觀察】近 5 日改變多空的類股</b>", s["body"]),
                   _P("<b>【資金集中度】成交值占比前 10 類</b>", s["body"])],
                  [lt, rt]], colWidths=[268, T.PRINTABLE_WIDTH - 268])
    wrap.setStyle(TableStyle([("VALIGN", (0, 0), (-1, -1), "TOP"),
                              ("LEFTPADDING", (0, 0), (-1, -1), 0),
                              ("RIGHTPADDING", (0, 0), (0, -1), 10)]))
    story.append(wrap)
    story.append(Spacer(1, 4))
    story.append(_P("成交占比高但量比 < 1 代表資金熱度降溫；由空轉多且量比 > 1 的類股為潛在輪動標的"
                    "（仍需基本面確認）。各類股相對強弱軌跡見 P3–P5 熱力格。", s["note"]))


def _page_method(story, data, date_str, s):
    story.append(PageBreak())
    _header(story, "方法論・模型回測・龍頭股對照",
            "所有門檻與本報告判讀共用同一組常數（Investigation_Intelligence/indicators.py）",
            date_str, s, sample=data.get("_sample"))
    story.append(_P("<b>【指標參數】</b>", s["h1"]))
    rows = [[_P(f"<b>{h}</b>", s["th_s"]) for h in ("指標", "參數", "用途與判讀")]]
    for a, b_, c in [
        ("移動平均 MA", "MA5/20/60/120/240（收盤簡單平均）", "MA20 月線、MA60 季線為多空分水嶺；MA5>MA20>MA60 且收盤站上月線＝多頭排列"),
        ("MACD", "EMA12 − EMA26＝DIF；DEA＝EMA9(DIF)；OSC＝DIF−DEA", "DIF 在零軸上＝中期多方；OSC 翻正/翻負＝黃金/死亡交叉，柱體放大＝動能擴張"),
        ("KD", "RSV(9)；K＝2/3×前日K＋1/3×RSV；D＝2/3×前日D＋1/3×K", f"擺盪指標，只決定「時機」：K<{I.KD_LOW} 或低位金叉＝低檔，K>{I.KD_HIGH}＝高檔"),
        ("成交量（值）", "成交金額（億元）、20 日均量、5/20 日均量比", f"量比 ≥ {I.VOL_CONFIRM:.1f} 才視為量能確認；價漲量增加分、價跌量增扣分"),
        ("趨勢判定", "六項 ±1 投票（見 P1）", f"合計 ≥ {I.TREND_BULL:+d} 多頭、≤ {I.TREND_BEAR:+d} 空頭，其餘盤整；需 ≥ {I.MIN_SESSIONS} 個交易日"),
        ("買進評估", "趨勢 × KD 時機 3×3 矩陣（見 P1）", "大盤用加權指數 KD；類股用龍頭股 KD（類股指數無高低價）"),
        ("籌碼", "三大法人買賣超（億元）、融資餘額（張）", "外資連續買賣超天數、20 日累計；融資與指數背離＝籌碼凌亂（P6）"),
        ("輪動熱力格", "類股自 20 日前起算報酬 − 大盤同期報酬", "由灰轉青＝正在變強、轉橙＝轉弱；看「趨勢」而非單日（P3–P5）"),
        ("關鍵價位", "四條均線＋20 日與 52 週高低點", "收盤上方最近者＝壓力、下方最近者＝支撐（P2）"),
    ]:
        rows.append([_P(a, s["cell"]), _P(b_, s["cell"]), _P(c, s["cell"])])
    story.append(_grid_table(rows, [70, 180, 297.27], ACCENT, s))

    bt = data.get("backtest") or {}
    story.append(_P(f"<b>【模型自我回測】加權指數 {bt.get('start', '—')} ~ {bt.get('end', '—')}，"
                    f"判定後 {bt.get('horizon', 20)} 個交易日表現</b>", s["h1"]))
    rows = [[_P(f"<b>{h}</b>", s["th_s"]) for h in
             ("分組", "樣本日數", "平均報酬", "上漲機率", "最差 10% 報酬", "期間平均最大跌幅")]]
    for key, lab in (("all", "全部交易日"), ("bull", "判定多頭"), ("range", "判定盤整"), ("bear", "判定空頭")):
        r = bt.get(key)
        if not r:
            rows.append([_P(lab, s["cell"])] + [_P("—", s["cell_c"])] * 5)
            continue
        rows.append([_P(lab, s["cell"]), _P(f"{r['n']}", s["cell_c"]),
                     _P(f"{r['mean']:+.2f}%", s["cell_c"]), _P(f"{r['win']:.1f}%", s["cell_c"]),
                     _P(f"{r['p10']:+.2f}%", s["cell_c"]), _P(f"{r['mdd']:+.2f}%", s["cell_c"])])
    story.append(_grid_table(rows, [90, 70, 85, 85, 100, 117.27], T.INK, s))
    story.append(Spacer(1, 3))
    story.append(_P("每日以截至報告日的全部歷史重算，模型參數未依回測結果最佳化。技術趨勢的主要價值在於辨識下檔風險"
                    "（比較各組「最差 10%」與「平均最大跌幅」），而非保證報酬；過去表現不代表未來。", s["note"]))

    story.append(_P(f"<b>【類股龍頭股對照】市值最大者（名單更新日 {data.get('leaders_as_of') or '內建名單'}，每 30 日重算）</b>",
                    s["h1"]))
    by_name = {x["name"]: x for x in data.get("sectors") or []}
    secs = [by_name[n] for _, names in SECTOR_GROUPS for n in names if n in by_name]
    half = (len(secs) + 1) // 2

    def lead_table(lst):
        rows = [[_P(f"<b>{h}</b>", s["th_s"]) for h in ("類股", "龍頭股", "市值（億）", "KD")]]
        for x in lst:
            ld = x.get("leader") or {}
            tm = ld.get("timing")
            rows.append([_P(x["name"], s["cell"]),
                         _P(f"{ld.get('name', '—')} {ld.get('code', '')}", s["cell"]),
                         _P(_fmt(ld.get("cap"), "{:,.0f}", "—"), s["cell_c"]),
                         _P(f"{tm['k']:.0f}/{tm['d']:.0f}" if tm else "待補", s["cell_c"])])
        return _grid_table(rows, [64, 92, 56, 52], T.SAGE, s)
    wrap = Table([[lead_table(secs[:half]), lead_table(secs[half:])]],
                 colWidths=[T.PRINTABLE_WIDTH / 2] * 2)
    wrap.setStyle(TableStyle([("VALIGN", (0, 0), (-1, -1), "TOP"),
                              ("LEFTPADDING", (0, 0), (-1, -1), 0), ("RIGHTPADDING", (0, 0), (-1, -1), 4)]))
    story.append(wrap)
    story.append(Spacer(1, 4))
    missing = data.get("leader_missing") or []
    story.append(_P(
        "資料來源：TWSE 臺灣證券交易所（MI_5MINS_HIST 指數 OHLC、FMTQIK 市場成交、MI_INDEX 類股指數、BFIAMU 類股成交、"
        "OpenAPI t187ap03_L／STOCK_DAY_ALL 市值）；Yahoo Finance（龍頭股日 OHLC）。歷史資料每日增量累積於 repo。"
        + (f"本日龍頭股 OHLC 缺漏：{'、'.join(missing)}（KD 標示待補）。" if missing else ""),
        s["note"]))


def generate_twstock_pdf(filename, data=None, date_str=None):
    """Build the 7-page 台股技術趨勢日報 PDF. Returns ``filename``."""
    data = data or {}
    date_str = date_str or data.get("date") or ""
    s = _styles()
    story = []
    _page_overview(story, data, date_str, s)
    _page_market(story, data, date_str, s)
    _page_sectors(story, data, date_str, s, SECTOR_GROUPS[0:1], "電子科技類股")
    _page_sectors(story, data, date_str, s, SECTOR_GROUPS[1:2], "傳產原物料類股")
    _page_sectors(story, data, date_str, s, SECTOR_GROUPS[2:4], "製造消費・金融營建航運類股")
    _page_rotation(story, data, date_str, s)
    _page_method(story, data, date_str, s)
    doc = new_doc(filename, title="Investigation Intelligence 台股技術趨勢日報",
                  subject="Taiwan equity technical trend daily")
    doc.build(story, onFirstPage=footer_factory(DISCLAIMER, _PAGE_TOTAL),
              onLaterPages=footer_factory(DISCLAIMER, _PAGE_TOTAL))
    return filename
