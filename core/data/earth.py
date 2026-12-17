"""Keyless Earth-system + human-response + Taiwan data for global_innovation.

Every ``fetch_*`` returns parsed data or None (fail-visible: the report
renders 「數據待補」, never a sample value). ``parse_*`` functions are pure
and unit-tested on captured payload shapes. All sources verified keyless on
2026-11-29 (see the spec for the probe table, incl. the ones that need keys
or moved: OpenAQ, NASA FIRMS, Global Forest Watch, ReliefWeb, FAO CSV).
"""
import csv
import datetime
import io
import json
import logging
import urllib.error
import urllib.request

log = logging.getLogger("earth")
_UA = {"User-Agent": "Mozilla/5.0 (SparkSchedule/2.0)"}

URLS = {
    "era5": "https://sites.ecmwf.int/data/climatepulse/data/series/era5_daily_series_2t_global.csv",
    "co2": "https://gml.noaa.gov/webdata/ccgg/trends/co2/co2_daily_mlo.csv",
    "ch4": "https://gml.noaa.gov/webdata/ccgg/trends/ch4/ch4_mm_gl.csv",
    "seaice_n": "https://noaadata.apps.nsidc.org/NOAA/G02135/north/daily/data/N_seaice_extent_daily_v4.0.csv",
    "seaice_s": "https://noaadata.apps.nsidc.org/NOAA/G02135/south/daily/data/S_seaice_extent_daily_v4.0.csv",
    "oni": "https://www.cpc.ncep.noaa.gov/data/indices/oni.ascii.txt",
    "ao": "https://www.cpc.ncep.noaa.gov/products/precip/CWlink/daily_ao_index/monthly.ao.index.b50.current.ascii",
    "sstoi": "https://www.cpc.ncep.noaa.gov/data/indices/sstoi.indices",
    "kp": "https://services.swpc.noaa.gov/products/noaa-planetary-k-index.json",
    "quakes": "https://earthquake.usgs.gov/earthquakes/feed/v1.0/summary/4.5_week.geojson",
    "gdacs": "https://www.gdacs.org/gdacsapi/api/events/geteventlist/SEARCH?pagesize=100",
    "eonet": "https://eonet.gsfc.nasa.gov/api/v3/events?status=open&days=30",
    "volcano": "https://volcano.si.edu/news/WeeklyVolcanoRSS.xml",
    "coral": "https://coralreefwatch.noaa.gov/product/vs/vs_polygons.json",
    "owid_renew": "https://ourworldindata.org/grapher/share-electricity-renewables.csv?useColumnShortNames=true",
    "owid_co2": "https://ourworldindata.org/grapher/annual-co2-emissions-per-country.csv?useColumnShortNames=true",
}

# C3S convention: the 1991–2020 baseline is 0.88 °C above 1850–1900.
PREINDUSTRIAL_OFFSET = 0.88

TW_CITIES = [("台北", 25.03, 121.56), ("台中", 24.15, 120.68), ("高雄", 22.63, 120.30),
             ("花蓮", 23.98, 121.60)]
# GloFAS grid cells on the main channel (grid-searched 2026-11-29 for max discharge)
TW_RIVERS = [("淡水河", 25.125, 121.425), ("濁水溪", 23.825, 120.275), ("高屏溪", 22.525, 120.375),
             ("花蓮溪", 23.925, 121.575)]
OWID_ENTITIES = ["World", "Taiwan", "China", "United States", "European Union (27)"]
OWID_ZH = {"World": "全球", "Taiwan": "台灣", "China": "中國", "United States": "美國",
           "European Union (27)": "歐盟"}


def _get(url, timeout=60, retries=1):
    """Text body or None. Catches EVERYTHING the transport can raise:
    2026-11-29 a truncated 5.8 MB Coral Reef Watch download raised
    http.client.IncompleteRead (an HTTPException, not an OSError), escaped
    the old except-list and turned the whole report into the empty sample."""
    for attempt in range(retries + 1):
        try:
            req = urllib.request.Request(url, headers=_UA)
            with urllib.request.urlopen(req, timeout=timeout) as r:
                return r.read().decode("utf-8", errors="replace")
        except Exception as exc:  # noqa: BLE001 — any transport failure = source missing
            log.info("GET %s failed (%d/%d): %s", url, attempt + 1, retries + 1, exc)
    return None


def _json(text):
    try:
        return json.loads(text) if text else None
    except ValueError:
        return None


def _f(x):
    try:
        v = float(str(x).strip())
        return None if v <= -99 else v
    except (TypeError, ValueError):
        return None


def _lonlat(geometry):
    """First (lon, lat) of any GeoJSON geometry — Points, Polygons and
    MultiPolygons nest the numbers at different depths (GDACS / EONET mix
    them in one feed)."""
    c = (geometry or {}).get("coordinates") if isinstance(geometry, dict) else geometry
    while isinstance(c, list) and c and isinstance(c[0], list):
        c = c[0]
    if isinstance(c, list) and len(c) >= 2 and all(isinstance(x, (int, float)) for x in c[:2]):
        return float(c[0]), float(c[1])
    return None


# ---- parsers (pure) ----------------------------------------------------------------------
def parse_era5(text):
    """[(date, anomaly vs 1850–1900 °C, status)] from the Climate Pulse CSV."""
    out = []
    rows = csv.reader(ln for ln in io.StringIO(text) if not ln.startswith("#"))
    for r in rows:
        try:
            d = datetime.date.fromisoformat(r[0].strip())
        except (ValueError, IndexError):
            continue
        a = _f(r[3]) if len(r) > 3 else None
        if a is not None:
            out.append((d, round(a + PREINDUSTRIAL_OFFSET, 3), (r[4].strip() if len(r) > 4 else "")))
    return out


def parse_co2_daily(text):
    out = []
    for r in csv.reader(ln for ln in io.StringIO(text) if not ln.startswith("#")):
        try:
            d = datetime.date(int(r[0]), int(r[1]), int(r[2]))
        except (ValueError, IndexError):
            continue
        v = _f(r[4]) if len(r) > 4 else None
        if v:
            out.append((d, v))
    return out


def parse_ch4_monthly(text):
    out = []
    for r in csv.reader(ln for ln in io.StringIO(text) if not ln.startswith("#")):
        try:
            d = datetime.date(int(r[0]), int(r[1]), 15)
        except (ValueError, IndexError):
            continue
        v = _f(r[3]) if len(r) > 3 else None
        if v:
            out.append((d, v))
    return out


def parse_nsidc(text):
    out = []
    for r in csv.reader(io.StringIO(text)):
        try:
            d = datetime.date(int(r[0]), int(r[1]), int(r[2]))
        except (ValueError, IndexError):
            continue
        v = _f(r[3]) if len(r) > 3 else None
        if v:
            out.append((d, v))
    return out


_SEASON_MID = {"DJF": 1, "JFM": 2, "FMA": 3, "MAM": 4, "AMJ": 5, "MJJ": 6, "JJA": 7, "JAS": 8,
               "ASO": 9, "SON": 10, "OND": 11, "NDJ": 12}


def parse_oni(text):
    """[(season label 'ASO 2026', date of the centre month, anomaly)]."""
    out = []
    for ln in text.splitlines():
        p = ln.split()
        if len(p) == 4 and p[0] in _SEASON_MID:
            try:
                d = datetime.date(int(p[1]), _SEASON_MID[p[0]], 15)
                out.append((f"{p[0]} {p[1]}", d, float(p[3])))
            except ValueError:
                pass
    return out


def parse_sstoi(text):
    """Monthly Niño 3.4 SST anomaly (last column of CPC sstoi.indices)."""
    out = []
    for ln in text.splitlines():
        p = ln.split()
        if len(p) == 10:
            try:
                out.append((datetime.date(int(p[0]), int(p[1]), 15), float(p[9])))
            except ValueError:
                pass
    return out


# NOAA OISST v2.1 preliminary SST anomaly via ERDDAP, sub-sampled SERVER-SIDE
# to a 2.5° grid (stride 10) and served as CSV: ~470 KB, no NetCDF dependency,
# ~1–2-day lag — what made the heatmap (option C) cheap. Mirrors in order:
# CoastWatch answers GitHub-runner IPs with HTTP 403 (2026-11-30 first CI run),
# so the NCEI origin goes first; lon 0–360 is normalised by the parser.
#
# 2026-12-16 all three answered 404 "Currently unknown datasetID" in the same
# run and NCEI had done so for a week of mornings — yet the same IDs served
# again hours later: ERDDAP UNLOADS a dataset while reloading it. Hence a
# second round after a pause, and NCEI's FINAL (non-prelim) product as the
# last resort (~2-week lag; the map title prints the data date).
_SST_Q = "anom%5B(last)%5D%5B(0.0)%5D%5B(-89.875):10:(89.875)%5D"
_SST_360 = "%5B(0.125):10:(359.875)%5D"
_SST_180 = "%5B(-179.875):10:(179.875)%5D"
SST_MIRRORS = [
    "https://www.ncei.noaa.gov/erddap/griddap/ncdc_oisst_v2_avhrr_prelim_by_time_zlev_lat_lon.csv?"
    + _SST_Q + _SST_360,
    "https://upwell.pfeg.noaa.gov/erddap/griddap/ncdcOisst21NrtAgg_LonPM180.csv?" + _SST_Q + _SST_180,
    "https://coastwatch.pfeg.noaa.gov/erddap/griddap/ncdcOisst21NrtAgg_LonPM180.csv?" + _SST_Q + _SST_180,
    "https://www.ncei.noaa.gov/erddap/griddap/ncdc_oisst_v2_avhrr_by_time_zlev_lat_lon.csv?"
    + _SST_Q + _SST_360,
]


def fetch_sst_grid(rounds=2, pause=45):
    import time
    for rnd in range(rounds):
        if rnd:
            log.info("SST grid: all mirrors failed, retrying in %ds (ERDDAP reload window)", pause)
            time.sleep(pause)
        for url in SST_MIRRORS:
            parsed = parse_erddap_grid(_get(url, timeout=90, retries=0))
            if parsed:
                log.info("SST grid via %s (%s)", url.split("/erddap")[0], parsed[0])
                return parsed
    return None


def parse_erddap_grid(text):
    """ERDDAP griddap CSV (time,[zlev,]lat,lon,value; 2 header rows) →
    (ISO date, [(lon, lat, value)]) with NaN cells (land) dropped."""
    rows = list(csv.reader(io.StringIO(text or "")))[2:]
    if not rows:
        return None
    cells = []
    for r in rows:
        v = _f(r[-1]) if r[-1] not in ("NaN", "") else None
        if v is not None:
            lon = float(r[-2])
            cells.append((lon - 360 if lon > 180 else lon, float(r[-3]), v))
    return (rows[0][0][:10], cells) if cells else None


def parse_ao(text):
    out = []
    for ln in text.splitlines():
        p = ln.split()
        if len(p) == 3:
            try:
                out.append((datetime.date(int(p[0]), int(p[1]), 15), float(p[2])))
            except ValueError:
                pass
    return out


def parse_kp(payload):
    out = []
    for r in payload or []:
        if isinstance(r, dict):
            t, k = r.get("time_tag"), _f(r.get("Kp"))
        elif isinstance(r, list) and r and r[0] != "time_tag":
            t, k = r[0], _f(r[1])
        else:
            continue
        if t and k is not None:
            out.append((str(t)[:16].replace("T", " "), k))
    return out


def parse_quakes(payload):
    out = []
    for f in (payload or {}).get("features") or []:
        p, g = f.get("properties") or {}, _lonlat(f.get("geometry"))
        if p.get("mag") is None or not g:
            continue
        t = datetime.datetime.fromtimestamp(p["time"] / 1000, tz=datetime.timezone.utc)
        out.append({"id": f.get("id"), "mag": round(p["mag"], 1), "place": p.get("place") or "",
                    "time": t.strftime("%Y-%m-%d %H:%M"), "lon": g[0], "lat": g[1],
                    "tsunami": bool(p.get("tsunami"))})
    return sorted(out, key=lambda q: q["time"])


GDACS_TYPES = {"EQ": "地震", "TC": "熱帶氣旋", "FL": "洪水", "VO": "火山", "DR": "乾旱", "WF": "野火"}


def parse_gdacs(payload):
    out = []
    for f in (payload or {}).get("features") or []:
        p, g = f.get("properties") or {}, _lonlat(f.get("geometry"))
        if p.get("eventtype") not in GDACS_TYPES or not g:
            continue
        sev = (p.get("severitydata") or {}).get("severitytext") or ""
        out.append({"id": f"{p['eventtype']}{p.get('eventid')}", "type": p["eventtype"],
                    "alert": p.get("alertlevel") or "", "name": p.get("eventname") or p.get("name") or "",
                    "country": ", ".join(x.strip() for x in (p.get("country") or "").split(",") if x.strip()),
                    "from": (p.get("fromdate") or "")[:10], "to": (p.get("todate") or "")[:10],
                    "current": str(p.get("iscurrent")).lower() == "true",
                    "severity": sev[:80], "lon": g[0], "lat": g[1]})
    return out


def parse_eonet(payload):
    out = []
    for ev in (payload or {}).get("events") or []:
        geo = (ev.get("geometry") or [{}])[-1]
        ll = _lonlat(geo)
        if not ll:
            continue
        lon, lat = ll
        out.append({"id": ev.get("id"), "title": ev.get("title") or "",
                    "category": (ev.get("categories") or [{}])[0].get("id"),
                    "date": (geo.get("date") or "")[:10], "lon": lon, "lat": lat})
    return out


def parse_coral(payload):
    """CRW virtual stations: [(name, lon, lat, alert 0–7, dhw)] (alert ≥3 = Alert Level 1+)."""
    out = []
    for f in (payload or {}).get("features") or []:
        p, g = f.get("properties") or {}, _lonlat(f.get("geometry"))
        try:
            a = int(p.get("alert"))
        except (TypeError, ValueError):
            continue
        if g:
            out.append((p.get("name") or "", g[0], g[1], a, _f(p.get("dhw"))))
    return out


def parse_owid(text, entities=OWID_ENTITIES):
    out = {}
    for r in csv.DictReader(io.StringIO(text or "")):
        e = r.get("entity")
        if e in entities:
            keys = [k for k in r if k not in ("entity", "code", "year")]
            v = _f(r[keys[0]]) if keys else None
            if v is not None:
                out.setdefault(e, []).append((int(r["year"]), v))
    return {k: sorted(v) for k, v in out.items()}


# ---- fetchers ----------------------------------------------------------------------------
def fetch(name):
    """Raw text for a URLS key (None on failure)."""
    return _get(URLS[name], timeout=90)


def fetch_volcano():
    text = _get(URLS["volcano"])
    if not text:
        return None
    try:
        import feedparser
        f = feedparser.parse(text)
        return [{"title": e.get("title", ""), "published": (e.get("published") or "")[:16]}
                for e in f.entries]
    except Exception as exc:  # noqa: BLE001 — feedparser absent / malformed feed
        log.info("volcano RSS parse failed: %s", exc)
        return None


def _multi(url_base, places, params):
    lat = ",".join(str(p[1]) for p in places)
    lon = ",".join(str(p[2]) for p in places)
    js = _json(_get(f"{url_base}?latitude={lat}&longitude={lon}&{params}"))
    if js is None:
        return None
    return js if isinstance(js, list) else [js]


def fetch_taiwan_weather():
    js = _multi("https://api.open-meteo.com/v1/forecast", TW_CITIES,
                "daily=temperature_2m_max,temperature_2m_min,precipitation_sum&past_days=7"
                "&forecast_days=7&timezone=Asia%2FTaipei")
    if not js:
        return None
    return {c[0]: j.get("daily") for c, j in zip(TW_CITIES, js)}


def fetch_taiwan_air():
    js = _multi("https://air-quality-api.open-meteo.com/v1/air-quality", TW_CITIES,
                "hourly=pm2_5&past_days=30&forecast_days=1&timezone=Asia%2FTaipei")
    if not js:
        return None
    out = {}
    for c, j in zip(TW_CITIES, js):
        days = {}
        h = j.get("hourly") or {}
        for t, v in zip(h.get("time") or [], h.get("pm2_5") or []):
            if v is not None:
                days.setdefault(t[:10], []).append(v)
        out[c[0]] = [(k, round(sum(v) / len(v), 1)) for k, v in sorted(days.items())]
    return out


TW_CLIMATE_POINT = ("台北", 25.03, 121.56)


def fetch_taiwan_climate(today):
    """Open-Meteo ERA5 archive for Taipei, 1940-01-01 → today−6 (archive lag ~5 d):
    {"time": [...], "temp": [...], "precip": [...]} or None. One request, ~600 KB."""
    end = (today - datetime.timedelta(days=6)).isoformat()
    _, lat, lon = TW_CLIMATE_POINT
    js = _json(_get("https://archive-api.open-meteo.com/v1/archive?"
                    f"latitude={lat}&longitude={lon}&start_date=1940-01-01&end_date={end}"
                    "&daily=temperature_2m_mean,precipitation_sum&timezone=Asia%2FTaipei", timeout=120))
    d = (js or {}).get("daily") or {}
    if not d.get("time"):
        return None
    return {"time": d["time"], "temp": d.get("temperature_2m_mean") or [],
            "precip": d.get("precipitation_sum") or []}


def fetch_taiwan_rivers(today):
    """Daily discharge: last 3 years (for P90/P99 flood thresholds) + 7-day forecast."""
    start = (today - datetime.timedelta(days=3 * 365)).isoformat()
    end = (today + datetime.timedelta(days=7)).isoformat()
    js = _multi("https://flood-api.open-meteo.com/v1/flood", TW_RIVERS,
                f"daily=river_discharge&start_date={start}&end_date={end}")
    if not js:
        return None
    out = {}
    for r, j in zip(TW_RIVERS, js):
        d = j.get("daily") or {}
        out[r[0]] = [(t, v) for t, v in zip(d.get("time") or [], d.get("river_discharge") or [])
                     if v is not None]
    return out
