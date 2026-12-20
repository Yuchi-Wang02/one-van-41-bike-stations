"""Load the trips into SQLite (built into Python) and run every query in this folder.

    python sql/run_sql.py
"""
import sqlite3
import sys
from pathlib import Path

import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from playbook import config as cfg                          # noqa: E402
from playbook.bloom import weekends                         # noqa: E402
from playbook.data import load_trips, station_table         # noqa: E402


def build():
    trips, _ = load_trips()
    db = sqlite3.connect(":memory:")
    pd.DataFrame({
        "start_day": trips.start_day, "start_hour": trips.start.dt.hour, "start_time": trips.start.dt.strftime("%H:%M:%S.%f"),
        "end_day": trips.end_day, "end_hour": trips.end.dt.hour, "end_time": trips.end.dt.strftime("%H:%M:%S.%f"),
        "start_station": trips.start_station_id, "start_name": trips.start_station_name, "end_station": trips.end_station_id,
        "minutes": (trips.end - trips.start).dt.total_seconds() / 60, "bike": trips.rideable_type, "rider": trips.member_casual,
    }).to_sql("trips", db, index=False, chunksize=100_000)
    rows = [(d, y, round((int(w[0][-2:]) - 2) / 7) + 1) for y in cfg.YEARS for w in weekends(y) for d in w]
    pd.DataFrame(rows, columns=["day", "year", "position"]).to_sql("weekends", db, index=False)
    basin = [(s, y) for s, r in station_table().items() for y in r["years"]]
    pd.DataFrame(basin, columns=["station", "year"]).to_sql("basin_stations", db, index=False)
    db.execute("CREATE INDEX by_start ON trips (start_day, start_station)")
    db.execute("CREATE INDEX by_end ON trips (end_day, end_station)")
    run(db, "02_bikes_that_left_without_a_trip.sql")[["day"]].to_sql("overflow_days", db, index=False)
    return db


def run(db, name):
    return pd.read_sql_query((HERE / name).read_text(), db)


if __name__ == "__main__":
    database = build()
    out = cfg.RESULTS / "sql"
    out.mkdir(parents=True, exist_ok=True)
    for q in sorted(HERE.glob("*.sql")):
        answer = run(database, q.name)
        answer.to_csv(out / f"{q.stem}.csv", index=False)
        print(f"\n{q.name}\n{answer.to_string(index=False)}")
