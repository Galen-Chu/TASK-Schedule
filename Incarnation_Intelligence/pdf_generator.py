#!/usr/bin/env python3
"""Incarnation Intelligence — 靈魂回溯與生成計劃 PDF (7-page A4).

  P1 今日總覽      流日主題・人體圖（本命 × 今日流日）・今日三件事
  P2 我的設計      類型/策略/權威/定義/人生角色/輪迴交叉・本命通道・26 個啟動點
  P3 流日 × 本命   13 顆流日星體・暫時接通的通道・太陽閘門週期
  P4 具身練習      今日身體焦點・權威練習・空白中心的智慧・覺察提問
  P5 回溯          近 7 日流日與日記（life/dreams）
  P6 生成計劃      未來 7 日預告與給自己的一句提醒
  P7 方法論        計算依據・用語與引用原則・隱私・驗證狀態

Voice: invitation not instruction, no negative forecasts, every page hands
the decision back to the reader's own authority (see content.py).
"""
import os
import sys

_REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if _REPO_ROOT not in sys.path:
    sys.path.insert(0, _REPO_ROOT)

from reportlab.graphics.shapes import Drawing, Line, Polygon, Rect, String
from reportlab.lib import colors
from reportlab.lib.styles import ParagraphStyle
from reportlab.platypus import PageBreak, Paragraph, Spacer, Table, TableStyle

from core import design_tokens as T
from core.data.human_design import GATE_CENTER
from core.fonts import FONT_CJK
from core.pdf_engine import en, footer_factory, make_title_row, new_doc, standard_styles
from Incarnation_Intelligence import content as C

ACCENT = T.PLUM
TEAL_TINT = colors.HexColor(T.RAMP_TEAL[0])
PLUM_TINT = colors.HexColor(T.RAMP_PLUM[0])
PLUM_MID = colors.HexColor(T.RAMP_PLUM[1])
DISCLAIMER = "本報告為人類圖流日的自我覺察工具，非科學預測；所有決定請回到你自己的內在權威。"
_PAGE_TOTAL = 7


def _P(text, st):
    return Paragraph(en(text), st)


def _styles():
    s = standard_styles()
    s["cell"] = ParagraphStyle("cell", fontName=FONT_CJK, fontSize=7.8, leading=10.6,
                               textColor=T.TEXT_BODY)
    s["cell_c"] = ParagraphStyle("cell_c", parent=s["cell"], alignment=1)
    s["th_s"] = ParagraphStyle("th_s", fontName=FONT_CJK, fontSize=7.9, leading=10.4,
                               textColor=T.WHITE, alignment=1)
    s["note"] = ParagraphStyle("note", fontName=FONT_CJK, fontSize=7.6, leading=10.8,
                               textColor=T.TEXT_SUB)
    s["lead"] = ParagraphStyle("lead", fontName=FONT_CJK, fontSize=9.4, leading=14.2,
                               textColor=T.TEXT_BODY)
    s["hero"] = ParagraphStyle("hero", fontName=FONT_CJK, fontSize=13, leading=18,
                               textColor=T.NAVY)
    s["card_h"] = ParagraphStyle("card_h", fontName=FONT_CJK, fontSize=9.6, leading=13,
                                 textColor=ACCENT)
    s["kpi_v"] = ParagraphStyle("kpi_v", fontName=FONT_CJK, fontSize=11.5, leading=15,
                                textColor=T.NAVY)
    s["kpi_t"] = ParagraphStyle("kpi_t", fontName=FONT_CJK, fontSize=7.6, leading=10,
                                textColor=T.TEXT_SUB)
    return s


def _table(rows, widths, s, header=True, bg=None, extra=None):
    t = Table(rows, colWidths=widths, repeatRows=1 if header else 0)
    style = [
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("GRID", (0, 0), (-1, -1), 0.4, T.BORDER),
        ("BACKGROUND", (0, 1 if header else 0), (-1, -1), T.BG_CARD),
        ("LEFTPADDING", (0, 0), (-1, -1), 4), ("RIGHTPADDING", (0, 0), (-1, -1), 4),
        ("TOPPADDING", (0, 0), (-1, -1), 3), ("BOTTOMPADDING", (0, 0), (-1, -1), 3),
    ]
    if header:
        style.append(("BACKGROUND", (0, 0), (-1, 0), bg or ACCENT))
    t.setStyle(TableStyle(style + (extra or [])))
    return t


def _box(flowables, bg, bar, width=None):
    t = Table([[f] for f in flowables], colWidths=[width or T.PRINTABLE_WIDTH])
    t.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, -1), bg),
        ("LINEBEFORE", (0, 0), (0, -1), 3.5, bar),
        ("LEFTPADDING", (0, 0), (-1, -1), 10), ("RIGHTPADDING", (0, 0), (-1, -1), 8),
        ("TOPPADDING", (0, 0), (-1, -1), 3), ("BOTTOMPADDING", (0, 0), (-1, -1), 3),
    ]))
    return t


def _header(story, title, sub, date_str, s, eyebrow=None):
    story.extend(make_title_row(title, sub, date_str, ACCENT, s, eyebrow_text=eyebrow))


def _th(labels, s):
    return [_P(f"<b>{x}</b>", s["th_s"]) for x in labels]


def _centers_text(cs):
    return "、".join(C.center_term(c) for c in cs) if cs else "—"


def _ch_short(ch):
    en_, zh, _ = C.CHANNELS[tuple(ch)]
    return f"{ch[0]}-{ch[1]} {en_}（{zh}）"


# ---- bodygraph ----------------------------------------------------------------------
_POS = {"head": (115, 282), "ajna": (115, 236), "throat": (115, 188), "g": (115, 136),
        "heart": (168, 118), "spleen": (38, 82), "solar": (192, 82), "sacral": (115, 76),
        "root": (115, 24)}


def _shape(c, x, y, size, fill, stroke, dash=None):
    h = size / 2
    if c == "head":
        pts = [x - h, y - h * 0.8, x + h, y - h * 0.8, x, y + h * 0.9]
    elif c == "ajna":
        pts = [x - h, y + h * 0.8, x + h, y + h * 0.8, x, y - h * 0.9]
    elif c == "g":
        pts = [x, y + h * 1.1, x + h * 1.1, y, x, y - h * 1.1, x - h * 1.1, y]
    elif c == "heart":
        pts = [x - h * 0.8, y - h * 0.6, x + h * 0.8, y - h * 0.6, x, y + h * 0.8]
    elif c == "spleen":
        pts = [x - h * 0.8, y + h, x - h * 0.8, y - h, x + h, y]
    elif c == "solar":
        pts = [x + h * 0.8, y + h, x + h * 0.8, y - h, x - h, y]
    else:
        return Rect(x - h, y - h, size, size, rx=3, ry=3, fillColor=fill, strokeColor=stroke,
                    strokeWidth=1.1, strokeDashArray=dash)
    return Polygon(pts, fillColor=fill, strokeColor=stroke, strokeWidth=1.1, strokeDashArray=dash)


def bodygraph(natal, today, scale=1.0):
    d = Drawing(232 * scale, 304 * scale)
    d.scale(scale, scale)
    natal_ch = [tuple(c) for c in natal["channels"]]
    groups = {}
    for kind, chans in (("natal", natal_ch), ("completed", today["completed_channels"]),
                        ("collective", today["collective_channels"])):
        for ch in chans:
            key = tuple(sorted((GATE_CENTER[ch[0]], GATE_CENTER[ch[1]])))
            groups.setdefault(key, []).append((kind, ch))
    style = {"natal": (ACCENT, 2.4, None), "completed": (T.TEAL, 2.0, None),
             "collective": (T.TEXT_MUTED, 1.0, [2, 2])}
    for (ca, cb), items in groups.items():
        (x1, y1), (x2, y2) = _POS[ca], _POS[cb]
        dx, dy = x2 - x1, y2 - y1
        norm = (dx * dx + dy * dy) ** 0.5 or 1
        ox, oy = -dy / norm, dx / norm
        for i, (kind, ch) in enumerate(items):
            off = (i - (len(items) - 1) / 2) * 3.4
            col, w, dash = style[kind]
            d.add(Line(x1 + ox * off, y1 + oy * off, x2 + ox * off, y2 + oy * off,
                       strokeColor=col, strokeWidth=w, strokeDashArray=dash))
    natal_def = set(natal["centers"])
    conditioned = set(today["conditioned_open_centers"])
    for c, (x, y) in _POS.items():
        size = 26 if c == "heart" else 34
        if c in natal_def:
            shp = _shape(c, x, y, size, PLUM_MID, ACCENT)
            txt_c = T.WHITE
        elif c in conditioned:
            shp = _shape(c, x, y, size, TEAL_TINT, T.TEAL, dash=[2.5, 1.5])
            txt_c = T.TEAL
        else:
            shp = _shape(c, x, y, size, T.WHITE, T.TEXT_MUTED)
            txt_c = T.TEXT_MUTED
        d.add(shp)
        label = C.CENTERS[c]["zh"][:2]
        d.add(String(x, y - 2.6, label, fontName=FONT_CJK, fontSize=6.4, fillColor=txt_c,
                     textAnchor="middle"))
    return d


def _legend(s):
    return _P(f'<font color="{_hex(ACCENT)}"><b>■</b></font> 本命有定義的中心／通道　'
              f'<font color="{_hex(T.TEAL)}"><b>■</b></font> 今日流日暫時接通／被放大的空白中心　'
              f'<font color="{_hex(T.TEXT_MUTED)}"><b>□</b></font> 空白中心（開放、可學習的地方）', s["note"])


def _hex(c):
    return "#" + c.hexval()[2:]


# ---- pages --------------------------------------------------------------------------
def _page_today(story, data, date_str, s):
    natal, today = data["natal"], data["today"]
    tr = today["transit"]
    sg, eg = tr["sun"]["gate"], tr["earth"]["gate"]
    _header(story, "靈魂回溯與生成計劃",
            f"流日基準 {date_str} 12:00 台北｜本命 {data['birth_label']}｜Human Design（人類圖）流日 × 本命",
            date_str, s, eyebrow="Incarnation Intelligence")
    resonance = ""
    if sg in natal["gates"]:
        resonance = (f"<br/>流日太陽正走過你本命就有的 {sg} 號閘門——今天的集體主題，"
                     "剛好也是你天生帶著的禮物。")
    story.append(_box([
        _P(f"<b>今日流日主題：太陽 {C.gate_term(sg)} × 地球 {C.gate_term(eg)}</b>", s["hero"]),
        _P(f"「{C.GATES[sg][2]}」與「{C.GATES[eg][2]}」。{resonance}", s["lead"]),
    ], PLUM_TINT, ACCENT))
    story.append(Spacer(1, 8))

    t = C.TYPES[natal["type"]]
    a = C.AUTHORITIES[natal["authority"]]
    cond = today["conditioned_open_centers"]
    if cond:
        c1 = "；".join(f"{C.center_term(c)}——{C.CENTER_REMINDER[c]}" for c in cond)
        c1 = f"今天流日會放大你的 {c1}。如果感受特別強烈，那多半是環境的音量，不是你本來的樣子。"
    else:
        c1 = "今天沒有任何空白中心被流日放大——外界的音量比較小，是回到自己節奏的好日子。"
    comp = today["completed_channels"]
    if comp:
        c2 = "<br/>".join(f"・{_ch_short(ch)}：{C.CHANNELS[tuple(ch)][2]}" for ch in comp[:4])
        c2 = f"流日幫你接上了 {len(comp)} 條平常沒有的通道，今天可以借用這些能量：<br/>{c2}"
    else:
        c2 = "今天流日沒有接通新的通道，你的本命能量就是全部的資源——這已經很足夠。"
    c3 = (f"{C.term(t['en'], t['zh'])}的策略是 {C.term(*t['strategy'])}。"
          f"{a['check']}")
    cards = []
    for title, body in (("① 今天被放大的地方", c1), ("② 今天多出來的能量", c2),
                        ("③ 回到你的權威", c3)):
        cards += [_P(f"<b>{title}</b>", s["card_h"]), _P(body, s["cell"]), Spacer(1, 6)]
    right = Table([[x] for x in cards], colWidths=[290])
    right.setStyle(TableStyle([("LEFTPADDING", (0, 0), (-1, -1), 0),
                               ("TOPPADDING", (0, 0), (-1, -1), 1),
                               ("BOTTOMPADDING", (0, 0), (-1, -1), 1)]))
    row = Table([[bodygraph(natal, today, scale=1.12), right]],
                colWidths=[T.PRINTABLE_WIDTH - 290, 290])
    row.setStyle(TableStyle([("VALIGN", (0, 0), (-1, -1), "TOP"),
                             ("LEFTPADDING", (0, 0), (-1, -1), 0)]))
    story.append(row)
    story.append(Spacer(1, 4))
    story.append(_legend(s))
    story.append(Spacer(1, 8))

    # 今日主題的具身與具象：太陽／地球閘門落在哪個中心、身體哪裡
    story.append(_P("<b>【今日主題在你身體的哪裡】</b>", s["h1"]))
    rows = [_th(("", "閘門", "所在中心・身體部位", "具象", "在你身上"), s)]
    natal_def = set(natal["centers"])
    for label, g in (("太陽（顯意識的主題）", sg), ("地球（讓主題落地的根基）", eg)):
        c = GATE_CENTER[g]
        mine = ("你本命就有定義的中心——這個主題用你自己穩定的方式表達"
                if c in natal_def else
                "你本命空白的中心——你會深刻感受到它，但不需要背著它走")
        rows.append([_P(label, s["cell"]), _P(f"<b>{C.gate_term(g)}</b>", s["cell"]),
                     _P(f"{C.center_term(c)}<br/>{C.CENTERS[c]['body']}", s["cell"]),
                     _P(f"「{C.GATES[g][2]}」", s["cell"]), _P(mine, s["cell"])])
    story.append(_table(rows, [86, 112, 104, 120, T.PRINTABLE_WIDTH - 422], s))
    story.append(Spacer(1, 8))
    story.append(_box([_P(f"<b>{C.CLOSING}</b>", s["lead"])], TEAL_TINT, T.TEAL))


def _page_design(story, data, date_str, s):
    story.append(PageBreak())
    natal = data["natal"]
    _header(story, "我的設計：不變的你",
            "本命人類圖——不受流日影響、一輩子都在的部分", date_str, s)
    t = C.TYPES[natal["type"]]
    cells = []
    for title, value in (("Type（類型）", C.term(t["en"], t["zh"])),
                         ("Strategy（策略）", C.term(*t["strategy"])),
                         ("Signature（標記）", C.term(*t["signature"])),
                         ("Not-Self Theme（非自己主題）", C.term(*t["not_self"]))):
        cells.append([_P(title, s["kpi_t"]), _P(f"<b>{value}</b>", s["kpi_v"])])
    w = T.PRINTABLE_WIDTH / 4
    row = Table([[Table([[p] for p in c], colWidths=[w - 10]) for c in cells]], colWidths=[w] * 4)
    row.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, -1), T.BG_CARD),
                             ("BOX", (0, 0), (-1, -1), 0.5, T.BORDER),
                             ("LINEBEFORE", (1, 0), (-1, 0), 0.5, T.BORDER),
                             ("VALIGN", (0, 0), (-1, -1), "TOP")]))
    story += [row, Spacer(1, 4), _P(t["anchor"], s["lead"]), Spacer(1, 4)]

    a = C.AUTHORITIES[natal["authority"]]
    de, dz = C.DEFINITIONS[natal["definition"]]
    p, dsn = natal["profile"]
    pl, dl = C.PROFILE_LINES[p], C.PROFILE_LINES[dsn]
    ang = C.CROSS_ANGLES[natal["cross"]["angle"]]
    g = natal["cross"]["gates"]
    rows = [_th(("項目", "你的設計", "怎麼活出它"), s)]
    rows.append([_P("Authority（內在權威）", s["cell"]), _P(f"<b>{C.term(a['en'], a['zh'])}</b>", s["cell"]),
                 _P(a["how"], s["cell"])])
    rows.append([_P("Definition（定義）", s["cell"]), _P(f"<b>{C.term(de, dz)}</b>", s["cell"]),
                 _P(C.DEFINITION_NOTES[natal["definition"]], s["cell"])])
    rows.append([_P("Profile（人生角色）", s["cell"]),
                 _P(f"<b>{p}/{dsn}</b> {pl[0]}（{pl[1]}）／{dl[0]}（{dl[1]}）", s["cell"]),
                 _P(f"{pl[2]}{dl[2]}", s["cell"])])
    rows.append([_P("Incarnation Cross（輪迴交叉）", s["cell"]),
                 _P(f"<b>{C.term(ang[0], ang[1])}</b><br/>{g[0]}/{g[1]} | {g[2]}/{g[3]}", s["cell"]),
                 _P(f"{ang[2]}四個閘門：個性太陽 {C.gate_term(g[0])}、個性地球 {C.gate_term(g[1])}、"
                    f"設計太陽 {C.gate_term(g[2])}、設計地球 {C.gate_term(g[3])}。", s["cell"])])
    story.append(_table(rows, [104, 150, T.PRINTABLE_WIDTH - 254], s))
    story.append(Spacer(1, 6))

    rows = [_th(("本命通道（一輩子穩定可用的能量）", "連接", "意義"), s)]
    for ch in natal["channels"]:
        rows.append([_P(f"<b>{C.channel_term(ch)}</b>", s["cell"]),
                     _P(f"{C.center_term(GATE_CENTER[ch[0]])} ↔ {C.center_term(GATE_CENTER[ch[1]])}", s["cell"]),
                     _P(C.CHANNELS[tuple(ch)][2], s["cell"])])
    story.append(_table(rows, [190, 160, T.PRINTABLE_WIDTH - 350], s))
    story.append(Spacer(1, 4))
    story.append(_P(f"有定義的中心：{_centers_text(natal['centers'])}｜空白中心：{_centers_text(natal['open_centers'])}",
                    s["note"]))
    story.append(Spacer(1, 6))

    rows = [_th(("星體", "Personality（個性・意識）", "Design（設計・潛意識）"), s)]
    for b in ("sun", "earth", "north_node", "south_node", "moon", "mercury", "venus", "mars",
              "jupiter", "saturn", "uranus", "neptune", "pluto"):
        pa, da = natal["personality"][b], natal["design"][b]
        rows.append([_P(C.BODY_ZH[b], s["cell_c"]),
                     _P(f"<b>{pa['gate']}.{pa['line']}</b> {C.GATES[pa['gate']][0]}（{C.GATES[pa['gate']][1]}）", s["cell"]),
                     _P(f"<b>{da['gate']}.{da['line']}</b> {C.GATES[da['gate']][0]}（{C.GATES[da['gate']][1]}）", s["cell"])])
    story.append(_table(rows, [60, (T.PRINTABLE_WIDTH - 60) / 2, (T.PRINTABLE_WIDTH - 60) / 2], s))


def _page_transit(story, data, date_str, s):
    story.append(PageBreak())
    natal, today = data["natal"], data["today"]
    _header(story, "今日流日 × 本命",
            "13 顆流日星體落在哪些閘門、碰到你哪裡（流日基準 12:00 台北）", date_str, s)
    n_gates = set(natal["gates"])
    comp = today["completed_channels"]
    rows = [_th(("流日星體", "閘門.爻", "Keynote（主題）", "所在中心", "與你的關係"), s)]
    for b, a in today["transit"].items():
        g = a["gate"]
        rel = []
        if g in n_gates:
            rel.append("喚醒你本命的同一閘門")
        for ch in comp:
            if g in ch and not (ch[0] in n_gates and ch[1] in n_gates):
                other = ch[1] if ch[0] == g else ch[0]
                if other in n_gates:
                    rel.append(f"接上你的 {other} → {_ch_short(ch)}")
        rows.append([_P(C.BODY_ZH[b], s["cell_c"]), _P(f"<b>{g}.{a['line']}</b>", s["cell_c"]),
                     _P(f"{C.GATES[g][0]}（{C.GATES[g][1]}）", s["cell"]),
                     _P(C.center_term(GATE_CENTER[g]), s["cell"]),
                     _P("；".join(rel) or "—", s["cell"])])
    story.append(_table(rows, [52, 44, 146, 106, T.PRINTABLE_WIDTH - 348], s))
    story.append(Spacer(1, 8))

    story.append(_P("<b>【今天暫時接通的通道】具象化</b>", s["h1"]))
    if comp:
        # at most 4 cards: a 2-year scan found days with 8 completed channels
        # (2026-12-21), which spilled P3 onto an 8th page
        for ch in comp[:4]:
            a_, b_ = ch
            mine = a_ if a_ in n_gates else b_
            theirs = b_ if mine == a_ else a_
            story.append(_box([
                _P(f"<b>{C.channel_term(ch)}</b>", s["card_h"]),
                _P(f"你本命的 {C.gate_term(mine)}「{C.GATES[mine][2]}」，今天遇見流日的 "
                   f"{C.gate_term(theirs)}「{C.GATES[theirs][2]}」。{C.CHANNELS[tuple(ch)][2]}"
                   "這份能量只是今天借來的——用得上就用，不用也沒有損失。", s["cell"]),
            ], T.BG_CARD, T.TEAL))
            story.append(Spacer(1, 4))
        if len(comp) > 4:
            story.append(_P("另外接通：" + "、".join(_ch_short(c) for c in comp[4:]), s["note"]))
    else:
        story.append(_P("今天流日沒有替你接通新的通道。", s["body"]))
    if today["collective_channels"]:
        story.append(_P("集體通道（流日自己形成，大家共享的背景氛圍）："
                        + "、".join(_ch_short(c) for c in today["collective_channels"]), s["note"]))
    sp = data["sun_period"]
    shift = data["sun_shifts"][0] if data["sun_shifts"] else None
    story.append(Spacer(1, 6))
    story.append(_box([_P(
        f"<b>流日太陽閘門週期</b>：太陽在 {C.gate_term(sp['gate'])}，"
        f"{sp['entered']} 進入、{sp['leaves']} 離開（台北時間）。"
        + (f"下一個主題：{shift['date']} 起 {C.gate_term(shift['gate'])}「{C.GATES[shift['gate']][2]}」。" if shift else "")
        + "月亮約每半天換一個閘門，是一天裡變化最快的背景。", s["cell"])], PLUM_TINT, ACCENT))


def _moon_block(story, data, s):
    tl = data.get("moon_timeline") or []
    if tl:
        story.append(_P("<b>【今日月亮時間軸】</b>月亮每 9–12 小時換一個閘門——一天之中，外界音量在什麼時候改變", s["h1"]))
        story.append(_moon_bar(tl))
        rows = [_th(("時段", "月亮閘門", "所在中心", "對你的意義"), s)]
        for sg in tl:
            if sg["end_min"] - sg["start_min"] < 20:
                continue
            means = []
            if sg["completes"]:
                means.append("暫時接通 " + "、".join(_ch_short(c) for c in sg["completes"]))
            if sg["open_center"]:
                means.append(f"放大空白的 {C.CENTERS[sg['center']]['zh']}——{C.CENTER_REMINDER[sg['center']]}")
            if sg["touch"]:
                means.append("喚醒你本命的同一閘門")
            rows.append([_P(f"{sg['from']}–{sg['to']}", s["cell_c"]), _P(f"<b>{C.gate_term(sg['gate'])}</b>", s["cell"]),
                         _P(C.CENTERS[sg["center"]]["zh"], s["cell"]), _P("；".join(means) or "背景氛圍，不特別牽動你", s["cell"])])
        story.append(_table(rows, [70, 150, 100, T.PRINTABLE_WIDTH - 320], s))
        story.append(Spacer(1, 8))


def _moon_bar(tl, height=34):
    W = T.PRINTABLE_WIDTH
    d = Drawing(W, height)
    left, pw = 4, W - 8
    for sg in tl:
        x0 = left + sg["start_min"] / 1440 * pw
        x1 = left + sg["end_min"] / 1440 * pw
        fill = T.TEAL if sg["completes"] else (TEAL_TINT if sg["open_center"] else colors.HexColor("#ECEAE4"))
        d.add(Rect(x0, 12, max(0.5, x1 - x0 - 1), 14, fillColor=fill, strokeColor=None))
        if x1 - x0 > 22:
            d.add(String((x0 + x1) / 2, 16, str(sg["gate"]), fontName=FONT_CJK, fontSize=7,
                         fillColor=T.WHITE if sg["completes"] else T.INK, textAnchor="middle"))
    for h in range(0, 25, 3):
        x = left + h / 24 * pw
        d.add(Line(x, 10, x, 12, strokeColor=T.TEXT_MUTED, strokeWidth=0.5))
        d.add(String(x, 1, f"{h:02d}", fontName=FONT_CJK, fontSize=6.3, fillColor=T.TEXT_MUTED,
                     textAnchor="middle"))
    d.add(String(W - 4, 28, "深青＝暫時接通通道・淺青＝放大空白中心・灰＝背景", fontName=FONT_CJK, fontSize=6.3,
                 fillColor=T.TEXT_MUTED, textAnchor="end"))
    return d


def _page_body(story, data, date_str, s):
    story.append(PageBreak())
    natal, today = data["natal"], data["today"]
    _header(story, "具身練習：把覺察放回身體",
            "每個練習 1–3 分鐘；做不做、做哪一個，由你的身體決定", date_str, s)
    cond = today["conditioned_open_centers"]
    auth_center = {"sacral": "sacral", "emotional": "solar", "splenic": "spleen",
                   "ego_manifested": "heart", "ego_projected": "heart",
                   "self_projected": "g"}.get(natal["authority"])
    sun_c = GATE_CENTER[today["transit"]["sun"]["gate"]]
    focus = list(cond) or ([auth_center] if auth_center else ["g"])
    if sun_c not in focus:
        focus.append(sun_c)
    why = ("今天被流日放大的空白中心" if cond else "今天外界音量小，焦點放回你的權威中心")
    why += ("——今日太陽主題也正好落在這裡" if sun_c == auth_center and not cond
            else f"，加上今日太陽主題所在的 {C.center_term(sun_c)}")
    story.append(_P(f"<b>【今日身體焦點】</b>{why}", s["h1"]))
    rows = [_th(("中心", "身體部位", "練習", "覺察提問"), s)]
    for c in focus:
        cc = C.CENTERS[c]
        rows.append([_P(f"<b>{C.center_term(c)}</b>", s["cell"]), _P(cc["body"], s["cell"]),
                     _P(cc["practice"], s["cell"]),
                     _P(f"{cc['not_self'][1]}<br/><i>({cc['not_self'][0]})</i>", s["cell"])])
    story.append(_table(rows, [78, 72, 230, T.PRINTABLE_WIDTH - 380], s))
    story.append(Spacer(1, 6))

    a = C.AUTHORITIES[natal["authority"]]
    t = C.TYPES[natal["type"]]
    story.append(_P(f"<b>【權威練習】{C.term(a['en'], a['zh'])}</b>", s["h1"]))
    story.append(_box([_P(a["how"], s["lead"])], PLUM_TINT, ACCENT))
    story.append(Spacer(1, 6))

    story.append(_P("<b>【你的空白中心】最容易受外界影響、也最有智慧的地方</b>", s["h1"]))
    rows = [_th(("空白中心", "外界放大時的感受", "這裡的智慧"), s)]
    for c in natal["open_centers"]:
        cc = C.CENTERS[c]
        mark = "（今日被放大）" if c in cond else ""
        rows.append([_P(f"<b>{C.center_term(c)}</b>{mark}", s["cell"]),
                     _P(f"{cc['not_self'][1]}", s["cell"]), _P(cc["open"], s["cell"])])
    story.append(_table(rows, [96, 150, T.PRINTABLE_WIDTH - 246], s))
    story.append(Spacer(1, 6))

    sg = today["transit"]["sun"]["gate"]
    p = natal["profile"][0]
    qs = [
        f"今天有沒有哪個時刻感到 {C.term(*t['not_self'])}？那件事，是你的身體回應而來的嗎？",
        f"今天的主題是 {C.gate_term(sg)}——它在你的生活裡，以什麼樣子出現？",
        f"你的人生角色第 {p} 爻是 {C.PROFILE_LINES[p][0]}（{C.PROFILE_LINES[p][1]}）："
        f"今天有沒有人把期待放到你身上？哪些是你真的想接的？",
    ]
    sg_ = today["transit"]["sun"]["gate"]
    story.append(_P("<b>【一日身體節奏】</b>", s["h1"]))
    rows = [_th(("時段", "做什麼", "為什麼"), s)]
    for when, what, why_ in (
        ("早晨 起床後", f"{C.CENTERS[auth_center or 'g']['practice']}",
         f"一天的第一個決定交給你的 {C.term(a['en'], a['zh'])}。"),
        ("午間 片刻",
         (C.CENTERS[sun_c]["practice"] if sun_c != auth_center else
          f"停下 30 秒，手放在{C.CENTERS[sun_c]['body'].split('、')[0]}，觀察今天的「{C.GATES[sg_][2]}」在哪裡出現過。"),
         f"今天的主題 {C.gate_term(sg_)} 落在 {C.center_term(sun_c)}（{C.CENTERS[sun_c]['body']}）。"),
        ("晚上 睡前", "回想今天：哪個時刻感到滿足？哪個時刻感到挫折？各寫一句。",
         f"{C.term(*t['signature'])} 與 {C.term(*t['not_self'])} 是你走在路上與偏離的路標。"),
    ):
        rows.append([_P(f"<b>{when}</b>", s["cell"]), _P(what, s["cell"]), _P(why_, s["cell"])])
    story.append(_table(rows, [70, 270, T.PRINTABLE_WIDTH - 340], s))
    story.append(Spacer(1, 6))
    story.append(_P("<b>【今日覺察提問】</b>", s["h1"]))
    story.append(_box([_P(f"{i}. {q}", s["lead"]) for i, q in enumerate(qs, 1)]
                      + [_P("想寫下來的話，放進 Obsidian 的 life 日記「How I Felt」，明天的回溯頁就會看見它。",
                            s["note"])], T.BG_CARD, T.TEAL))


def _journal_cell(day):
    if not day:
        return "—"
    parts = []
    life = day.get("life") or {}
    if life.get("mood") or life.get("energy"):
        parts.append(f"心情 {life.get('mood') or '—'}・能量 {life.get('energy') or '—'}")
    dream = day.get("dream") or {}
    if dream:
        parts.append(f"夢：{dream.get('emotion') or dream.get('clarity') or '有記錄'}")
    if not parts and life:
        parts.append("有日記")
    return "<br/>".join(parts)


def _diff_cell(d):
    new = ["+" + f"{a}-{b}" for a, b in d.get("new_ch", [])]
    ended = ["−" + f"{a}-{b}" for a, b in d.get("ended_ch", [])]
    if not new and not ended:
        return "延續前日"
    return "　".join(new + ended)


def _page_retro(story, data, date_str, s):
    story.append(PageBreak())
    natal = data["natal"]
    _header(story, "回溯：近 7 日的流日與你",
            "流日走過哪裡、哪些天你特別容易被外界放大；日記來自 Obsidian_Journal（life／dreams）",
            date_str, s)
    journal = data.get("journal") or {}
    rows = [_th(("日期", "流日太陽", "月亮", "被放大的空白中心", "通道變化（較前日）", "日記"), s)]
    for d in data["retro"]:
        rows.append([_P(d["date"][5:], s["cell_c"]),
                     _P(f"<b>{d['sun'][0]}.{d['sun'][1]}</b> {C.GATES[d['sun'][0]][1]}", s["cell"]),
                     _P(f"{d['moon'][0]} {C.GATES[d['moon'][0]][1]}", s["cell"]),
                     _P("、".join(C.CENTERS[c]["zh"] for c in d["conditioned"]) or "—", s["cell"]),
                     _P(_diff_cell(d), s["cell"]),
                     _P(_journal_cell(journal.get(d["date"])), s["cell"])])
    story.append(_table(rows, [44, 96, 72, 110, 110, T.PRINTABLE_WIDTH - 432], s))
    steady = sorted({tuple(c) for d in data["retro"] for c in d.get("steady_ch", [])
                     if all(tuple(c) in {tuple(x) for x in dd["completed"]} for dd in data["retro"])})
    if steady:
        story.append(_P("整週都接通的背景通道（慢行星造成，詳見 P7 長期主題）："
                        + "、".join(_ch_short(c) for c in steady), s["note"]))
    story.append(Spacer(1, 8))

    freq = data.get("retro_conditioned_freq") or {}
    if freq:
        top = list(freq.items())[:3]
        txt = "、".join(f"{C.center_term(c)}（{n} 天）" for c, n in top)
        c0 = top[0][0]
        body = (f"這 7 天流日最常放大你的是 {txt}。如果那幾天特別有「{C.CENTERS[c0]['not_self'][1].rstrip('？')}」"
                f"的感覺，現在可以溫柔地認出來：那是外界的音量。{C.CENTERS[c0]['open']}")
    else:
        body = "這 7 天流日沒有放大你的空白中心——外界相對安靜，你的感受多半就是你自己的。"
    story.append(_box([_P("<b>回溯小結</b>", s["card_h"]), _P(body, s["cell"])], PLUM_TINT, ACCENT))
    story.append(Spacer(1, 8))

    path, seen = [], set()
    for d in data["retro"] + [{"sun": (data["today"]["transit"]["sun"]["gate"], 0)}]:
        g = d["sun"][0]
        if g not in seen:
            seen.add(g)
            path.append(g)
    story.append(_P("<b>【這 7 天的主題軌跡】</b>流日太陽走過的閘門", s["h1"]))
    rows = [_th(("閘門", "具象", "與你"), s)]
    for g in path:
        rows.append([_P(f"<b>{C.gate_term(g)}</b>", s["cell"]), _P(f"「{C.GATES[g][2]}」", s["cell"]),
                     _P("你本命就有的閘門：熟悉的禮物被點亮" if g in natal["gates"]
                        else "集體的課題，你只需要觀察", s["cell"])])
    story.append(_table(rows, [170, 220, T.PRINTABLE_WIDTH - 390], s))
    story.append(Spacer(1, 8))
    story.append(_P("<b>【日記裡的你】</b>", s["h1"]))
    lines = []
    for iso in sorted(journal):
        day = journal[iso]
        life, dream = day.get("life") or {}, day.get("dream") or {}
        bits = []
        for key, label in (("grateful", "感謝"), ("felt", "感受"), ("moment", "值得記住")):
            if life.get(key):
                bits.append(f"{label}：{life[key][0][:60]}")
        if dream.get("images") or dream.get("symbols"):
            sym = dream.get("symbols") or "、".join(dream.get("images")[:2])
            bits.append(f"夢的意象：{str(sym)[:50]}")
        if bits:
            lines.append(f"<b>{iso[5:]}</b>　" + "｜".join(bits[:2]))
    if lines:
        story.append(_box([_P(x, s["cell"]) for x in lines[-7:]], T.BG_CARD, T.TEAL))
    else:
        story.append(_box([_P(
            "這 7 天還沒有 life 或 dreams 日記。只要寫下一則（哪怕一句「How I Felt」或「Grateful For」），"
            "它就會出現在這裡，和流日放在一起回看——你會開始看見哪些感受是你的、哪些是外界的。",
            s["lead"])], T.BG_CARD, T.TEAL))
    if not data.get("journal_connected"):
        story.append(Spacer(1, 3))
        story.append(_P("（本次執行環境未連接日記庫。）", s["note"]))


def _plan_hint(d, natal, shift_dates):
    if d["date"] in shift_dates:
        g = d["sun"][0]
        return f"新主題開始：{C.GATES[g][0]}（{C.GATES[g][1]}）"
    if d["conditioned"]:
        return C.CENTER_REMINDER[d["conditioned"][0]]
    m = d["moon"][0]
    return f"月亮走過「{C.GATES[m][2]}」"


def _page_plan(story, data, date_str, s):
    story.append(PageBreak())
    natal = data["natal"]
    _header(story, "生成計劃：今天與未來 7 日",
            "預先知道流日的天氣，是為了不被它推著走——不是替你排行程", date_str, s)
    _moon_block(story, data, s)
    shifts = data.get("sun_shifts") or []
    if shifts:
        # one box for all shifts (two banners + spacers cost ~25 pt; 2026-12-19 overflow)
        story.append(_box([_P(f"<b>{sh['date'][5:]} 流日太陽換入 {C.gate_term(sh['gate'])}</b>　"
                              f"「{C.GATES[sh['gate']][2]}」", s["cell"]) for sh in shifts], PLUM_TINT, ACCENT))
        story.append(Spacer(1, 4))
    else:
        sp = data["sun_period"]
        story.append(_box([_P(f"未來 7 天流日太陽都在 {C.gate_term(sp['gate'])}（至 {sp['leaves']}）。",
                              s["lead"])], PLUM_TINT, ACCENT))
    story.append(Spacer(1, 6))
    shift_dates = {x["date"] for x in shifts}
    rows = [_th(("日期", "流日太陽", "月亮", "可能被放大", "通道變化（較前日）", "這一天的意象"), s)]
    for d in data["plan"]:
        rows.append([_P(d["date"][5:], s["cell_c"]),
                     _P(f"<b>{d['sun'][0]}.{d['sun'][1]}</b> {C.GATES[d['sun'][0]][1]}", s["cell"]),
                     _P(f"{d['moon'][0]} {C.GATES[d['moon'][0]][1]}", s["cell"]),
                     _P("、".join(C.CENTERS[c]["zh"] for c in d["conditioned"]) or "—", s["cell"]),
                     _P(_diff_cell(d), s["cell"]),
                     _P(_plan_hint(d, natal, shift_dates), s["cell"])])
    # 可能被放大 sized for three centres on one line (2 lines × 7 rows spilled P6, 2026-12-19)
    story.append(_table(rows, [40, 82, 62, 130, 92, T.PRINTABLE_WIDTH - 406], s))
    story.append(Spacer(1, 8))

    t = C.TYPES[natal["type"]]
    a = C.AUTHORITIES[natal["authority"]]
    story.append(_P("<b>【即將到來的主題】具象化</b>", s["h1"]))
    gates = [data["sun_period"]["gate"]] + [x["gate"] for x in shifts]
    for g in gates[:2]:
        c = GATE_CENTER[g]
        story.append(_box([
            _P(f"<b>{C.gate_term(g)}</b>　{C.center_term(c)}・{C.CENTERS[c]['body']}", s["card_h"]),
            _P(f"意象：「{C.GATES[g][2]}」。當生活端出與 {C.GATES[g][0]}（{C.GATES[g][1]}）有關的事，"
               f"不必主動追它——用你的策略 {C.term(*t['strategy'])} 迎接，"
               + ("這是你本命就有的閘門，熟悉的力量會回來。" if g in natal["gates"]
                  else "它是集體的課題，你可以帶著好奇觀察。"), s["cell"]),
        ], T.BG_CARD, ACCENT))
        story.append(Spacer(1, 4))
    story.append(Spacer(1, 4))
    upcoming = sorted({c for d in data["plan"] for c in d["conditioned"]})
    focus = ("、".join(f"{C.center_term(c)}（{C.CENTER_REMINDER[c]}）" for c in upcoming)
             if upcoming else "這週流日很少放大你的空白中心，外界相對安靜")
    story.append(_P("<b>【這一週的生成意圖】</b>", s["h1"]))
    story.append(_box([
        _P(f"<b>一個核心練習：</b>{C.term(*t['strategy'])}。{a['check']}", s["lead"]),
        _P(f"<b>值得預先留意：</b>{focus}。", s["lead"]),
        _P(f"<b>一個想像：</b>一週後的你，因為每天都照著自己的身體做選擇，"
           f"感受到更多 {C.term(*t['signature'])}。那個畫面裡，你在做什麼？", s["lead"]),
    ], T.BG_CARD, T.TEAL))
    story.append(Spacer(1, 8))
    story.append(_box([_P(f"<b>{C.CLOSING}</b>", s["lead"])], TEAL_TINT, T.TEAL))


def _page_method(story, data, date_str, s):
    story.append(PageBreak())
    natal = data["natal"]
    _header(story, "長期主題・方法論", "比每日流日更慢的背景，以及這份報告怎麼算、怎麼寫、怎麼保護你的日記",
            date_str, s)
    themes = data.get("slow_themes") or []
    if themes:
        story.append(_P("<b>【本季長期主題】慢行星停留在哪裡、對你的長期作用</b>", s["h1"]))
        rows = [_th(("星體", "閘門", "停留期間", "與你的關係"), s)]
        for th in themes:
            rel = []
            if th["completes"]:
                rel.append("長期接通 " + "、".join(_ch_short(c) for c in th["completes"]))
            if th["touch"]:
                rel.append("長期喚醒你本命的同一閘門")
            if th["open_center"]:
                rel.append(f"長期放大空白的 {C.CENTERS[th['center']]['zh']}")
            span = (f"{th['since']:%Y-%m-%d}" if th["since"] else "更早") + " ～ " + \
                   (f"{th['until']:%Y-%m-%d}" if th["until"] else "數年後")
            rows.append([_P(C.BODY_ZH[th["body"]], s["cell_c"]), _P(f"<b>{C.gate_term(th['gate'])}</b>", s["cell"]),
                         _P(span, s["cell_c"]), _P("；".join(rel) or "集體背景，不直接牽動你的本命", s["cell"])])
        story.append(_table(rows, [56, 160, 130, T.PRINTABLE_WIDTH - 346], s))
        story.append(_P("慢行星在同一閘門停留數週到數年，是「這一季、這幾年」的背景；被長期接通的通道會讓那份能量"
                        "暫時像本命一樣穩定可用——用得上就用，期滿就回到你本來的樣子。", s["note"]))
        story.append(Spacer(1, 6))
    rows = [_th(("項目", "說明"), s)]
    for k, v in [
        ("星曆", "Swiss Ephemeris（pyswisseph）真實黃經；13 星體：太陽、地球、南北交點（真交點）、月亮、水金火木土天海冥。"),
        ("本命時刻", f"{data['birth_label']}；Design（設計）時刻＝太陽回退 88° 黃經（約出生前 88 天），以二分法求至秒級。"),
        ("曼陀羅", "閘 41 起於寶瓶座 2°（黃經 302°），每閘 5.625°、每爻 0.9375°；閘門 N 對應易經第 N 卦。"),
        ("結構", "36 條通道 × 9 中心；兩端閘門皆被啟動即通道成立。類型：薦骨有定義＝生產者（動力中心連到喉嚨＝顯示生產者）；"
                 "否則動力連喉嚨＝顯示者，其餘投射者；無定義＝反映者。權威依情緒 → 薦骨 → 直覺 → 意志力 → G 的順序判定。"),
        ("流日疊加", "每日 12:00 台北的 13 顆星體與本命合併：只靠流日補上一端的通道＝「暫時接通」；"
                     "本命空白、今日被流日定義的中心＝「被放大」（制約）。"),
        ("用語與引用", "人類圖名詞（類型、權威、中心、閘門與通道的短名稱）採英文原文＋（中文）。"
                       "整段釋義（如 Rave I'Ching 爻辭）受著作權保護，本報告的解讀文字全部為自行撰寫。"),
        ("隱私", "日記只讀 daily/life 與 daily/dreams，不讀 work；本報告只上傳你的私人雲端硬碟，"
                 "不進公開 repo 的 CI 產物與日誌。"),
        ("限制", "人類圖沒有科學實證；本報告是每天一次的結構化自我覺察，價值在於你對自己的觀察與行動。"),
    ]:
        rows.append([_P(f"<b>{k}</b>", s["cell"]), _P(v, s["cell"])])
    story.append(_table(rows, [70, T.PRINTABLE_WIDTH - 70], s))
    story.append(Spacer(1, 8))

    t = C.TYPES[natal["type"]]
    a = C.AUTHORITIES[natal["authority"]]
    g = natal["cross"]["gates"]
    p, d = natal["personality"], natal["design"]
    story.append(_P(f"<b>本命驗證</b>：已與官方人類圖對照，26 個啟動點全部一致（2026-11-29）——"
                    f"{C.term(t['en'], t['zh'])}／{C.term(a['en'], a['zh'])}／"
                    f"{natal['profile'][0]}/{natal['profile'][1]}／{g[0]}/{g[1]} | {g[2]}/{g[3]}；交點採真交點。", s["note"]))
    story.append(Spacer(1, 8))
    story.append(_P("未來：Gemini 額度恢復後，可加上 AI 依「流日 × 本命 × 日記」撰寫的每日敘事；"
                    "目前全部內容由規則與自寫內容庫產生，每天穩定、可重現。", s["note"]))


def generate_incarnation_pdf(filename, data, date_str):
    s = _styles()
    story = []
    _page_today(story, data, date_str, s)
    _page_design(story, data, date_str, s)
    _page_transit(story, data, date_str, s)
    _page_body(story, data, date_str, s)
    _page_retro(story, data, date_str, s)
    _page_plan(story, data, date_str, s)
    _page_method(story, data, date_str, s)
    doc = new_doc(filename, title="Incarnation Intelligence 靈魂回溯與生成計劃",
                  subject="Human Design daily transit x natal reflection")
    doc.build(story, onFirstPage=footer_factory(DISCLAIMER, _PAGE_TOTAL),
              onLaterPages=footer_factory(DISCLAIMER, _PAGE_TOTAL))
    return filename
