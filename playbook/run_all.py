"""Run every experiment and write results/. A few minutes on a laptop.

    python -m playbook.run_all
"""
import json
import time

import pandas as pd

from . import bloom, config as cfg, experiments as ex, forecast
from .data import load_trips, station_table


def main():
    began = time.time()
    cfg.RESULTS.mkdir(exist_ok=True)
    tables = {}

    def keep(name, rows):
        tables[name] = pd.DataFrame(rows)
        tables[name].to_csv(cfg.RESULTS / f"{name}.csv", index=False, float_format="%.4f")
        print(f"{time.time() - began:6.0f} s  {name} ({len(tables[name])} rows)", flush=True)
        return rows

    trips, records = load_trips()
    keep("bloom_weekends", bloom.weekend_table())
    keep("bloom_rings", bloom.rings())
    keep("bloom_neighbourhoods", bloom.neighbourhoods())
    for f in (ex.overflow_days, ex.hidden_moves, ex.pooled_floor, ex.gate, ex.clock_out, ex.compare_plans, ex.where_trips_fail,
              ex.shuttle_settings, ex.more_docks, ex.which_hours, ex.bikes_to_leave, ex.what_if, ex.van_speeds, ex.how_full_is_the_area):
        keep(f.__name__, f())
    choices = [keep(f.__name__, f()) for f in (ex.which_station, ex.nobody_settings, ex.parked_settings, ex.van_settings)]
    keep("held_out", ex.held_out(*choices))
    by_year = {y: forecast.facts(y, trips[trips.year == y]) for y in cfg.YEARS}
    rehearsal, brier = forecast.score(forecast.claims([by_year[y] for y in cfg.YEARS[:-1]]), by_year[cfg.YEARS[-1]])
    keep("rehearsal_2026", rehearsal)
    if not forecast.FROZEN.exists():
        forecast.freeze([by_year[y] for y in cfg.YEARS])
    summary = summarise(tables, trips, records, by_year, brier)
    (cfg.RESULTS / "summary.json").write_text(json.dumps(summary, indent=1, default=_plain) + "\n")
    print(f"{time.time() - began:6.0f} s  done")


def summarise(t, trips, records, by_year, brier):
    """Every number quoted in the README, the run sheet and the site."""
    over, held, gate, weekends = t["overflow_days"], t["held_out"], t["gate"], t["bloom_weekends"]
    hero = over[over.day == "2025-03-30"].iloc[0]
    plans = t["compare_plans"].groupby("plan", sort=False)[["failed", "at_14th", "hours", "moved", "stops"]].sum()
    nobody = plans.loc[ex.NOBODY]
    out = t["hidden_moves"]
    on_those_days = out[out.day.isin(over[over.classic_taken_out > 0].day)]
    refused = t["clock_out"].groupby("go_home").refused.sum()
    rules = t["van_settings"][(t["van_settings"].opening_level == cfg.OPENING) & (t["van_settings"].plan == ex.ONE_VAN)].failed
    alone = held.groupby("plan", sort=False).failed.sum()
    by_day = t["compare_plans"].pivot_table(index="day", columns="plan", values="failed")
    busiest = sorted(by_day[ex.NOBODY].nlargest(4).index)
    speeds = t["van_speeds"].groupby("plan").failed
    racks = t["where_trips_fail"][t["where_trips_fail"].station != cfg.S14]
    ring = lambda part: {"racks": len(part), "nobody": int(part.nobody.sum()), "run_sheet": int(part.run_sheet.sum()), "change": float(part.run_sheet.sum() / part.nobody.sum() - 1)}
    area = t["how_full_is_the_area"]
    peak = area[area.day == "2025-03-29"].sort_values("share_full").iloc[-1]
    return {
        "data": {"records": records, "trips": len(trips), "march_days": len(cfg.MARCH_DAYS), "weekend_days": len(cfg.WEEKEND_DAYS),
                 "test_days": cfg.TEST_DAYS, "stations": {y: sum(y in r["years"] for r in station_table().values()) for y in cfg.YEARS}},
        "proof": {"day": hero.day, "docks": cfg.DOCKS_14, "biggest_rise": hero.classic_biggest_rise, "taken_out": hero.classic_taken_out,
                  "all_bikes": hero.all_bikes_taken_out, "with_twice_the_docks": hero.classic_if_twice_the_docks,
                  "overflow_days": int((over.classic_taken_out > 0).sum()),
                  "by_day": {r.day: r.classic_taken_out for r in over.itertuples() if r.classic_taken_out},
                  "all_bikes_by_day": {r.day: r.all_bikes_taken_out for r in over.itertuples() if r.all_bikes_taken_out},
                  "total": int(over.classic_taken_out.sum()), "total_all_bikes": int(over.all_bikes_taken_out.sum()),
                  "share_of_all_moves_near_the_basin": float(on_those_days[on_those_days.station == cfg.S14].taken_out.sum() / on_those_days.taken_out.sum())},
        "when": {"festival_weekend_days": len(cfg.TEST_DAYS), "of_which_overflow": int((over.festival_weekend & (over.classic_taken_out > 0)).sum()),
                 "earlier_weekend_days": len(cfg.WEEKEND_DAYS) - len(cfg.TEST_DAYS),
                 "earlier_overflow": int((over.weekend & ~over.festival_weekend & (over.classic_taken_out > 0)).sum()),
                 "weekdays": len(cfg.MARCH_DAYS) - len(cfg.WEEKEND_DAYS), "weekday_overflow": int((~over.weekend & (over.classic_taken_out > 0)).sum()),
                 "rule_right": int((over.net_by_1pm.ge(cfg.GATE) == over.all_bikes_taken_out.gt(0)).sum()),
                 "held_out_caught": int(gate.caught.sum()), "held_out_false_alarms": int(gate.false_alarms.sum())},
        "crowd": {"same_weekend_mid_march": {int(r.year): r.basin_share for r in weekends[weekends.position == 3].itertuples()},
                  **bloom.exact_test(), "neighbourhoods": len(t["bloom_neighbourhoods"]), "highest_other_rise": float(t["bloom_neighbourhoods"].rise.max())},
        "trips_replayed": int(sum(len(v) for v in ex.test_days().trips.values())),
        "plans": {p: {"failed": int(r.failed), "change": float(r.failed / nobody.failed - 1), "hours": float(r.hours),
                      "kept_per_hour": float((nobody.failed - r.failed) / r.hours) if r.hours else None,
                      "at_14th": int(r.at_14th), "elsewhere": int(r.failed - r.at_14th), "bikes_moved": int(r.moved), "loads_or_stops": int(r.stops)}
                  for p, r in plans.iterrows()},
        "other_racks": {"within_1_km": ring(racks[racks.km_from_14th < 1]), "farther": ring(racks[racks.km_from_14th >= 1])},
        "held_out": {p: {"failed": int(n), "change": float(n / alone[ex.NOBODY] - 1), "by_year": {int(r.held_out): int(r.failed) for r in held[held.plan == p].itertuples()}}
                     for p, n in alone.items()},
        "busiest_days": {"days": busiest, **{where: {p: int(part[p].sum()) for p in (ex.NOBODY, ex.ONE_VAN, ex.RUN_SHEET)}
                                             for where, part in (("on_them", by_day.loc[busiest]), ("on_the_other_8", by_day.drop(busiest)))}},
        "speed_14_to_16_kmh": {p: {"lowest": int(speeds.min()[p]), "highest": int(speeds.max()[p])} for p in speeds.groups},
        "van_rules": {"tried": len(rules), "best": int(rules.min()), "middle": float(rules.median()), "worst": int(rules.max())},
        "rack": {"nobody": int(refused["never came"]), "van_until_1pm": int(refused["13:00"]), "van_until_4pm": int(refused["16:00"]),
                 "van_until_5pm": int(refused["17:00"]), "van_until_6pm": int(refused["18:00"])},
        "pooled": {"moved_at_both": int(t["pooled_floor"][["out_at_14th", "in_at_12th", "out_at_12th"]].to_numpy().sum()),
                   "moved_if_one_rack": int(t["pooled_floor"].moved_if_one_rack.sum())},
        "area_fullest": {"day": peak.day, "time": peak.time, "share": float(peak.share_full)},
        "forecast": {"facts": by_year, "rehearsal_right": int(t["rehearsal_2026"].right.sum()), "rehearsal_claims": len(t["rehearsal_2026"]), "rehearsal_brier": brier},
    }


def _plain(x):
    return x.item() if hasattr(x, "item") else str(x)


if __name__ == "__main__":
    main()
