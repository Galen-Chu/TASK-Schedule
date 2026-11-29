"""Full Human Design chart engine (bodygraph) on Swiss Ephemeris.

Extends the Sun-only helpers in :mod:`core.data.divination` (mandala order,
``hd_gate_line``) to the complete chart:

* 13 bodies × Personality (birth) + Design (Sun 88° of arc earlier)
  = 26 activations — Sun, Earth, North/South Node, Moon, Mercury, Venus,
  Mars, Jupiter, Saturn, Uranus, Neptune, Pluto. Nodes use the TRUE node:
  verified 26/26 against Galen's official chart (2026-11-29) — the mean
  node misses two node lines (28.5/44.4 vs official 28.4/44.5).
* 36 channels → 9 centers → Type, Authority, Definition, Profile,
  Incarnation Cross (angle from the profile; names are NOT tabulated here —
  the 192 cross names are left to the official chart, see the spec).
* ``overlay(natal, transit)`` — the daily transit field over the natal
  chart: channels the transit completes from a natal hanging gate, open
  centers the transit defines (conditioning), collective transit channels.

Gate→center and channel tables are standard Rave chart structure; every
channel joins two different centers (asserted at import).
"""
import datetime

NODE_KIND = "true"           # "true" | "mean"

CENTER_GATES = {
    "head":   (64, 61, 63),
    "ajna":   (47, 24, 4, 17, 43, 11),
    "throat": (62, 23, 56, 35, 12, 45, 33, 8, 31, 20, 16),
    "g":      (7, 1, 13, 25, 46, 2, 15, 10),
    "heart":  (21, 40, 26, 51),
    "sacral": (34, 5, 14, 29, 59, 9, 3, 42, 27),
    "solar":  (36, 22, 37, 6, 49, 55, 30),
    "spleen": (48, 57, 44, 50, 32, 28, 18),
    "root":   (53, 60, 52, 19, 39, 41, 58, 38, 54),
}
GATE_CENTER = {g: c for c, gs in CENTER_GATES.items() for g in gs}
assert sorted(GATE_CENTER) == list(range(1, 65))

CHANNELS = [
    (1, 8), (2, 14), (3, 60), (4, 63), (5, 15), (6, 59), (7, 31), (9, 52),
    (10, 20), (10, 34), (10, 57), (11, 56), (12, 22), (13, 33), (16, 48),
    (17, 62), (18, 58), (19, 49), (20, 34), (20, 57), (21, 45), (23, 43),
    (24, 61), (25, 51), (26, 44), (27, 50), (28, 38), (29, 46), (30, 41),
    (32, 54), (34, 57), (35, 36), (37, 40), (39, 55), (42, 53), (47, 64),
]
assert len(CHANNELS) == 36
assert all(GATE_CENTER[a] != GATE_CENTER[b] for a, b in CHANNELS)

MOTORS = ("sacral", "solar", "heart", "root")

BODIES = ["sun", "earth", "north_node", "south_node", "moon", "mercury", "venus",
          "mars", "jupiter", "saturn", "uranus", "neptune", "pluto"]


def _swe():
    import swisseph as swe
    return swe


def _lon(jd, body):
    swe = _swe()
    if body == "earth":
        return (_lon(jd, "sun") + 180.0) % 360
    if body == "south_node":
        return (_lon(jd, "north_node") + 180.0) % 360
    code = {
        "sun": swe.SUN, "moon": swe.MOON, "mercury": swe.MERCURY, "venus": swe.VENUS,
        "mars": swe.MARS, "jupiter": swe.JUPITER, "saturn": swe.SATURN,
        "uranus": swe.URANUS, "neptune": swe.NEPTUNE, "pluto": swe.PLUTO,
        "north_node": swe.TRUE_NODE if NODE_KIND == "true" else swe.MEAN_NODE,
    }[body]
    return swe.calc_ut(jd, code)[0][0]


def julday(dt_utc):
    """datetime (UTC, naive or aware) → Julian day UT."""
    swe = _swe()
    h = dt_utc.hour + dt_utc.minute / 60 + dt_utc.second / 3600
    return swe.julday(dt_utc.year, dt_utc.month, dt_utc.day, h)


def design_jd(birth_jd):
    """Moment the Sun stood 88° of arc before its birth position (≈88 days)."""
    target = (_lon(birth_jd, "sun") - 88.0) % 360

    def diff(j):
        return ((_lon(j, "sun") - target + 180) % 360) - 180

    lo, hi = birth_jd - 96, birth_jd - 82       # Sun moves ~1°/day: bracket ±7 days
    for _ in range(50):                          # bisection → < 1e-10 day
        mid = (lo + hi) / 2
        if diff(lo) * diff(mid) <= 0:
            hi = mid
        else:
            lo = mid
    return (lo + hi) / 2


def activations(jd):
    """{body: {"lon", "gate", "line"}} for the 13 bodies at ``jd``."""
    from core.data.divination import hd_gate_line
    out = {}
    for b in BODIES:
        lon = _lon(jd, b)
        g, ln = hd_gate_line(lon)
        out[b] = {"lon": round(lon, 4), "gate": g, "line": ln}
    return out


# ---- structure ----------------------------------------------------------------------
def channels_from_gates(gates):
    gs = set(gates)
    return [c for c in CHANNELS if c[0] in gs and c[1] in gs]


def defined_centers(channels):
    return sorted({GATE_CENTER[g] for c in channels for g in c})


def _components(centers, channels):
    """Connected groups of defined centers (graph = defined channels)."""
    adj = {c: set() for c in centers}
    for a, b in channels:
        ca, cb = GATE_CENTER[a], GATE_CENTER[b]
        adj[ca].add(cb)
        adj[cb].add(ca)
    seen, groups = set(), []
    for c in centers:
        if c in seen:
            continue
        stack, grp = [c], set()
        while stack:
            x = stack.pop()
            if x in grp:
                continue
            grp.add(x)
            stack.extend(adj[x] - grp)
        seen |= grp
        groups.append(sorted(grp))
    return groups


def _motor_to_throat(centers, channels):
    for grp in _components(centers, channels):
        if "throat" in grp and any(m in grp for m in MOTORS):
            return True
    return False


def chart_type(centers, channels):
    if not centers:
        return "reflector"
    sacral = "sacral" in centers
    motor_throat = _motor_to_throat(centers, channels)
    if sacral:
        return "manifesting_generator" if motor_throat else "generator"
    return "manifestor" if motor_throat else "projector"


def authority(centers, channels, ctype):
    if ctype == "reflector":
        return "lunar"
    if "solar" in centers:
        return "emotional"
    if "sacral" in centers:
        return "sacral"
    if "spleen" in centers:
        return "splenic"
    if "heart" in centers:
        # Ego manifested (heart–throat) vs ego projected (heart–G)
        grp = next(g for g in _components(centers, channels) if "heart" in g)
        return "ego_manifested" if "throat" in grp else "ego_projected"
    if "g" in centers:
        return "self_projected"
    return "mental"                      # environmental / outer authority


def definition(centers, channels):
    n = len(_components(centers, channels)) if centers else 0
    return {0: "none", 1: "single", 2: "split", 3: "triple_split"}.get(n, "quadruple_split")


def cross_angle(profile):
    p, d = profile
    if (p, d) == (4, 1):
        return "juxtaposition"
    if p in (5, 6):
        return "left_angle"
    return "right_angle"


def build_chart(pers, des):
    """Chart from Personality + Design activation dicts."""
    gates = [a["gate"] for a in pers.values()] + [a["gate"] for a in des.values()]
    chans = channels_from_gates(gates)
    centers = defined_centers(chans)
    ctype = chart_type(centers, chans)
    profile = (pers["sun"]["line"], des["sun"]["line"])
    return {
        "personality": pers, "design": des,
        "gates": sorted(set(gates)), "channels": chans, "centers": centers,
        "open_centers": [c for c in CENTER_GATES if c not in centers],
        "type": ctype, "authority": authority(centers, chans, ctype),
        "definition": definition(centers, chans),
        "profile": profile,
        "cross": {"angle": cross_angle(profile),
                  "gates": (pers["sun"]["gate"], pers["earth"]["gate"],
                            des["sun"]["gate"], des["earth"]["gate"])},
    }


def natal_chart(birth_utc):
    jd = julday(birth_utc)
    return build_chart(activations(jd), activations(design_jd(jd)))


def transit(dt_utc):
    return activations(julday(dt_utc))


def overlay(natal, tr):
    """Daily transit field over the natal chart."""
    t_gates = {a["gate"] for a in tr.values()}
    n_gates = set(natal["gates"])
    combined = channels_from_gates(n_gates | t_gates)
    completed, collective = [], []
    for ch in combined:
        if ch in natal["channels"]:
            continue
        a_n, b_n = ch[0] in n_gates, ch[1] in n_gates
        if a_n or b_n:
            completed.append(ch)          # transit completes a natal hanging gate
        else:
            collective.append(ch)         # both gates from the transit field
    centers_today = defined_centers(combined)
    conditioned = [c for c in natal["open_centers"] if c in centers_today]
    return {
        "transit": tr,
        "completed_channels": completed,
        "collective_channels": collective,
        "centers_today": centers_today,
        "conditioned_open_centers": conditioned,
        "natal_gates_touched": sorted(n_gates & t_gates),
    }


def birth_utc(date_ymd, hour_utc):
    y, m, d = date_ymd
    h = int(hour_utc)
    mi = round((hour_utc - h) * 60)
    return datetime.datetime(y, m, d, h, mi)
