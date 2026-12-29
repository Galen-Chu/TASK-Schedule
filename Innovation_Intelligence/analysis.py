"""Assemble the 全球生態脈動與轉折報告 dataset.

``collect(today)`` fetches every source (each independently fail-visible),
``build(raw, today)`` computes indicators / turning points / sandbox scores,
``diff_with_previous`` produces the 「比昨天多了什麼」 list from the stored
snapshot of the previous run (data/global_innovation/state.json, committed
by CI like the other stores; written only when the report date is today so
tests and back-dated runs never pollute it).
"""
import datetime
import json
import logging
import os
import statistics

from core.data import earth as E
from Innovation_Intelligence import detect as Dt
from Innovation_Intelligence import sandbox as Sb

log = logging.getLogger("global_innovation")
_REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def state_path():
    d = os.environ.get("GI_STATE_DIR") or os.path.join(_REPO, "data", "global_innovation")
    return os.path.join(d, "state.json")


# ---- fetch -----------------------------------------------------------------------------------
def _owid(key):
    from core.data.macro_cache import cached
    return cached(key, 30, lambda: E.parse_owid(E.fetch(key)) or None)


def collect(today):
    """Every source is isolated: one failure (of any exception type) only
    blanks its own panels — it can never sink the other 18."""
    jobs = {key: (lambda k=key: E.fetch(k))
            for key in ("era5", "co2", "ch4", "seaice_n", "seaice_s", "oni", "sstoi", "ao")}
    jobs.update({key: (lambda k=key: E._json(E.fetch(k)))
                 for key in ("kp", "quakes", "gdacs", "eonet", "coral")})
    jobs["sst_grid"] = E.fetch_sst_grid
    jobs.update({
        "volcano": E.fetch_volcano,
        "owid_renew": lambda: _owid("owid_renew"),
        "owid_co2": lambda: _owid("owid_co2"),
        "tw_weather": E.fetch_taiwan_weather,
        "tw_air": E.fetch_taiwan_air,
        "tw_rivers": lambda: E.fetch_taiwan_rivers(today),
        "tw_climate": lambda: E.fetch_taiwan_climate(today),
    })
    raw = {}
    for key, job in jobs.items():
        try:
            raw[key] = job()
        except Exception as exc:  # noqa: BLE001
            log.warning("來源 %s 失敗：%s", key, exc)
            raw[key] = None
    ok = sorted(k for k, v in raw.items() if v)
    log.info("global_innovation 來源成功 %d/%d：%s", len(ok), len(raw), ",".join(ok))
    return raw


# ---- per-domain builders ---------------------------------------------------------------------
def _status_z(z):
    if z is None:
        return "normal"
    a = abs(z)
    return "extreme" if a >= 2 else ("high" if a >= 1 else "normal")


def _temp(text):
    era = E.parse_era5(text or "")
    if len(era) < 400:
        return None
    s = [(d, v) for d, v, _ in era]
    years = {}
    for d, v in s:
        if d.year >= s[-1][0].year - 3:
            years.setdefault(d.year, []).append((Dt.doy(d), v))
    sm = {}
    for yr, pts in years.items():
        vals = [v for _, v in pts]
        sm[yr] = [(pts[i][0], statistics.mean(vals[max(0, i - 6):i + 1])) for i in range(len(pts))]
    last10 = [v for _, v in s[-3650:]]
    z10 = (s[-1][1] - statistics.mean(last10)) / (statistics.pstdev(last10) or 1)
    m = Dt.monthly(s)
    return {
        "latest": s[-1], "prev": s[-2], "status_flag": era[-1][2], "years": sm,
        "spark": [v for _, v in s[-90:]], "z10": z10,
        "record": Dt.record_status(s), "records365": Dt.count_records(s),
        "cross15": Dt.threshold_crossing(s, 1.5),
        "break": Dt.latest_break(m[-360:]),
        "reversal": Dt.last_reversal(s[-730:], smooth=30, min_move=0.15),
        "ews": Dt.early_warning([v for _, v in m[-480:]]),
        "monthly": m,
    }


def _co2(text):
    co = E.parse_co2_daily(text or "")
    if len(co) < 400:
        return None
    ago = next((v for d, v in reversed(co) if d <= co[-1][0] - datetime.timedelta(days=365)), None)
    cm = Dt.monthly(co)
    growth = [(cm[i][0], cm[i][1] - cm[i - 12][1]) for i in range(12, len(cm))]
    milestone = int(co[-1][1] // 10 * 10)
    crossed = next((d for d, v in co if v >= milestone), None)
    return {"latest": co[-1], "prev": co[-2], "yoy": co[-1][1] - ago if ago else None,
            "spark": [v for _, v in co[-365:]], "growth": growth[-240:],
            "milestone": milestone, "milestone_first": crossed,
            "break": Dt.latest_break(growth[-360:])}


def _ch4(text):
    ch = E.parse_ch4_monthly(text or "")
    if len(ch) < 24:
        return None
    return {"latest": ch[-1], "yoy": ch[-1][1] - ch[-13][1], "spark": [v for _, v in ch[-60:]],
            "series": ch[-240:]}


def _ice(text):
    s = E.parse_nsidc(text or "")
    if len(s) < 3000:
        return None
    an = Dt.anomalies(s)
    cur_year = s[-1][0].year
    by_year = {}
    for d, v in s:
        by_year.setdefault(d.year, []).append((Dt.doy(d), v))
    clim = {}
    for d, v in s:
        if 1991 <= d.year <= 2020:
            clim.setdefault(Dt.doy(d), []).append(v)
    band = {k: (min(v), statistics.median(v), max(v)) for k, v in clim.items()}
    mins = {y: min(v for _, v in pts) for y, pts in by_year.items() if y < cur_year and len(pts) > 300}
    rec_year = min(mins, key=mins.get) if mins else None
    am = Dt.monthly([(d, a) for d, a, _ in an])
    return {"latest": s[-1], "prev": s[-2], "anom": an[-1][1], "z": an[-1][2],
            "spark": [a for _, a, _ in an[-365:]], "this_year": by_year.get(cur_year, []),
            "record_year": rec_year, "record_year_series": by_year.get(rec_year, []),
            "band": band, "record": Dt.record_status(s),
            "reversal": Dt.last_reversal([(d, a) for d, a, _ in an[-400:]], 30, 0.3),
            "break": Dt.latest_break(am)}


def _oni(text, sstoi_text):
    oni = E.parse_oni(text or "")
    n34 = E.parse_sstoi(sstoi_text or "")
    if len(oni) < 24:
        return None
    return {"latest": oni[-1], "prev": oni[-2], "phase": Dt.enso_phase(oni[-1][2]),
            "prev_phase": Dt.enso_phase(oni[-2][2]), "series": oni[-60:],
            "reversal": Dt.last_reversal([(d, v) for _, d, v in oni], 1, 0.5),
            "raw": oni, "nino34": n34}


def _rivers(raw, today):
    if not raw:
        return None
    out = {}
    for name, rows in raw.items():
        hist = [v for t, v in rows if t <= today.isoformat()]
        if len(hist) < 365:
            continue
        srt = sorted(hist)
        p90, p99 = srt[int(len(srt) * 0.90)], srt[int(len(srt) * 0.99)]
        fut = [(t, v) for t, v in rows if t > today.isoformat()]
        peak = max([v for _, v in fut] + [hist[-1]])
        status = "extreme" if peak >= p99 else ("high" if peak >= p90 else "normal")
        out[name] = {"today": hist[-1], "p90": p90, "p99": p99, "peak7": peak, "status": status,
                     "series": [(t, v) for t, v in rows[-37:]]}
    return out


def _tw_climate(raw):
    """台北長期氣候：年均溫（完整年）＋近 30/90 日溫度距平與雨量占常年比例（1991–2020 同窗口）."""
    if not raw or len(raw.get("time") or []) < 3650:
        return None
    rows = []
    for t, tv, pv in zip(raw["time"], raw["temp"], raw["precip"]):
        try:
            rows.append((datetime.date.fromisoformat(t), tv, pv))
        except ValueError:
            pass
    last = rows[-1][0]
    by_year = {}
    for d, tv, _ in rows:
        if tv is not None:
            by_year.setdefault(d.year, []).append(tv)
    annual = [(y, sum(v) / len(v)) for y, v in sorted(by_year.items()) if len(v) >= 360 and y < last.year]

    def window(days, year):
        end = last.replace(year=year) if not (last.month == 2 and last.day == 29) else last.replace(year=year, day=28)
        start = end - datetime.timedelta(days=days - 1)
        sel = [(tv, pv) for d, tv, pv in rows if start <= d <= end]
        if len(sel) < days * 0.9:
            return None, None
        temps = [x for x, _ in sel if x is not None]
        prec = [p for _, p in sel if p is not None]
        return (sum(temps) / len(temps) if temps else None), (sum(prec) if prec else None)

    out = {"as_of": last.isoformat(), "annual": annual, "point": E.TW_CLIMATE_POINT[0]}
    for days in (30, 90):
        t_now, p_now = window(days, last.year)
        clim = [window(days, y) for y in range(1991, 2021)]
        t_cl = [t for t, _ in clim if t is not None]
        p_cl = [p for _, p in clim if p is not None]
        out[f"temp_anom_{days}"] = round(t_now - sum(t_cl) / len(t_cl), 2) if t_now is not None and t_cl else None
        out[f"precip_{days}"] = round(p_now, 1) if p_now is not None else None
        out[f"precip_pct_{days}"] = (round(p_now / (sum(p_cl) / len(p_cl)) * 100) if p_now is not None and p_cl
                                     and sum(p_cl) else None)
    if annual:
        base = [v for y, v in annual if 1991 <= y <= 2020]
        out["annual_anom_last"] = round(annual[-1][1] - sum(base) / len(base), 2) if base else None
        out["warmest"] = sorted(annual, key=lambda x: -x[1])[:3]
    return out


def trajectory(state, data, days=14):
    """近兩週訊號軌跡：每日快照（含今天）→ 可比較的指標列."""
    snaps = dict((state or {}).get("snapshots") or {})
    snaps[data["date"]] = snapshot(data)
    out = []
    for d in sorted(snaps)[-days:]:
        sn = snaps[d]
        v = sn.get("values") or {}
        gd = sn.get("gdacs") or {}
        out.append({"date": d, "temp": v.get("temp"), "oni": v.get("oni"), "phase": v.get("enso_phase"),
                    "ice_n": v.get("ice_n"), "ice_s": v.get("ice_s"),
                    "red": sum(1 for a in gd.values() if a == "Red"),
                    "orange": sum(1 for a in gd.values() if a == "Orange"),
                    "quakes6": len(sn.get("quakes6") or []),
                    "rivers_alert": sum(1 for st in (sn.get("rivers") or {}).values() if st != "normal"),
                    "alarms": sum(len(p) for p in (sn.get("alarms") or {}).values())})
    return out


PM_BANDS = [(15.4, "良好", "normal"), (35.4, "普通", "high"), (54.4, "對敏感族群不健康", "extreme"),
            (1e9, "不健康", "extreme")]


def pm_band(v):
    for hi, label, st in PM_BANDS:
        if v <= hi:
            return label, st
    return "—", "normal"


def build(raw, today):
    data = {"date": today.isoformat()}
    data["temp"] = _temp(raw.get("era5"))
    data["co2"] = _co2(raw.get("co2"))
    data["ch4"] = _ch4(raw.get("ch4"))
    data["ice_n"] = _ice(raw.get("seaice_n"))
    data["ice_s"] = _ice(raw.get("seaice_s"))
    data["enso"] = _oni(raw.get("oni"), raw.get("sstoi"))
    ao = E.parse_ao(raw.get("ao") or "")
    data["ao"] = {"latest": ao[-1], "spark": [v for _, v in ao[-24:]]} if len(ao) > 24 else None
    kp = E.parse_kp(raw.get("kp"))
    data["kp"] = ({"latest": kp[-1], "max7": max(v for _, v in kp[-56:]), "spark": [v for _, v in kp[-56:]]}
                  if kp else None)

    quakes = E.parse_quakes(raw.get("quakes"))
    data["quakes"] = quakes if raw.get("quakes") else None
    cutoff = (today - datetime.timedelta(days=7)).isoformat()
    gd = E.parse_gdacs(raw.get("gdacs"))
    # GDACS lists long-running events (droughts since 2022…): keep only those
    # still updated within 7 days — the prototype showed July events as "today"
    data["gdacs"] = ([g for g in gd if g["alert"] in ("Orange", "Red") and (g["current"] or g["to"] >= cutoff)]
                     if raw.get("gdacs") else None)
    data["eonet"] = E.parse_eonet(raw.get("eonet")) if raw.get("eonet") else None
    data["volcano"] = raw.get("volcano")
    coral = E.parse_coral(raw.get("coral"))
    data["coral"] = coral if raw.get("coral") else None
    sg = raw.get("sst_grid")
    if sg:
        day, cells = sg
        n34 = [v for lon, lat, v in cells if -170 <= lon <= -120 and -5 <= lat <= 5]
        data["sst_grid"] = {"date": day, "cells": cells,
                            "warm_share": round(sum(1 for *_, v in cells if v >= 1) / len(cells) * 100, 1),
                            "cold_share": round(sum(1 for *_, v in cells if v <= -1) / len(cells) * 100, 1),
                            "nino34": round(sum(n34) / len(n34), 2) if n34 else None}
    else:
        data["sst_grid"] = None
    data["owid_renew"] = raw.get("owid_renew")
    data["owid_co2"] = raw.get("owid_co2")
    data["tw_weather"] = raw.get("tw_weather")
    data["tw_air"] = raw.get("tw_air")
    data["tw_rivers"] = _rivers(raw.get("tw_rivers"), today)
    data["tw_climate"] = _tw_climate(raw.get("tw_climate"))

    enso, temp = data["enso"], data["temp"]
    try:
        data["sandbox"] = Sb.evaluate(enso["nino34"] if enso else None, enso["raw"] if enso else None,
                                      temp["monthly"] if temp else None)
    except Exception as exc:  # noqa: BLE001 — sandbox is an add-on; never fail the report
        log.warning("sandbox 失敗：%s", exc)
        data["sandbox"] = None
    data["signals"] = signals(data)
    data["sources_ok"] = sorted(k for k, v in raw.items() if v)
    data["sources_total"] = len(raw)
    return data


# ---- turning-point summary -------------------------------------------------------------------
def signals(data):
    """[(kind, title, detail, status)] kind ∈ 斷點 / 折返點 / 轉捩點."""
    out = []
    t = data.get("temp")
    if t:
        c = t["cross15"]
        if c:
            out.append(("轉捩點", "全球氣溫 365 日均值 vs 1.5°C",
                        f"{c['running_mean']:.2f}°C，{'高於' if c['above'] else '低於'}門檻"
                        + (f"（{c['crossed_on']} 穿越）" if c["crossed_on"] else ""),
                        "extreme" if c["above"] else "normal"))
        b = t["break"]
        if b and b.get("date"):
            out.append(("斷點", "全球氣溫（去趨勢）", f"{b['date']:%Y-%m} 跳階 {b['shift']:+.2f}°C",
                        "high" if b["shift"] > 0 else "normal"))
        r = t["reversal"]
        if r and r.get("kind"):
            out.append(("折返點", "全球氣溫 30 日平均",
                        f"{'高峰' if r['kind'] == 'peak' else '低谷'} {r['date']:%m-%d}，之後 {r['since']:+.2f}°C",
                        "normal"))
        e = t["ews"]
        if e:
            out.append(("轉捩點", "氣溫早期警訊（變異／自相關）", f"變異{e['var_trend']}・自相關{e['ac1_trend']}",
                        "high" if e["watch"] else "normal"))
    en = data.get("enso")
    if en:
        r = en["reversal"]
        out.append(("轉捩點" if en["phase"] != en["prev_phase"] else "折返點", "ENSO 聖嬰狀態",
                    f"{en['latest'][0]} ONI {en['latest'][2]:+.2f} {en['phase']}"
                    + (f"；{'高峰' if r['kind'] == 'peak' else '低谷'}於 {r['date']:%Y-%m}" if r and r.get("kind") else ""),
                    "extreme" if abs(en["latest"][2]) >= 1.5 else "high" if abs(en["latest"][2]) >= 0.5 else "normal"))
    for key, nm in (("ice_n", "北極海冰"), ("ice_s", "南極海冰")):
        ice = data.get(key)
        if not ice:
            continue
        b = ice["break"]
        if b and b.get("date"):
            out.append(("斷點", f"{nm}（距平，去趨勢）", f"{b['date']:%Y-%m} 跳階 {b['shift']:+.2f} 百萬km²",
                        "high" if b["shift"] < 0 else "normal"))
        if ice["record"] == "low":
            out.append(("轉捩點", nm, "今日為同日歷史最低", "extreme"))
    co = data.get("co2")
    if co:
        b = co["break"]
        if b and b.get("date"):
            out.append(("斷點", "CO2 年增率", f"{b['date']:%Y-%m} 跳階 {b['shift']:+.2f} ppm/年", "high"))
    return out


# ---- 比昨天多了什麼 ------------------------------------------------------------------------------
def snapshot(data):
    def v(path, idx=1):
        cur = data
        for p in path:
            cur = (cur or {}).get(p) if isinstance(cur, dict) else None
        return cur[idx] if isinstance(cur, (list, tuple)) else cur
    t = data.get("temp") or {}
    return {
        "values": {"temp": v(("temp", "latest")), "co2": v(("co2", "latest")),
                   "ice_n": v(("ice_n", "latest")), "ice_s": v(("ice_s", "latest")),
                   "oni": (data.get("enso") or {}).get("latest", [None, None, None])[2],
                   "enso_phase": (data.get("enso") or {}).get("phase"),
                   "temp_break": str((t.get("break") or {}).get("date")),
                   "temp_above15": ((t.get("cross15") or {}).get("above"))},
        "gdacs": ({g["id"]: g["alert"] for g in data["gdacs"]} if data.get("gdacs") is not None else None),
        "quakes6": ([q["id"] for q in data["quakes"] if q["mag"] >= 6] if data.get("quakes") is not None else None),
        "volcano": [x["title"] for x in data.get("volcano") or []],
        "rivers": {k: r["status"] for k, r in (data.get("tw_rivers") or {}).items()},
        "alarms": {k: [r["policy"] for r in task["rows"] if r["alarm_recent"]]
                   for k, task in (data.get("sandbox") or {}).items()},
    }


def load_state():
    try:
        with open(state_path(), encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return {"snapshots": {}}


def save_state(state):
    os.makedirs(os.path.dirname(state_path()), exist_ok=True)
    snaps = dict(sorted(state["snapshots"].items())[-14:])
    with open(state_path(), "w", encoding="utf-8") as f:
        json.dump({"snapshots": snaps}, f, ensure_ascii=False, indent=1, sort_keys=True)
        f.write("\n")


def _last_valid_field(snaps, sorted_prev_dates, key):
    """Return the most recent non-None value for ``key`` across prior snapshots.

    Prevents a single-day source outage (stored as None) from resetting the
    baseline to empty and re-reporting every ongoing alert as "new" next day.
    """
    for d in reversed(sorted_prev_dates):
        val = snaps[d].get(key)
        if val is not None:
            return val
    return None


def diff_with_previous(data, state):
    """[(kind, text)] kind ∈ new | up | down | info."""
    snaps = state.get("snapshots") or {}
    prev_dates = sorted(d for d in snaps if d < data["date"])
    if not prev_dates:
        return None, [("info", "首次執行：明天起，這裡會列出與前一日相比的新事件與變化。")]
    pd = prev_dates[-1]
    prev, cur = snaps[pd], snapshot(data)
    out = []
    prev_gdacs = _last_valid_field(snaps, prev_dates, "gdacs")
    if cur["gdacs"] is not None and prev_gdacs is not None:
        for gid, alert in cur["gdacs"].items():
            g = next(x for x in data["gdacs"] if x["id"] == gid)
            label = f"{E.GDACS_TYPES[g['type']]}・{(g['country'] or g['name'])[:20]}"
            if gid not in prev_gdacs:
                out.append(("new", f"新增{'紅色' if alert == 'Red' else '橙色'}災害警報：{label}"))
            elif prev_gdacs[gid] == "Orange" and alert == "Red":
                out.append(("up", f"警報升級為紅色：{label}"))
    prev_quakes6 = _last_valid_field(snaps, prev_dates, "quakes6")
    if cur["quakes6"] is not None and prev_quakes6 is not None:
        for q in data.get("quakes") or []:
            if q["mag"] >= 6 and q["id"] not in prev_quakes6:
                out.append(("new", f"新的 M{q['mag']} 地震：{q['place'][:40]}"))
    newv = [x for x in cur["volcano"] if x not in prev["volcano"]]
    if newv:
        out.append(("new", f"火山週報新增 {len(newv)} 則（{newv[0].split(' - ')[0][:30]} 等）"))
    pv, cv = prev["values"], cur["values"]
    if cv["enso_phase"] and pv.get("enso_phase") and cv["enso_phase"] != pv["enso_phase"]:
        out.append(("up", f"ENSO 狀態改變：{pv['enso_phase']} → {cv['enso_phase']}"))
    if cv["temp_above15"] is not None and pv.get("temp_above15") is not None and cv["temp_above15"] != pv["temp_above15"]:
        out.append(("up", f"全球氣溫 365 日均值{'升破' if cv['temp_above15'] else '回落至'} 1.5°C"))
    if cv["temp_break"] != pv.get("temp_break") and cv["temp_break"] != "None":
        out.append(("up", f"偵測到新的全球氣溫斷點：{cv['temp_break'][:7]}"))
    for nm, st in cur["rivers"].items():
        if st != prev.get("rivers", {}).get(nm) and st != "normal":
            out.append(("up", f"{nm}流量轉為{'洪水警戒' if st == 'extreme' else '偏高'}"))
    for task, pols in cur["alarms"].items():
        newp = [p for p in pols if p not in prev.get("alarms", {}).get(task, [])]
        if newp:
            title = (data["sandbox"][task]["title"])
            out.append(("up", f"偵測器新發出訊號（{title}）：{'、'.join(newp)}"))
    t = data.get("temp")
    if t and t["record"] == "high":
        out.append(("up", f"全球氣溫創同日歷史新高（{t['latest'][1]:.2f}°C）"))
    if not out:
        out.append(("info", "與前一日相比沒有新的重大事件或轉折；數值變化見下方儀表板。"))
    return pd, out
