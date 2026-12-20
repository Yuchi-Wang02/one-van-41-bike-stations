"""Write docs/data/film.js: the 12 festival weekend days for the moving maps on the site.

    python -m playbook.film

Three plans are replayed once more, this time with a log of every event. Stations are numbered as in results/where_trips_fail.csv.
Times are minutes after midnight.

failed  three numbers for each failed trip: time, station, station the rider is sent on to (-1: there was no bike, or no dock anywhere)
van     four numbers for each stop: the van comes, station (-1: the depot), the van leaves, bikes (+ brought, - taken)
"""
import json

import pandas as pd

from . import config as cfg, experiments as ex
from .data import km
from .replay import DEPOT, replay

PLANS = {"nobody": ex.NOBODY, "all": ex.ONE_VAN, "parked": ex.RUN_SHEET}


def minutes(days, a, b):
    """How long a van drives from a to b, as in replay.py."""
    distance = 0 if a == b else cfg.DEPOT_KM if DEPOT in (a, b) else km(days.where[a], days.where[b])
    return distance * cfg.ROAD_FACTOR / cfg.VAN_KMH * 60


def failed_trips(log, number):
    out = []
    for i, (t, station, what, _) in enumerate(log):
        if what in ("no bike", "no dock"):
            then = log[i + 1] if i + 1 < len(log) else (None, None, None, None)
            out += [round(t), number[station], number[then[1]] if what == "no dock" and then[0] == t and then[2] == "in (sent on)" else -1]
    return out


def van_stops(log, opening):
    """(time, station, bikes) of each stop. The log has the bikes at the station after the stop; the line before has them before it."""
    stock, out = {DEPOT: 0}, []
    for t, station, what, bikes in log:
        if what == "van":
            out.append((t, station, bikes - stock.get(station, opening.get(station))))
        stock[station] = bikes
    return out


def way_around(days, stops):
    """The van that serves all stations starts at 14th St. It stays at a station until its next job, and then drives there."""
    stops = [(cfg.VAN_HOURS[0] * 60, cfg.S14, 0)] + stops
    way = []
    for i, (t, station, bikes) in enumerate(stops):
        ready = t + (cfg.VAN_STOP_MIN + cfg.VAN_BIKE_MIN * abs(bikes) if bikes else 0)
        way.append((t, station, max(ready, stops[i + 1][0] - minutes(days, station, stops[i + 1][1])) if i + 1 < len(stops) else ready, bikes))
    return way


def way_to_the_depot(stops, shift):
    """The parked van: from the depot to 14th St, to the depot and back with each load, and home at the end."""
    drive, here = minutes(None, cfg.S14, DEPOT), shift[0] * 60
    way = [(here - drive, DEPOT, here - drive, 0)]
    for t, station, bikes in stops:
        work = cfg.VAN_STOP_MIN + cfg.VAN_BIKE_MIN * abs(bikes)
        way += [(here, station, t + work, bikes), (t + work + drive, DEPOT, t + 2 * work + drive, -bikes)]
        here = t + 2 * (work + drive)
    end = max(here, shift[1] * 60)
    return way + [(here, cfg.S14, end, 0), (end + drive, DEPOT, end + drive, 0)]


def main():
    days = ex.test_days()
    opening = {s: round(cfg.OPENING * n) for s, n in days.docks.items()}
    where = pd.read_csv(cfg.RESULTS / "where_trips_fail.csv", dtype={"station": str})
    published = pd.read_csv(cfg.RESULTS / "compare_plans.csv").set_index(["plan", "day"])
    number = {s: i for i, s in enumerate(where.station)}
    film = []
    for day in cfg.TEST_DAYS:
        row = {"day": day, "trips": len(days.trips[day])}
        for key, plan in PLANS.items():
            log, options = [], ex.PLANS[plan](day)
            r = replay(days, day, opening, record=log, **options)
            assert r["failed"] == published.failed[plan, day] and abs(r["hours"] - published.hours[plan, day]) < .001, (day, plan)
            stops = van_stops(log, opening)
            way = way_around(days, stops) if key == "all" else way_to_the_depot(stops, options["parked"][cfg.S14]) if key == "parked" else []
            row[key] = {"failed": failed_trips(log, number), "hours": round(r["hours"], 1),
                        "van": [x for t, s, off, bikes in way for x in (round(t, 1), number.get(s, -1), round(off, 1), bikes)]}
            assert len(row[key]["failed"]) == 3 * r["failed"]
        film.append(row)
    text = json.dumps({"home": number[cfg.S14], "next": number[cfg.S12], "days": film}, separators=(",", ":"), default=lambda x: x.item())
    (cfg.SITE_DATA / "film.js").write_text(f"window.FILM = {text};\n")
    print(f"docs/data/film.js, {len(text) / 1000:.0f} KB:", ", ".join(f"{key} {sum(len(d[key]['failed']) // 3 for d in film):,} failed trips" for key in PLANS))


if __name__ == "__main__":
    main()
