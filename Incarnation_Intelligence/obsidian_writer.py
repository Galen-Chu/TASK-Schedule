#!/usr/bin/env python3
"""Incarnation Intelligence — markdown note + JSON digest.

Written under the public ``output/obsidian_vault/`` —「私人但可公開」
(Galen 2026-12-11): they ride the daily-notes artifact into
Obsidian_Library ``raw/reports/{date}/``. Neither file contains journal
text: the JSON digest carries chart facts + ``journal_days`` counts only
(pinned by tests/test_incarnation.py); the markdown renders natal/transit
facts and the forward 7-day plan (the journal retrospective lives only in
the private PDF → Drive).
"""
import os
import sys

_REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if _REPO_ROOT not in sys.path:
    sys.path.insert(0, _REPO_ROOT)

from core.obsidian_writer import digest_meta, write_json_note, write_note
from Incarnation_Intelligence import content as C

_BASE = "{date}_Incarnation_Intelligence_靈魂回溯與生成計劃"


def build_digest(data, date_str):
    natal, today = data["natal"], data["today"]
    return {
        "meta": digest_meta("incarnation", date_str, data.get("_source")),
        "natal": {
            "type": natal["type"], "authority": natal["authority"],
            "definition": natal["definition"], "profile": list(natal["profile"]),
            "cross": {"angle": natal["cross"]["angle"], "gates": list(natal["cross"]["gates"])},
            "centers": natal["centers"], "open_centers": natal["open_centers"],
            "channels": [list(c) for c in natal["channels"]],
        },
        "today": {
            "sun": [today["transit"]["sun"]["gate"], today["transit"]["sun"]["line"]],
            "earth": [today["transit"]["earth"]["gate"], today["transit"]["earth"]["line"]],
            "conditioned_open_centers": today["conditioned_open_centers"],
            "completed_channels": [list(c) for c in today["completed_channels"]],
            "collective_channels": [list(c) for c in today["collective_channels"]],
            "natal_gates_touched": today["natal_gates_touched"],
        },
        "sun_period": data["sun_period"],
        "sun_shifts": data["sun_shifts"],
        "retro_conditioned_freq": data["retro_conditioned_freq"],
        "journal_days": len(data.get("journal") or {}),       # count only, no text
        # additive (2026-12-17): chart facts only — still no journal text
        "moon_timeline": [{k: sg[k] for k in ("from", "to", "gate", "center", "open_center", "touch")}
                          | {"completes": [list(c) for c in sg["completes"]]} for sg in data.get("moon_timeline") or []],
        "slow_themes": [{"body": t["body"], "gate": t["gate"], "since": str(t["since"]), "until": str(t["until"]),
                         "completes": [list(c) for c in t["completes"]], "touch": t["touch"]}
                        for t in data.get("slow_themes") or []],
    }


def _md(data, date_str):
    natal, today = data["natal"], data["today"]
    t = C.TYPES[natal["type"]]
    a = C.AUTHORITIES[natal["authority"]]
    sg, eg = today["transit"]["sun"]["gate"], today["transit"]["earth"]["gate"]
    cond = today["conditioned_open_centers"]
    lines = [
        "---", f"date: {date_str}", "report: Incarnation Intelligence 靈魂回溯與生成計劃",
        f"sun_gate: {sg}", f"earth_gate: {eg}",
        f"conditioned: [{', '.join(cond)}]", "tags: [report/incarnation, human-design]", "---", "",
        f"# 靈魂回溯與生成計劃 {date_str}", "",
        f"> 今日流日主題：太陽 {C.gate_term(sg)} × 地球 {C.gate_term(eg)}", "",
        f"- 被放大的空白中心：{'、'.join(C.center_term(c) for c in cond) or '無'}",
        f"- 暫時接通：{'、'.join(C.channel_term(c) for c in today['completed_channels']) or '無'}",
        f"- 回到權威：{a['check']}",
        f"- 策略：{C.term(*t['strategy'])}", "",
        "## 未來 7 日", "",
    ]
    for d in data["plan"]:
        lines.append(f"- {d['date']}：太陽 {d['sun'][0]}.{d['sun'][1]}"
                     f"｜放大 {'、'.join(C.CENTERS[c]['zh'] for c in d['conditioned']) or '—'}")
    lines += ["", f"*{C.CLOSING}*"]
    return "\n".join(lines) + "\n"


def write_obsidian_note(data, output_dir, date_str):
    base = _BASE.format(date=date_str)
    write_json_note(output_dir, base + ".json", build_digest(data, date_str))
    return write_note(output_dir, base + ".md", _md(data, date_str))
