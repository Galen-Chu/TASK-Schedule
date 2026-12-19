"""Assemble the 靈魂回溯與生成計劃 dataset (natal × daily transit field).

Pure computation on Swiss Ephemeris (local, no network) plus the optional
private journal. The transit reference moment is 12:00 Asia/Taipei of each
day — the same 流日基準 as the Spiritual report.
"""
import collections
import datetime

from core.data import human_design as H
from Incarnation_Intelligence import journal as J

RETRO_DAYS = 7
PLAN_DAYS = 7


def _noon_utc(day):
    return datetime.datetime(day.year, day.month, day.day, 4, 0)     # 12:00 +08:00


def _day(natal, day):
    tr = H.transit(_noon_utc(day))
    ov = H.overlay(natal, tr)
    return {
        "date": day.isoformat(),
        "sun": (tr["sun"]["gate"], tr["sun"]["line"]),
        "earth": (tr["earth"]["gate"], tr["earth"]["line"]),
        "moon": (tr["moon"]["gate"], tr["moon"]["line"]),
        "conditioned": ov["conditioned_open_centers"],
        "completed": ov["completed_channels"],
        "collective": ov["collective_channels"],
        "touched": ov["natal_gates_touched"],
    }


def sun_gate_period(moment_utc):
    """(gate, entered_utc, leaves_utc) of the transit Sun's current gate."""
    from core.data.divination import hd_gate_line
    jd0 = H.julday(moment_utc)
    gate = hd_gate_line(H._lon(jd0, "sun"))[0]

    def edge(step):
        j = jd0
        while hd_gate_line(H._lon(j + step, "sun"))[0] == gate:
            j += step
        lo, hi = (j, j + step) if step > 0 else (j + step, j)
        for _ in range(20):
            mid = (lo + hi) / 2
            same = hd_gate_line(H._lon(mid, "sun"))[0] == gate
            if step > 0:
                lo, hi = (mid, hi) if same else (lo, mid)
            else:
                lo, hi = (lo, mid) if same else (mid, hi)
        return (lo + hi) / 2

    import swisseph as swe

    def to_dt(jd):
        y, m, d, h = swe.revjul(jd)
        return datetime.datetime(y, m, d) + datetime.timedelta(hours=h)
    return gate, to_dt(edge(-0.25)), to_dt(edge(0.25))


def moon_timeline(natal, day, step_min=10):
    """今日（台北 00:00–24:00）月亮經過的閘門分段，各段對本命的意義."""
    from core.data.divination import hd_gate_line
    start = datetime.datetime(day.year, day.month, day.day) - datetime.timedelta(hours=8)   # 00:00 +08
    n_gates, n_ch = set(natal["gates"]), {tuple(c) for c in natal["channels"]}
    segs = []
    for k in range(0, 24 * 60 + 1, step_min):
        t = start + datetime.timedelta(minutes=k)
        g = hd_gate_line(H._lon(H.julday(t), "moon"))[0]
        if segs and segs[-1]["gate"] == g:
            segs[-1]["end"] = k
            continue
        if segs:
            segs[-1]["end"] = k
        segs.append({"gate": g, "start": k, "end": k})
    out = []
    for sg in segs:
        g = sg["gate"]
        c = H.GATE_CENTER[g]
        comp = [ch for ch in H.CHANNELS if g in ch and ch not in n_ch
                and (ch[1] if ch[0] == g else ch[0]) in n_gates]
        out.append({"gate": g, "center": c, "from": f"{sg['start'] // 60:02d}:{sg['start'] % 60:02d}",
                    "to": "24:00" if sg["end"] >= 1440 else f"{sg['end'] // 60:02d}:{sg['end'] % 60:02d}",
                    "start_min": sg["start"], "end_min": min(sg["end"], 1440),
                    "open_center": c in natal["open_centers"], "touch": g in n_gates, "completes": comp})
    return out


SLOW_BODIES = ["north_node", "south_node", "jupiter", "saturn", "uranus", "neptune", "pluto"]


def slow_themes(natal, day, horizon=1500):
    """慢行星（交點與木土天海冥）目前所在閘門、停留期間，以及對本命的長期作用."""
    from core.data.divination import hd_gate_line
    jd0 = H.julday(_noon_utc(day))
    n_gates, n_ch = set(natal["gates"]), {tuple(c) for c in natal["channels"]}

    def gate_at(jd, b):
        return hd_gate_line(H._lon(jd, b))[0]

    def edge(b, g, step):
        k = 0
        while abs(k) < horizon and gate_at(jd0 + k + step, b) == g:
            k += step
        if abs(k) >= horizon:
            return None
        return day + datetime.timedelta(days=k)
    out = []
    for b in SLOW_BODIES:
        g = gate_at(jd0, b)
        step = 1 if b in ("north_node", "south_node", "jupiter", "saturn") else 3
        c = H.GATE_CENTER[g]
        comp = [ch for ch in H.CHANNELS if g in ch and ch not in n_ch
                and (ch[1] if ch[0] == g else ch[0]) in n_gates]
        out.append({"body": b, "gate": g, "center": c, "since": edge(b, g, -step), "until": edge(b, g, step),
                    "touch": g in n_gates, "completes": comp, "open_center": c in natal["open_centers"]})
    return out


def build(date_str, birth_utc, journal_root=None):
    day = datetime.date.fromisoformat(date_str)
    natal = H.natal_chart(birth_utc)
    noon = _noon_utc(day)
    today = H.overlay(natal, H.transit(noon))
    retro = [_day(natal, day - datetime.timedelta(days=k)) for k in range(RETRO_DAYS + 1, 0, -1)]
    for prev, cur in zip(retro, retro[1:]):          # channel diffs vs the day before
        cur["new_ch"] = [c for c in cur["completed"] if c not in prev["completed"]]
        cur["ended_ch"] = [c for c in prev["completed"] if c not in cur["completed"]]
        cur["steady_ch"] = [c for c in cur["completed"] if c in prev["completed"]]
    retro = retro[1:]
    plan = [_day(natal, day + datetime.timedelta(days=k)) for k in range(1, PLAN_DAYS + 1)]
    # plan rows carry day-over-day channel diffs too (first row vs today) — a full
    # channel list wrapped to 3 lines per row and spilled P6 onto an 8th page (2026-12-19)
    prev_c = today["completed_channels"]
    for cur in plan:
        cur["new_ch"] = [c for c in cur["completed"] if c not in prev_c]
        cur["ended_ch"] = [c for c in prev_c if c not in cur["completed"]]
        prev_c = cur["completed"]

    gate, entered, leaves = sun_gate_period(noon)
    tz8 = datetime.timedelta(hours=8)
    freq = collections.Counter(c for d in retro for c in d["conditioned"])
    shifts = []
    prev = today["transit"]["sun"]["gate"]
    for d in plan:
        if d["sun"][0] != prev:
            shifts.append({"date": d["date"], "gate": d["sun"][0]})
            prev = d["sun"][0]

    journal = J.read_range(day - datetime.timedelta(days=RETRO_DAYS), day, root=journal_root)
    return {
        "date": date_str,
        "natal": natal,
        "today": today,
        "retro": retro,
        "plan": plan,
        "sun_period": {"gate": gate,
                       "entered": (entered + tz8).strftime("%Y-%m-%d %H:%M"),
                       "leaves": (leaves + tz8).strftime("%Y-%m-%d %H:%M")},
        "sun_shifts": shifts,
        "retro_conditioned_freq": dict(freq.most_common()),
        "journal": journal,
        "moon_timeline": moon_timeline(natal, day),
        "slow_themes": slow_themes(natal, day),
        "journal_connected": J.journal_dir() is not None if journal_root is None else True,
    }
