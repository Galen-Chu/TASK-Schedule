"""Shared shape-drawn charts and maps for every report (ReportLab vector).

Plain ReportLab shapes instead of the chart widgets or matplotlib: zero new
dependencies, the report's own CJK font, vector output (~0.1 s per page,
tiny PDFs — measured 2026-11-29 for the global_innovation evaluation).

Data-mark colour rules (dataviz method; run the validator before changing):

* ``CAT`` — categorical palette for identity, assigned in FIXED order by
  meaning, never cycled. Validated light-mode on #FAF9F6: all checks pass;
  contrast is weak for aqua/yellow/magenta, so every categorical chart MUST
  ship a legend and/or a table view (never colour alone).
  The brand ramps (teal/amber/coral/sage/plum) FAIL as a categorical set
  (chroma floor + protan separation) — keep them for chrome only.
* ``EMPH`` — the one highlighted series; context series are grays.
* ``DIV_POS`` / ``DIV_NEG`` — diverging poles (warm/cool) around a neutral 0.
* One axis per chart — never dual-axis; two measures → two charts.
"""
import json
import math
import os

from reportlab.graphics.shapes import Circle, Drawing, Line, PolyLine, Polygon, Rect, String
from reportlab.lib import colors

from core import design_tokens as T
from core.fonts import FONT_CJK

HEX = colors.HexColor
CAT = {  # slot order fixed (validated sequence)
    "blue": HEX("#2a78d6"), "orange": HEX("#eb6834"), "aqua": HEX("#1baf7a"),
    "yellow": HEX("#eda100"), "magenta": HEX("#e87ba4"), "green": HEX("#008300"),
    "violet": HEX("#6250d6"),
}
EMPH = CAT["orange"]
GRAYS = [HEX("#C7CDD9"), HEX("#9CA3AF"), HEX("#6B7280"), HEX("#4B5566")]
DIV_POS, DIV_NEG = HEX("#e34948"), HEX("#2a78d6")
GRID = HEX("#E5E1D8")
SURFACE = HEX("#FAF9F6")
OCEAN, LAND, COAST = HEX("#EEF3F6"), HEX("#E2DED4"), HEX("#CFC9BC")
STATUS_HEX = {"normal": "#4B5566", "high": "#B9791C", "extreme": "#D64545"}
STATUS_ICON = {"normal": "○", "high": "▲", "extreme": "◆"}

_GEO = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data", "geo")


def nice_ticks(lo, hi, n=4):
    if hi <= lo:
        hi = lo + 1
    raw = (hi - lo) / n
    mag = 10 ** math.floor(math.log10(raw))
    step = next(m * mag for m in (1, 2, 2.5, 5, 10) if m * mag >= raw)
    v, out = math.floor(lo / step) * step, []
    while v < hi + step * 0.999:
        out.append(round(v, 10))
        v += step
    return out


def _txt(d, x, y, s, size=6.5, color=None, anchor="start"):
    d.add(String(x, y, s, fontName=FONT_CJK, fontSize=size, fillColor=color or T.TEXT_MUTED,
                 textAnchor=anchor))


def no_data(width, height, msg="數據待補"):
    d = Drawing(width, height)
    d.add(Rect(0, 0, width, height, fillColor=T.BG_CARD, strokeColor=GRID, strokeWidth=0.5))
    _txt(d, width / 2, height / 2 - 3, msg, size=8, anchor="middle")
    return d


# ---- time series ----------------------------------------------------------------------
def ts_panel(width, height, n, lines=(), bars=None, band=None, refs=(), x_labels=None,
             title="", unit="", fmt="{:,.1f}", zero=False, end_labels=True, vmarks=()):
    """One-axis time-series panel on a shared index 0..n-1.

    lines  = [(name, values, color, width)]  (None gaps break the line)
    bars   = (name, values, pos_color, neg_color)
    band   = (lo_values, hi_values, color)    shaded range (e.g. climatology)
    refs   = [(value, label)]                 dashed threshold lines
    vmarks = [(index, label)]                 vertical event markers (e.g. breaks)
    """
    vals = [v for _, vs, _, _ in lines for v in vs if v is not None]
    if bars:
        vals += [v for v in bars[1] if v is not None]
    if band:
        vals += [v for v in band[0] + band[1] if v is not None]
    vals += [r[0] for r in refs] + ([0] if zero else [])
    if not vals or n < 2:
        return no_data(width, height)
    d = Drawing(width, height)
    left, right, bottom, top = 40, 62 if end_labels else 8, 14, 16
    pw, ph = width - left - right, height - bottom - top
    lo, hi = min(vals), max(vals)
    pad = (hi - lo) * 0.06 or abs(hi) * 0.02 or 1
    floor = lo - pad
    if lo >= 0 and (zero or floor < 0):       # non-negative data never gets a negative axis
        floor = 0 if zero else max(0.0, floor)
    ticks = nice_ticks(floor, hi + pad)
    if lo >= 0 and ticks[0] < 0:
        ticks = [t for t in ticks if t >= 0] or [0, hi]
    y0, y1 = ticks[0], ticks[-1]

    def X(i):
        return left + (i + 0.5) * pw / n

    def Y(v):
        return bottom + (v - y0) / (y1 - y0) * ph
    for tv in ticks:
        d.add(Line(left, Y(tv), left + pw, Y(tv), strokeColor=GRID, strokeWidth=0.4))
        _txt(d, left - 3, Y(tv) - 2.4, fmt.format(tv), anchor="end")
    for i, lab in (x_labels or {}).items():
        _txt(d, X(i), 2, lab, anchor="middle")
    if band:
        blo, bhi, bcol = band
        top_pts = [(X(i), Y(v)) for i, v in enumerate(bhi) if v is not None]
        bot_pts = [(X(i), Y(v)) for i, v in enumerate(blo) if v is not None]
        if len(top_pts) > 2:
            d.add(Polygon([c for p in top_pts + bot_pts[::-1] for c in p], fillColor=bcol,
                          strokeColor=None))
    if bars:
        _, bv, pc, nc = bars
        bw = pw / n * 0.72
        base = Y(max(y0, min(0, y1)))
        for i, v in enumerate(bv):
            if v is None:
                continue
            y = Y(v)
            d.add(Rect(X(i) - bw / 2, min(base, y), max(bw, 0.5), abs(y - base) or 0.3,
                       fillColor=pc if v >= 0 else nc, strokeColor=None))
    for rv, rl in refs:
        d.add(Line(left, Y(rv), left + pw, Y(rv), strokeColor=T.INK, strokeWidth=0.7,
                   strokeDashArray=[3, 2]))
        _txt(d, left + pw + 3, Y(rv) - 2.4, rl, color=T.INK)
    for vi, vl in vmarks:
        d.add(Line(X(vi), bottom, X(vi), bottom + ph, strokeColor=CAT["violet"], strokeWidth=0.9))
        _txt(d, X(vi) + 2, bottom + ph - 8, vl, color=CAT["violet"])
    ends = []
    for name, vs, color, w in lines:
        seg, last = [], None
        for i, v in enumerate(list(vs) + [None]):
            if v is None:
                if len(seg) >= 4:
                    d.add(PolyLine(seg, strokeColor=color, strokeWidth=w))
                seg = []
            else:
                seg += [X(i), Y(v)]
                last = (i, v)
        if last and end_labels and name:
            ends.append([Y(last[1]), name, color, w])
    ends.sort()
    for i in range(1, len(ends)):                        # de-collide end labels
        ends[i][0] = max(ends[i][0], ends[i - 1][0] + 8.5)
    for y, name, color, w in ends:
        _txt(d, left + pw + 3, y - 2.4, name, color=T.INK if w >= 1.6 else T.TEXT_SUB)
    head = title + (f"（{unit}）" if unit else "")
    _txt(d, left, height - 10, head, size=7.6, color=T.NAVY)
    return d


def sparkline(values, w, h, kind="line", ref=None, color=None):
    """kind: line | bars | diverging. Last point marked on lines."""
    vals = [v for v in values if v is not None]
    if len(vals) < 2:
        return no_data(w, h, "待補")
    d = Drawing(w, h)
    lo, hi = min(vals + ([ref] if ref is not None else [])), max(vals + ([ref] if ref is not None else []))
    if kind == "diverging":
        m = max(abs(lo), abs(hi)) or 1
        lo, hi = -m, m
    span = (hi - lo) or 1

    def Y(v):
        return 2 + (v - lo) / span * (h - 4)
    n = len(values)
    if ref is not None:
        d.add(Line(0, Y(ref), w, Y(ref), strokeColor=T.TEXT_MUTED, strokeWidth=0.5, strokeDashArray=[2, 2]))
    if kind in ("bars", "diverging"):
        bw = w / n
        base = Y(0) if lo <= 0 <= hi else Y(lo)
        for i, v in enumerate(values):
            if v is None:
                continue
            col = (DIV_POS if v > 0 else DIV_NEG) if kind == "diverging" else (color or CAT["violet"])
            y = Y(v)
            d.add(Rect(i * bw + 0.3, min(base, y), max(0.6, bw - 0.6), abs(y - base) or 0.4,
                       fillColor=col, strokeColor=None))
    else:
        pts = [c for i, v in enumerate(values) if v is not None for c in ((i / (n - 1)) * (w - 3), Y(v))]
        d.add(PolyLine(pts, strokeColor=color or EMPH, strokeWidth=1.4))
        d.add(Circle(pts[-2], pts[-1], 2, fillColor=color or EMPH, strokeColor=SURFACE, strokeWidth=0.8))
    return d


def hbars(labels, values, width, row_h=11, unit="", title="", ref=None, ref_label="",
          pos=None, neg=None, value_fmt="{:+.1f}"):
    n = max(1, len(labels))
    top, bottom, left, right = 16, 10, 86, 46
    height = top + bottom + n * row_h
    d = Drawing(width, height)
    vals = [v for v in values if v is not None] + [0] + ([ref] if ref is not None else [])
    lo, hi = min(vals), max(vals)
    span = (hi - lo) or 1
    gutter = 34 if lo < 0 else 0
    lo, hi = lo - span * 0.04, hi + span * 0.04
    pw = width - left - right - gutter

    def X(v):
        return left + gutter + (v - lo) / (hi - lo) * pw
    _txt(d, left, height - 10, title, size=7.6, color=T.NAVY)
    x0 = X(0)
    d.add(Line(x0, bottom, x0, height - top + 2, strokeColor=T.TEXT_MUTED, strokeWidth=0.5))
    for r, (lab, v) in enumerate(zip(labels, values)):
        yc = height - top - (r + 0.5) * row_h
        _txt(d, left - 4, yc - 2.5, lab, size=7, color=T.TEXT_BODY, anchor="end")
        if v is None:
            _txt(d, x0 + 3, yc - 2.5, "待補")
            continue
        x1 = X(v)
        d.add(Rect(min(x0, x1), yc - row_h * 0.33, abs(x1 - x0) or 0.4, row_h * 0.66,
                   fillColor=(pos or CAT["blue"]) if v >= 0 else (neg or EMPH), strokeColor=None))
        _txt(d, max(x0, x1) + 3 if v >= 0 else min(x0, x1) - 3, yc - 2.5, value_fmt.format(v) + unit,
             color=T.TEXT_SUB, anchor="start" if v >= 0 else "end")
    if ref is not None:
        xr = X(ref)
        d.add(Line(xr, bottom, xr, height - top + 2, strokeColor=T.NAVY, strokeWidth=0.8,
                   strokeDashArray=[3, 2]))
        _txt(d, xr + 2, 1, ref_label, color=T.NAVY)
    return d


def legend(items, width, size=7):
    """items = [(kind, color, label)], kind ∈ dot | ring | line | dash | square."""
    d = Drawing(width, 14)
    x = 0
    for kind, color, label in items:
        if kind == "dot":
            d.add(Circle(x + 4, 7, 3, fillColor=color, strokeColor=None))
        elif kind == "ring":
            d.add(Circle(x + 4, 7, 4, fillColor=None, strokeColor=color, strokeWidth=0.9))
        elif kind == "square":
            d.add(Rect(x, 3.5, 8, 7, fillColor=color, strokeColor=None))
        else:
            d.add(Line(x, 7, x + 9, 7, strokeColor=color, strokeWidth=1.6,
                       strokeDashArray=[3, 2] if kind == "dash" else None))
        _txt(d, x + 12, 4.5, label, size=size, color=T.TEXT_SUB)
        x += 22 + len(label) * size * 0.95
    return d


def stripes(values, labels, width, height=70, title=""):
    """'Warming stripes': one bar per period, diverging blue↔red around the
    series mean (neutral gray midpoint)."""
    vals = [v for v in values if v is not None]
    if len(vals) < 2:
        return no_data(width, height)
    d = Drawing(width, height)
    left, bottom, top = 4, 12, 14
    pw, ph = width - 2 * left, height - bottom - top
    mid = sum(vals) / len(vals)
    span = max(abs(max(vals) - mid), abs(min(vals) - mid)) or 1
    gray = (0.85, 0.85, 0.85)
    pos, neg = DIV_POS.rgb(), DIV_NEG.rgb()
    bw = pw / len(values)
    for i, v in enumerate(values):
        if v is None:
            continue
        k = min(1.0, abs(v - mid) / span)
        tgt = pos if v >= mid else neg
        col = colors.Color(*[g + (t - g) * k for g, t in zip(gray, tgt)])
        d.add(Rect(left + i * bw, bottom, bw + 0.2, ph, fillColor=col, strokeColor=None))
    for i, lab in labels.items():
        _txt(d, left + (i + 0.5) * bw, 2, lab, anchor="middle")
    _txt(d, left, height - 10, title, size=7.6, color=T.NAVY)
    return d


# ---- maps -------------------------------------------------------------------------------
_A1, _A2, _A3, _A4, _M = 1.340264, -0.081106, 0.000893, 0.003796, math.sqrt(3) / 2
_XMAX, _YMAX = 2.7066, 1.3173


def equal_earth(lon, lat):
    """Equal Earth projection (Šavrič, Patterson & Jenny 2018) → unit plane."""
    lam, phi = math.radians(lon), math.radians(lat)
    th = math.asin(_M * math.sin(phi))
    t2 = th * th
    t6 = t2 ** 3
    x = lam * math.cos(th) / (_M * (_A1 + 3 * _A2 * t2 + t6 * (7 * _A3 + 9 * _A4 * t2)))
    y = th * (_A1 + _A2 * t2 + t6 * (_A3 + _A4 * t2))
    return x, y


def _rings(name):
    with open(os.path.join(_GEO, name), encoding="utf-8") as f:
        return json.load(f)["rings"]


def world_map(width, points=(), numbered=()):
    """points   = [(lon, lat, radius, fill_or_None, stroke_or_None)]
    numbered = [(lon, lat, number, fill)]  — ringed markers with a number
    Overlapping numbered markers are nudged apart (min 11 pt)."""
    height = width * _YMAX / _XMAX

    def P(lon, lat):
        x, y = equal_earth(lon, lat)
        return (x / _XMAX + 1) / 2 * width, (y / _YMAX + 1) / 2 * height
    d = Drawing(width, height)
    edge = [P(-180, la) for la in range(-90, 91, 2)] + [P(180, la) for la in range(90, -91, -2)]
    d.add(Polygon([c for p in edge for c in p], fillColor=OCEAN, strokeColor=None))
    for la in (-60, -30, 0, 30, 60):
        d.add(PolyLine([c for lo in range(-180, 181, 5) for c in P(lo, la)],
                       strokeColor=HEX("#DCE4EA"), strokeWidth=0.4))
    for ring in _rings("world_land_110m.json"):
        d.add(Polygon([c for lo, la in ring for c in P(lo, la)], fillColor=LAND, strokeColor=COAST,
                      strokeWidth=0.3))
    for lon, lat, r, fill, stroke in points:
        x, y = P(lon, lat)
        d.add(Circle(x, y, r, fillColor=fill, strokeColor=stroke or SURFACE,
                     strokeWidth=0.6 if fill is None else 0.8))
    placed = []
    for lon, lat, num, fill in numbered:
        x, y = P(lon, lat)
        for _ in range(12):
            clash = [p for p in placed if (p[0] - x) ** 2 + (p[1] - y) ** 2 < 121]
            if not clash:
                break
            y += 11 if y < height - 12 else -11
        placed.append((x, y))
        d.add(Circle(x, y, 5.4, fillColor=fill, strokeColor=T.INK, strokeWidth=0.9))
        _txt(d, x, y - 2.3, str(num), size=6.2, color=colors.white, anchor="middle")
    return d


def heatmap_world(width, cells, step, lim, title="", unit="°C"):
    """Gridded field on Equal Earth: each (lon, lat, value) cell is a
    projected quad, diverging blue↔gray↔red clamped at ±lim (gray = 0, the
    diverging rule), land drawn on top with a coast line, colour bar above."""
    height = width * _YMAX / _XMAX

    def P(lon, lat):
        x, y = equal_earth(max(-180, min(180, lon)), max(-90, min(90, lat)))
        return (x / _XMAX + 1) / 2 * width, (y / _YMAX + 1) / 2 * height

    def col(v):
        k = max(-1.0, min(1.0, v / lim))
        g = (0.88, 0.88, 0.88)
        tgt = DIV_POS.rgb() if k > 0 else DIV_NEG.rgb()
        return colors.Color(*[x + (t - x) * abs(k) for x, t in zip(g, tgt)])

    d = Drawing(width, height + 30)
    edge = [P(-180, la) for la in range(-90, 91, 2)] + [P(180, la) for la in range(90, -91, -2)]
    d.add(Polygon([c for p in edge for c in p], fillColor=OCEAN, strokeColor=None))
    h = step / 2
    for lon, lat, v in cells:
        q = [P(lon - h, lat - h), P(lon + h, lat - h), P(lon + h, lat + h), P(lon - h, lat + h)]
        c = col(v)
        d.add(Polygon([z for p in q for z in p], fillColor=c, strokeColor=c, strokeWidth=0.25))
    for ring in _rings("world_land_110m.json"):
        d.add(Polygon([c for lo, la in ring for c in P(lo, la)], fillColor=LAND, strokeColor=T.INK,
                      strokeWidth=0.3))
    bx, bw = width - 250, 240
    for i in range(48):
        v = -lim + (i + 0.5) * 2 * lim / 48
        d.add(Rect(bx + i * bw / 48, height + 16, bw / 48 + 0.2, 7, fillColor=col(v), strokeColor=None))
    for v in (-lim, -lim / 2, 0, lim / 2, lim):
        _txt(d, bx + (v + lim) / (2 * lim) * bw, height + 7, f"{v:+g}" if v else "0", anchor="middle")
    _txt(d, bx + bw + 4, height + 16, unit)
    _txt(d, 0, height + 17, title, size=7.6, color=T.NAVY)
    return d


def taiwan_map(width, height, points=()):
    """points = [(lon, lat, fill, label[, side])] on a 119.2–122.3E / 21.8–25.4N
    frame; side 'left' puts the label left of the marker (de-clutters
    neighbouring city / river markers)."""
    lon0, lon1, lat0, lat1 = 119.2, 122.3, 21.8, 25.4
    kx = width / (lon1 - lon0)
    ky = height / (lat1 - lat0)
    k = min(kx, ky / 1.1)

    def P(lon, lat):
        return (lon - lon0) * k + (width - (lon1 - lon0) * k) / 2, (lat - lat0) * k * 1.1

    d = Drawing(width, height)
    d.add(Rect(0, 0, width, height, fillColor=OCEAN, strokeColor=None))
    for ring in _rings("taiwan_50m.json"):
        d.add(Polygon([c for lo, la in ring for c in P(lo, la)], fillColor=LAND, strokeColor=COAST,
                      strokeWidth=0.5))
    for pt in points:
        lon, lat, fill, label = pt[:4]
        left = len(pt) > 4 and pt[4] == "left"
        x, y = P(lon, lat)
        d.add(Circle(x, y, 3.6 if left else 4.2, fillColor=fill, strokeColor=SURFACE, strokeWidth=1))
        _txt(d, x - 6 if left else x + 6, y - 2.4, label, size=6.6, color=T.INK,
             anchor="end" if left else "start")
    return d
