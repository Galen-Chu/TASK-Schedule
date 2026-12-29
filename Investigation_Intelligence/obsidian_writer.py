#!/usr/bin/env python3
"""Investigation Intelligence — Obsidian markdown note + JSON digest.

Same contract as the other reports (core.obsidian_writer): the markdown is
for reading in the vault, the JSON digest is what downstream consumers
(future Financial feedback, agents) read instead of parsing the PDF.
Missing readings stay null — never a sample value.
"""
import os
import sys

_REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if _REPO_ROOT not in sys.path:
    sys.path.insert(0, _REPO_ROOT)

from core.data.twse_history import SECTOR_GROUPS
from core.obsidian_writer import digest_meta, write_json_note, write_note

_BASE = "{date}_Investigation_Intelligence_台股技術趨勢日報"


def _trend_json(t):
    return None if not t else {"key": t["key"], "label": t["label"], "total": t["total"],
                               "votes": t["votes"]}


def build_digest(data, date_str):
    d = data or {}
    m = d.get("market") or {}
    tm = m.get("timing")
    light, headline = m.get("entry") or ("neutral", "數據待補")
    sectors = []
    for x in d.get("sectors") or []:
        lead = x.get("leader") or {}
        lt = lead.get("timing")
        sl, sh = x.get("entry") or ("neutral", "數據待補")
        sectors.append({
            "name": x["name"], "group": x["group"],
            "close": x.get("close"), "chg1": x.get("chg1"), "ret5": x.get("ret5"),
            "ret20": x.get("ret20"), "rs20": x.get("rs20"),
            "turnover": x.get("turnover"), "turnover_share": x.get("turnover_share"),
            "vol_ratio": x.get("vol_ratio"), "ma_arr": x.get("ma_arr"),
            "macd_state": x.get("macd_state"),
            "trend": _trend_json(x.get("trend")), "trend_prev": _trend_json(x.get("trend_prev")),
            "leader": {"code": lead.get("code"), "name": lead.get("name"), "cap": lead.get("cap"),
                       "k": (lt or {}).get("k"), "d": (lt or {}).get("d"),
                       "zone": (lt or {}).get("zone"), "cross": (lt or {}).get("cross")},
            "entry": {"light": sl, "headline": sh},
        })
    now = m.get("now") or {}
    return {
        "meta": digest_meta("twstock", date_str, d.get("_source")),
        "sample": bool(d.get("_sample")),
        "as_of": d.get("as_of"),
        "market": {
            "entry": {"light": light, "headline": headline},
            "trend": _trend_json(m.get("trend")),
            "trend_prev": _trend_json(m.get("trend_prev")),
            "timing": None if not tm else {"k": round(tm["k"], 1), "d": round(tm["d"], 1),
                                           "zone": tm["zone"], "cross": tm["cross"]},
            "indicators": {k: now.get(k) for k in (
                "close", "chg_pct", "ret5", "ret20", "ma5", "ma20", "ma60", "ma120", "ma240",
                "bias20", "bias60", "dif", "dea", "osc", "turnover", "turnover_ma20", "vol_ratio")},
            "ma_arr": m.get("ma_arr"), "macd_state": m.get("macd_state"),
        },
        "breadth": d.get("breadth"),
        "backtest": d.get("backtest"),
        "leaders_as_of": d.get("leaders_as_of"),
        "sectors": sectors,
        # additive (2026-12-17): chips, key levels, breadth trend — schema_version unchanged
        "chips": None if not d.get("chips") else {
            k: d["chips"].get(k) for k in ("date", "foreign_5", "foreign_20", "trust_20", "foreign_streak",
                                           "foreign_streak_buy", "margin_date", "margin_chg5", "margin_chg20",
                                           "margin_amt")} | {"today": d["chips"].get("today")},
        "levels": (m.get("levels") or {}).get("rows"),
        "breadth_history": (d.get("breadth_history") or [])[-20:],
    }


def _fmt(val, suffix="", default="待補"):
    return default if val is None else f"{val}{suffix}"


def _md(data, date_str):
    d = data or {}
    m = d.get("market") or {}
    now = m.get("now") or {}
    t, tm = m.get("trend"), m.get("timing")
    light, headline = m.get("entry") or ("neutral", "數據待補")
    icon = {"buy": "🟢", "hold": "🟡", "sell": "🔴"}.get(light, "⚪")
    b = d.get("breadth") or {}
    lines = [
        "---",
        f"date: {date_str}",
        "report: Investigation Intelligence 台股技術趨勢日報",
        f"as_of: {d.get('as_of') or ''}",
        f"trend: {t['label'] if t else '待補'}",
        f"trend_score: {t['total'] if t else 'null'}",
        f"entry: {headline}",
        f"sample: {'true' if d.get('_sample') else 'false'}",
        "tags: [report/twstock, finance/taiwan]",
        "---",
        "",
        f"# 台股技術趨勢日報 {date_str}",
        "",
        f"> {icon} **今日評估：{headline}**（資料截至 {d.get('as_of') or '—'} 收盤）",
        "",
        f"- 加權指數 {_fmt(now.get('close'))}（日 {_fmt(now.get('chg_pct'), '%')}｜20 日 {_fmt(now.get('ret20'), '%')}）",
        f"- 趨勢：**{t['label']}**（六項投票 {t['total']:+d}/6）" if t else "- 趨勢：待補",
        (f"- KD：{tm['k']:.0f}/{tm['d']:.0f}（{tm['zone_label']}）" if tm else "- KD：待補"),
        f"- 均線：{m.get('ma_arr') or '待補'}｜MACD：{m.get('macd_state') or '待補'}",
        f"- 成交金額 {_fmt(now.get('turnover'), ' 億')}（量比 {_fmt(now.get('vol_ratio'), 'x')}）",
        f"- 類股分布：多頭 {b.get('bull', 0)}／盤整 {b.get('range', 0)}／空頭 {b.get('bear', 0)}",
        "",
    ]
    by_name = {x["name"]: x for x in d.get("sectors") or []}
    for gname, names in SECTOR_GROUPS:
        lines += [f"## {gname}", "", "| 類股 | 20日% | 均線 | MACD | 趨勢 | 評估 |",
                  "|---|---|---|---|---|---|"]
        for n in names:
            x = by_name.get(n)
            if not x:
                continue
            tr = x.get("trend")
            lines.append(f"| {n} | {_fmt(x.get('ret20'))} | {x.get('ma_arr') or '待補'} | {x.get('macd_state') or '待補'} | "
                         f"{(tr['label'] + ' ' + format(tr['total'], '+d')) if tr else '待補'} | "
                         f"{(x.get('entry') or ('', '待補'))[1]} |")
        lines.append("")
    lines.append("*技術指標具落後性，僅供研究參考，不構成投資建議。*")
    return "\n".join(lines) + "\n"


def write_obsidian_note(data, output_dir, date_str):
    base = _BASE.format(date=date_str)
    write_json_note(output_dir, base + ".json", build_digest(data, date_str))
    return write_note(output_dir, base + ".md", _md(data, date_str))
