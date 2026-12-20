"""Read the official trip files and prepare what the experiments need."""
import json
import math
import zipfile
from functools import lru_cache

import pandas as pd

from . import config as cfg

COLUMNS = ["ride_id", "rideable_type", "started_at", "ended_at", "start_station_id", "start_station_name", "end_station_id",
           "start_lat", "start_lng", "member_casual"]


def km(a, b):
    """Great-circle distance in km between two (lat, lon) points."""
    p, q, r, t = map(math.radians, (*a, *b))
    h = math.sin((p - r) / 2) ** 2 + math.cos(p) * math.cos(r) * math.sin((q - t) / 2) ** 2
    return 2 * 6371.0088 * math.asin(math.sqrt(h))


def read_month(year):
    """One March file, cleaned: unique rides, no ride that ends before it starts."""
    path = cfg.RAW / f"{year}03-capitalbikeshare-tripdata.zip"
    with zipfile.ZipFile(path) as z:
        names = [n for n in z.namelist() if n.endswith(".csv") and not n.startswith("__MACOSX")]
        t = pd.concat([pd.read_csv(z.open(n), usecols=COLUMNS, dtype={"start_station_id": str, "end_station_id": str})
                       for n in names], ignore_index=True)
    records = len(t)
    t = t.drop_duplicates("ride_id")
    for c in ("start_station_id", "end_station_id"):
        t[c] = t[c].str.replace(r"\.0$", "", regex=True)
    t["start"] = pd.to_datetime(t.started_at, format="ISO8601")
    t["end"] = pd.to_datetime(t.ended_at, format="ISO8601")
    t = t[t.end >= t.start].drop(columns=["started_at", "ended_at"])
    t["year"] = year
    return t, records


@lru_cache(maxsize=None)
def load_trips():
    """All trips of all study years. Returns (trips, number of records in the files)."""
    parts = [read_month(y) for y in cfg.YEARS]
    trips = pd.concat([p[0] for p in parts], ignore_index=True)
    trips["start_day"] = trips.start.dt.strftime("%Y-%m-%d")
    trips["end_day"] = trips.end.dt.strftime("%Y-%m-%d")
    return trips, sum(p[1] for p in parts)


@lru_cache(maxsize=None)
def station_table():
    """Stations near the Tidal Basin, with their position, dock count and the years they existed."""
    listed = json.loads((cfg.ROOT / "data" / "station_docks.json").read_text())["stations"]
    trips, _ = load_trips()
    rows = {}
    for (year, sid), g in trips.dropna(subset=["start_station_id"]).groupby(["year", "start_station_id"]):
        here = (g.start_lat.median(), g.start_lng.median())
        if km(here, cfg.CENTER) > cfg.RADIUS_KM:
            continue
        s = rows.setdefault(sid, {"station": sid, "years": []})
        s["years"].append(int(year))
        known = listed.get(sid)
        s["name"] = known["name"] if known else f"{g.start_station_name.iloc[0]} (closed since)"
        s["lat"], s["lon"] = (known["lat"], known["lon"]) if known else here
        s["docks"] = known["docks"] if known else cfg.UNKNOWN_DOCKS
    return {k: rows[k] for k in sorted(rows)}


def stations_in(year):
    return [s for s, r in station_table().items() if year in r["years"]]
