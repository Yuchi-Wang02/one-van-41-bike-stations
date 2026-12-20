"""Write docs/data/site.js: everything the web page draws, taken from results/ and the trip files.

    python -m playbook.site_data
"""
import json

import numpy as np
import pandas as pd

from . import bloom, config as cfg, experiments as ex
from .rack import one_day


def rise_by_step(moves, minutes):
    """Running count above its lowest point so far: the highest value in each time step of the day."""
    edges = np.arange(0, 24 * 60 + 1, minutes)
    out, k, now, low, level = [], 0, 0, 0, 0
    for end in edges[1:]:
        top = level
        while k < len(moves) and moves[k][0] < end:
            now += moves[k][1]
            low = min(low, now)
            level = now - low
            top = max(top, level)
            k += 1
        out.append(top)
        level = now - low
    return out


def when(refusals, minutes=10):
    """Riders refused, as [time step since 05:00, riders] pairs."""
    steps = [int((minute - cfg.DAY_START_H * 60) // minutes) for minute, _ in refusals]
    return [[k, steps.count(k)] for k in sorted(set(steps))]


def road(moves, opening, minutes=10):
    """Bikes that would stand at the rack if it had endless docks, from 05:00, highest value per step."""
    out, k, level = [], 0, opening
    for end in range(cfg.DAY_START_H * 60 + minutes, 24 * 60 + 1, minutes):
        top = level
        while k < len(moves) and moves[k][0] < end:
            level = max(0, level + moves[k][1])
            top = max(top, level)
            k += 1
        out.append(top)
    return out


DEPOTS = (1, 2, 4)      # km, the three buttons on the page


def main():
    full, opening = ex.whole_march(0), round(cfg.OPENING * cfg.DOCKS_14)
    read = lambda name: pd.read_csv(cfg.RESULTS / f"{name}.csv")
    over = read("overflow_days").set_index("day")
    classic = {d: full.moves(d, classic_only=True).get(cfg.S14, []) for d in cfg.MARCH_DAYS}
    march = [{"day": d, "out": int(over.classic_taken_out[d]), "weekend": bool(over.weekend[d]), "festival": bool(over.festival_weekend[d]),
              "rise": rise_by_step(classic[d], 30)} for d in cfg.MARCH_DAYS]

    hero = "2025-03-30"
    run, low, level, first, top = 0, 0, 0, None, (0, 0)
    for minute, step in classic[hero]:
        run += step
        low = min(low, run)
        level = run - low
        if level > cfg.DOCKS_14 and first is None:
            first = minute
        if level > top[1]:
            top = (minute, level)
    proof = {"day": hero, "rise": rise_by_step(classic[hero], 10), "first_over": int(first), "top_at": int(top[0]), "top": top[1]}

    home = []
    for d in cfg.TEST_DAYS:
        moves, van = ex._rack(d), {}
        for km in DEPOTS:
            day = lambda end: one_day(moves, cfg.DOCKS_14, opening, (cfg.SHIFT[0], end), km)
            van[km] = {"loads": [[int(m), n] for m, n in day(24)["loads"]], "refused": {half * 30: when(day(half / 2)["refusals"]) for half in range(22, 45)}}
        home.append({"day": d, "road": road(moves, opening), "never": when(one_day(moves, cfg.DOCKS_14, opening)["refusals"]), "van": van})

    plans, summary = read("compare_plans"), json.loads((cfg.RESULTS / "summary.json").read_text())
    by_day = plans.pivot_table(index="plan", columns="day", values="failed", sort=False)
    site = {
        "docks": cfg.DOCKS_14, "opening": opening, "arrive": cfg.SHIFT[0] * 60, "peakBloom": cfg.PEAK_BLOOM, "march": march, "proof": proof, "home": home,
        "plans": [{"name": p, "failed": v["failed"], "hours": round(v["hours"]), "perHour": v["kept_per_hour"] and round(v["kept_per_hour"]),
                   "byDay": [int(x) for x in by_day.loc[p]]} for p, v in summary["plans"].items()],
        "racks": [{"name": r.name, "x": round(r.km_east, 3), "y": round(r.km_north, 3), "nobody": r.nobody, "sheet": r.run_sheet}
                  for r in read("where_trips_fail").drop(columns="station").itertuples(index=False)],
        "testDays": cfg.TEST_DAYS,
        "weekends": [{"year": int(r.year), "position": int(r.position), "saturday": r.saturday, "share": round(100 * r.basin_share, 1),
                      "peak": bool(r.is_peak_weekend)} for r in pd.DataFrame(bloom.weekend_table()).itertuples()],
        "otherRises": sorted(round(x, 3) for x in read("bloom_neighbourhoods")["rise"]), "basinRise": round(summary["crowd"]["rise"], 2),
        "claims": json.loads((cfg.ROOT / "predictions" / "2027.json").read_text())["claims"],
        "sql": (cfg.ROOT / "sql" / "02_bikes_that_left_without_a_trip.sql").read_text(),
        "feed": {"url": "https://gbfs.lyft.com/gbfs/2.3/dca-cabi/en/station_status.json",
                 "id": json.loads((cfg.ROOT / "data" / "station_docks.json").read_text())["stations"][cfg.S14]["feed_id"]},
    }
    cfg.SITE_DATA.mkdir(parents=True, exist_ok=True)
    text = "window.PLAYBOOK = " + json.dumps(site, separators=(",", ":"), default=lambda x: x.item()) + ";\n"
    (cfg.SITE_DATA / "site.js").write_text(text)
    print(f"docs/data/site.js, {len(text) / 1000:.0f} KB; first bike too many {first / 60:.2f} h, top {top}")


if __name__ == "__main__":
    main()
