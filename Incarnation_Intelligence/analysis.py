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


def build(date_str, birth_utc, journal_root=None):
    day = datetime.date.fromisoformat(date_str)
    natal = H.natal_chart(birth_utc)
    noon = _noon_utc(day)
    today = H.overlay(natal, H.transit(noon))
    retro = [_day(natal, day - datetime.timedelta(days=k)) for k in range(RETRO_DAYS, 0, -1)]
    plan = [_day(natal, day + datetime.timedelta(days=k)) for k in range(1, PLAN_DAYS + 1)]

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
        "journal_connected": J.journal_dir() is not None if journal_root is None else True,
    }
