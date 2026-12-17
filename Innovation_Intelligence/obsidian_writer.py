#!/usr/bin/env python3
"""Innovation Intelligence — markdown note + JSON digest (public)."""
import os
import sys

_REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if _REPO_ROOT not in sys.path:
    sys.path.insert(0, _REPO_ROOT)

from core.obsidian_writer import digest_meta, write_json_note, write_note

_BASE = "{date}_Innovation_Intelligence_全球生態脈動與轉折報告"


def _v(d, *path):
    cur = d
    for p in path:
        cur = cur.get(p) if isinstance(cur, dict) else None
        if cur is None:
            return None
    return cur


def build_digest(data, date_str):
    t, co, en = data.get("temp") or {}, data.get("co2") or {}, data.get("enso") or {}
    ice = {k: ({"extent": data[k]["latest"][1], "anom": round(data[k]["anom"], 3), "z": round(data[k]["z"], 2),
                "record": data[k]["record"]} if data.get(k) else None) for k in ("ice_n", "ice_s")}
    return {
        "meta": digest_meta("innovation", date_str, data.get("_source")),
        "indicators": {
            "temp_c_preindustrial": t.get("latest", [None, None])[1],
            "temp_365d_mean": _v(t, "cross15", "running_mean"),
            "co2_ppm": co.get("latest", [None, None])[1], "co2_yoy": co.get("yoy"),
            "oni": (en.get("latest") or [None, None, None])[2], "enso_phase": en.get("phase"),
            "sea_ice": ice,
        },
        "signals": [{"kind": k, "indicator": a, "detail": b, "status": st} for k, a, b, st in data.get("signals") or []],
        "changes_since": data.get("changes_since"),
        "changes": [{"kind": k, "text": x} for k, x in data.get("changes") or []],
        "events": {
            "gdacs": [{k: g[k] for k in ("type", "alert", "country", "from", "to", "lon", "lat")}
                      for g in data.get("gdacs") or []],
            "quakes_m6": [q for q in data.get("quakes") or [] if q["mag"] >= 6],
        },
        "taiwan": {"rivers": {k: {"today": r["today"], "p99": r["p99"], "status": r["status"]}
                              for k, r in (data.get("tw_rivers") or {}).items()}},
        "sandbox": {k: [{x: r[x] for x in ("policy", "score", "hit_rate", "mean_delay", "false_alarms_per_decade",
                                           "alarm_recent")} for r in task["rows"]]
                    for k, task in (data.get("sandbox") or {}).items()},
        "sources_missing": data.get("sources_missing") or [],
        # additive (2026-12-17)
        "taiwan_climate": None if not data.get("tw_climate") else {
            k: data["tw_climate"].get(k) for k in ("as_of", "point", "temp_anom_30", "temp_anom_90", "precip_30",
                                                   "precip_pct_30", "precip_90", "precip_pct_90", "annual_anom_last")},
        "trajectory": data.get("trajectory") or [],
    }


def _md(data, date_str):
    lines = ["---", f"date: {date_str}", "report: Innovation Intelligence 全球生態脈動與轉折報告",
             "tags: [report/global-innovation, earth-system]", "---", "",
             f"# 全球生態脈動與轉折報告 {date_str}", "", "## 比昨天多了什麼", ""]
    lines += [f"- {x}" for _, x in data.get("changes") or []]
    lines += ["", "## 轉折訊號", ""]
    lines += [f"- **{k}**｜{a}：{b}" for k, a, b, _ in data.get("signals") or []]
    lines += ["", "*公開地球系統資料與自動化偵測，非預測。*"]
    return "\n".join(lines) + "\n"


def write_obsidian_note(data, output_dir, date_str):
    base = _BASE.format(date=date_str)
    write_json_note(output_dir, base + ".json", build_digest(data, date_str))
    return write_note(output_dir, base + ".md", _md(data, date_str))
