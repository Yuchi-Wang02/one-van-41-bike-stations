"""The experiments. Each function returns tidy rows; run_all.py writes them to results/."""
import os
from concurrent.futures import ProcessPoolExecutor
from functools import lru_cache
from itertools import product

import numpy as np

from . import config as cfg
from .data import km, station_table, stations_in
from .hidden import minimum_moves
from .rack import crossings, net_by, one_day
from .replay import Days, replay

PARKED = {"parked": {cfg.S14: cfg.SHIFT}}
SHUTTLE = (26, 5)        # run it when 14th St holds 26 bikes and 12th St has 5 free docks: the best of 35 settings, see shuttle_settings()


def run_sheet(day):
    """The parked van's day: until 5 pm, or only until 1 pm when the count says the day is quiet."""
    busy = net_by(_rack(day), cfg.GATE_HOUR) >= cfg.GATE
    return {"parked": {cfg.S14: (cfg.SHIFT[0], cfg.SHIFT[1] if busy else cfg.GATE_HOUR)}}


def then_the_other_racks(day):
    """The run sheet, but on quiet days the van does not go home at 1 pm: it serves all stations until 5 pm."""
    sheet = run_sheet(day)
    goes_home = sheet["parked"][cfg.S14][1]
    return sheet if goes_home == cfg.SHIFT[1] else {**sheet, "vans": 1, "van_hours": (goes_home, cfg.SHIFT[1])}


NOBODY, SHUTTLING, REWARD = "Nobody helps", "Shuttle bikes 324 m to 12th St", "Reward riders who return at 12th St"
ONE_VAN, TWO_VANS = "One van for all stations, 8 am to 8 pm", "Two vans for all stations, 8 am to 8 pm"
SAME_HOURS = "One van for all stations, 10 am to 5 pm"
FIRST, FIRST_SAME_HOURS = "One van for all stations, 14th St first, 8 am to 8 pm", "One van for all stations, 14th St first, 10 am to 5 pm"
PARKED_VAN, RUN_SHEET = "One van parked at 14th St, 10 am to 5 pm", "The run sheet: the parked van, home at 1 pm on quiet days"
WITH_CORRAL, WITH_VAN = "The run sheet and a staffed corral", "The run sheet and a second van for all stations"
NOT_HOME = "The run sheet, but on quiet days all stations until 5 pm"
PLANS = {   # what each plan adds to "nobody helps" on a given day
    NOBODY: lambda day: {},
    SHUTTLING: lambda day: {"shuttle": SHUTTLE},
    REWARD: lambda day: {"points": 0.5},
    SAME_HOURS: lambda day: {"vans": 1, "van_hours": cfg.SHIFT},
    ONE_VAN: lambda day: {"vans": 1},
    FIRST_SAME_HOURS: lambda day: {"vans": 1, "van_hours": cfg.SHIFT, "first": cfg.S14},
    FIRST: lambda day: {"vans": 1, "first": cfg.S14},
    PARKED_VAN: lambda day: PARKED,
    RUN_SHEET: run_sheet,
    NOT_HOME: then_the_other_racks,
    WITH_CORRAL: lambda day: {**run_sheet(day), "corral": True},
    WITH_VAN: lambda day: {**run_sheet(day), "vans": 1},
    TWO_VANS: lambda day: {"vans": 2},
}
LEVELS = [0.10, 0.15, 0.20, 0.25, 0.30, 0.35, 0.40, 0.45, 0.50]


@lru_cache(maxsize=None)
def test_days():
    return Days(cfg.TEST_DAYS)


@lru_cache(maxsize=None)
def whole_march(from_hour=0):
    return Days(cfg.MARCH_DAYS, from_hour=from_hour)


def _run(job):
    day, level, options = job
    days = test_days()
    r = replay(days, day, {s: round(level * n) for s, n in days.docks.items()}, **options)
    return {k: r[k] for k in ("failed", "no_bike", "no_dock", "at_14th", "hours", "moved", "stops", "beside")}


@lru_cache(maxsize=None)
def _workers():
    """Up to four processes for all experiments. Each of them reads the trip files once and needs about 1.3 GB."""
    test_days()
    return ProcessPoolExecutor(max_workers=min(4, max(1, (os.cpu_count() or 2) - 1)))


def run_jobs(jobs):
    """Many replays in parallel, results in the order of the jobs."""
    return list(_workers().map(_run, jobs, chunksize=12))


def score(settings, options, level=lambda setting: cfg.OPENING):
    """Failed trips of each setting on the test days, year by year and together."""
    return score_by_day(settings, lambda z, day: options(z), level)


def score_by_day(settings, options, level=lambda setting: cfg.OPENING):
    """The same for a plan that depends on the day."""
    results = iter(run_jobs([(d, level(z), options(z, d)) for z in settings for d in cfg.TEST_DAYS]))
    rows = []
    for _ in settings:
        failed = {d: next(results)["failed"] for d in cfg.TEST_DAYS}
        by_year = {f"failed_{y}": sum(n for d, n in failed.items() if d[:4] == str(y)) for y in cfg.YEARS}
        rows.append({"failed": sum(failed.values()), **by_year})
    return rows


# ---------------------------------------------------------------- what the trip file proves

def overflow_days():
    """14th St on all 93 March days: the floor on bikes taken out without a trip record."""
    full, from_five = whole_march(0), whole_march(cfg.DAY_START_H)
    rows = []
    for day in cfg.MARCH_DAYS:
        classic = full.moves(day, classic_only=True).get(cfg.S14, [])
        every = full.moves(day).get(cfg.S14, [])
        c, a = [v for _, v in classic], [v for _, v in every]
        run = np.cumsum([0] + c)
        rise = run - np.minimum.accumulate(run)
        since_five = from_five.moves(day).get(cfg.S14, [])
        over = crossings(since_five, cfg.DOCKS_14)
        rows.append({
            "day": day, "weekend": day in cfg.WEEKEND_DAYS, "festival_weekend": day in cfg.TEST_DAYS,
            "returns": a.count(1), "departures": a.count(-1), "classic_biggest_rise": int(rise.max()),
            "classic_taken_out": minimum_moves(c, cfg.DOCKS_14)["removed"], "all_bikes_taken_out": minimum_moves(a, cfg.DOCKS_14)["removed"],
            "classic_if_twice_the_docks": minimum_moves(c, 2 * cfg.DOCKS_14)["removed"],
            "net_by_1pm": net_by(since_five, cfg.GATE_HOUR), "first_overflow": _clock(over[0]) if over else "",
            "last_overflow": _clock(over[-1]) if over else ""})
    return rows


def pooled_floor():
    """If 14th and 12th St were one station with 54 docks: the most any shuttle between them could ever absorb. Classic bikes only."""
    full, rows = whole_march(0), []
    for r in overflow_days():
        if not r["classic_taken_out"]:
            continue
        a, b = (full.moves(r["day"], classic_only=True).get(s, []) for s in (cfg.S14, cfg.S12))
        one = lambda x, docks: minimum_moves([v for _, v in x], docks)
        alone, next_door = one(a, cfg.DOCKS_14), one(b, station_table()[cfg.S12]["docks"])
        rows.append({"day": r["day"], "out_at_14th": alone["removed"], "in_at_12th": next_door["added"], "out_at_12th": next_door["removed"],
                     "moved_if_one_rack": one(sorted(a + b), cfg.DOCKS_14 + station_table()[cfg.S12]["docks"])["moved"]})
    return rows


def hidden_moves():
    """The same floor for every station near the Basin, classic bikes only; rows with at least one move."""
    full, table = whole_march(0), station_table()
    rows = []
    for day in cfg.MARCH_DAYS:
        for s, steps in full.steps(day, classic_only=True).items():
            m = minimum_moves(steps, table[s]["docks"])
            if m["moved"]:
                rows.append({"day": day, "station": s, "name": table[s]["name"], "docks": table[s]["docks"],
                             "taken_out": m["removed"], "brought_in": m["added"]})
    return rows


# ---------------------------------------------------------------- one station, one van

def _rack(day):
    return test_days().moves(day).get(cfg.S14, [])


def clock_out():
    """When can the parked van go home? Every half hour from 11:00 to 22:00, at the 14th St station alone."""
    rows = []
    for day in cfg.TEST_DAYS:
        opening = round(cfg.OPENING * cfg.DOCKS_14)
        for half in [None, *range(22, 45)]:
            r = one_day(_rack(day), cfg.DOCKS_14, opening, half and (cfg.SHIFT[0], half / 2))
            rows.append({"day": day, "go_home": _clock(half * 30) if half else "never came", "loads": len(r["loads"]),
                         **{k: r[k] for k in ("carried", "refused", "refused_after", "no_dock", "no_bike")}})
    return rows


def gate():
    """The 1 pm rule on all 93 days, with the threshold chosen on two years and tested on the third.

    When several thresholds do equally well on the two years, the middle one is taken."""
    table = [(r["day"], r["net_by_1pm"], r["all_bikes_taken_out"] > 0) for r in overflow_days()]
    rows = []
    for year in cfg.YEARS:
        learn, held = [x for x in table if x[0][:4] != str(year)], [x for x in table if x[0][:4] == str(year)]
        errors = {k: sum((n >= k) != over for _, n, over in learn) for k in range(5, 60)}
        best = [k for k, e in errors.items() if e == min(errors.values())]
        pick = round((best[0] + best[-1]) / 2)
        rows.append({"held_out": year, "chosen_threshold": pick, "overflow_days": sum(o for *_, o in held),
                     "caught": sum(o and n >= pick for _, n, o in held), "quiet_days": sum(not o for *_, o in held),
                     "false_alarms": sum(not o and n >= pick for _, n, o in held)})
    return rows


# ---------------------------------------------------------------- all stations, every plan

def compare_plans():
    tags = [(name, d) for name in PLANS for d in cfg.TEST_DAYS]
    return [{"plan": n, "day": d, **r} for (n, d), r in zip(tags, run_jobs([(d, cfg.OPENING, PLANS[n](d)) for n, d in tags]))]


def where_trips_fail():
    """Failed trips at each station over the 12 days, with nobody and with the run sheet. Positions in km from 14th St."""
    days, table = test_days(), station_table()
    opening = {s: round(cfg.OPENING * n) for s, n in days.docks.items()}
    count = {p: dict.fromkeys(table, 0) for p in (NOBODY, RUN_SHEET)}
    for p, d in product(count, cfg.TEST_DAYS):
        r = replay(days, d, opening, **PLANS[p](d))
        for s in table:
            count[p][s] += r["no_bike_at"].get(s, 0) + r["no_dock_at"].get(s, 0)
    lat, lon = days.where[cfg.S14]
    return [{"station": s, "name": r["name"], "km_from_14th": km((lat, lon), (r["lat"], r["lon"])),
             "km_east": km((lat, lon), (lat, r["lon"])) * (1 if r["lon"] > lon else -1), "km_north": km((lat, lon), (r["lat"], lon)) * (1 if r["lat"] > lat else -1),
             "nobody": count[NOBODY][s], "run_sheet": count[RUN_SHEET][s]} for s, r in table.items()]


def shuttle_settings():
    """Give the shuttle its best chance: 35 trigger settings, scored on the test days themselves."""
    grid = list(product((14, 18, 20, 22, 24, 26, 27), (1, 5, 10, 15, 19)))
    return [{"bikes_at_14th": a, "free_docks_at_12th": b, **r} for (a, b), r in zip(grid, score(grid, lambda z: {"shuttle": z}))]


def more_docks():
    """How many docks at 14th St would do the van's job with nobody there?"""
    sizes = [27, 40, 60, 80, 100, 120, 140, 160, 200]
    return [{"docks_at_14th": n, **r} for n, r in zip(sizes, score(sizes, lambda n: {"docks_at": {cfg.S14: n}}))]


def which_station():
    """Park the same van at each station in turn and count the trips it keeps."""
    jobs = [(d, cfg.OPENING, {"parked": {s: cfg.SHIFT}}) for d in cfg.TEST_DAYS for s in stations_in(int(d[:4]))]
    nobody = dict(zip(cfg.TEST_DAYS, (r["failed"] for r in run_jobs([(d, cfg.OPENING, {}) for d in cfg.TEST_DAYS]))))
    table = station_table()
    tags = [(d, next(iter(o["parked"]))) for d, _, o in jobs]
    return [{"station": s, "name": table[s]["name"], "day": d, "kept": nobody[d] - r["failed"]} for (d, s), r in zip(tags, run_jobs(jobs))]


def which_hours():
    """The van parked at 14th St: every start with every end."""
    shifts = [(a, b) for a in (8, 9, 10, 11, 12, 13) for b in (12, 13, 14, 15, 16, 17, 18, 19, 20, 22) if b > a]
    return [{"from_hour": a, "to_hour": b, **r} for (a, b), r in zip(shifts, score(shifts, lambda z: {"parked": {cfg.S14: z}}))]


def bikes_to_leave():
    """How many bikes the parked van leaves in the station. Published: as many as at 05:00, which is 8."""
    numbers = list(range(0, 18, 2))
    return [{"leave": n, **r} for n, r in zip(numbers, score(numbers, lambda n: {**PARKED, "leave": n}))]


def nobody_settings():
    return [{"opening_level": x, **r} for x, r in zip(LEVELS, score(LEVELS, lambda x: {}, level=lambda x: x))]


def parked_settings():
    """The van parked at 14th St: five shifts of seven hours with nine opening levels."""
    grid = list(product(LEVELS, [(a, a + 7) for a in (8, 9, 10, 11, 12)]))
    return [{"opening_level": x, "from_hour": a, "to_hour": b, **r}
            for (x, (a, b)), r in zip(grid, score(grid, lambda z: {"parked": {cfg.S14: z[1]}}, level=lambda z: z[0]))]


VANS_FOR_ALL = {ONE_VAN: (None, cfg.VAN_HOURS), FIRST: (cfg.S14, cfg.VAN_HOURS), SAME_HOURS: (None, cfg.SHIFT), FIRST_SAME_HOURS: (cfg.S14, cfg.SHIFT)}


def van_settings():
    """The van that serves every station: 80 rules with nine opening levels, for each of the four plans above."""
    grid = list(product(VANS_FOR_ALL, LEVELS, (0.70, 0.75, 0.80, 0.85, 0.90), (0.30, 0.40, 0.50, 0.60), (0.05, 0.10, 0.15, 0.20)))
    options = lambda z: {"vans": 1, "first": VANS_FOR_ALL[z[0]][0], "van_hours": VANS_FOR_ALL[z[0]][1], "van_rule": z[2:]}
    return [{"plan": p, "opening_level": x, "fuller_than": a, "down_to": b, "emptier_than": c, **r}
            for (p, x, a, b, c), r in zip(grid, score(grid, options, level=lambda z: z[1]))]


def held_out(stations, nobody, parked, vans):
    """Choose every setting on two years and score it on the third. The arguments are the tables of the four functions above."""
    rows = []
    for year in cfg.YEARS:
        kept = {}
        for r in stations:
            if len(station_table()[r["station"]]["years"]) == len(cfg.YEARS) and r["day"][:4] != str(year):
                kept[r["station"]] = kept.get(r["station"], 0) + r["kept"]
        assert max(kept, key=kept.get) == cfg.S14                       # the other tables are about 14th St
        tables = {NOBODY: nobody, PARKED_VAN: parked, **{p: [r for r in vans if r["plan"] == p] for p in VANS_FOR_ALL}}
        for plan, table in tables.items():
            best = min(table, key=lambda r: r["failed"] - r[f"failed_{year}"])
            setting = {k: v for k, v in best.items() if k != "plan" and not k.startswith("failed")}
            rows.append({"held_out": year, "plan": plan, "failed": best[f"failed_{year}"], "chosen": "; ".join(f"{k} {v}" for k, v in setting.items())})
    return rows


WHAT_IF = {
    "As published": {},
    "20% fewer docks everywhere": {"docks_factor": 0.8},
    "20% more docks everywhere": {"docks_factor": 1.2},
    "Riders refused a dock leave the area": {"spill": False},
    "E-bikes may lock up beside a full station": {"ebikes_need_docks": False},
    "Vans at 10 km/h, not 15": {"van_kmh": 10.0},
    "Depot 1 km away": {"depot_km": 1.0},
    "Depot 3 km away": {"depot_km": 3.0},
    "Depot 4 km away": {"depot_km": 4.0},
    "No depot: vans unload only at other stations": {"depot_km": None},
}


def what_if():
    """Change one assumption at a time and see whether the order of the plans survives. The parked van cannot work without a depot."""
    tags = [(a, p, d) for a in WHAT_IF for p in (NOBODY, SHUTTLING, ONE_VAN, FIRST, RUN_SHEET, TWO_VANS) for d in cfg.TEST_DAYS
            if not (p == RUN_SHEET and "No depot" in a)]
    results = run_jobs([(d, cfg.OPENING, {**PLANS[p](d), **WHAT_IF[a]}) for a, p, d in tags])
    return [{"assumption": a, "plan": p, "day": d, "failed": r["failed"]} for (a, p, d), r in zip(tags, results)]


def van_speeds():
    """How much is luck? Failed trips when the vans drive a little slower or faster than 15 km/h."""
    tags = [(p, round(14 + k / 5, 1)) for p in (ONE_VAN, FIRST, RUN_SHEET) for k in range(11)]
    return [{"plan": p, "kmh": v, **r} for (p, v), r in zip(tags, score_by_day(tags, lambda z, d: {**PLANS[z[0]](d), "van_kmh": z[1]}))]


def how_full_is_the_area():
    """Share of all docks taken at each half hour when nobody helps: why a van needs a depot."""
    days, rows = test_days(), []
    for day in cfg.TEST_DAYS:
        log, here = [], stations_in(int(day[:4]))
        stock = {s: round(cfg.OPENING * days.docks[s]) for s in here}
        replay(days, day, stock, record=log)
        k, now = 0, dict(stock)
        for half in range(10, 49):
            while k < len(log) and log[k][0] < half * 30:
                now[log[k][1]] = log[k][3]
                k += 1
            rows.append({"day": day, "time": _clock(half * 30) if half < 48 else "24:00", "share_full": sum(now.values()) / sum(days.docks[s] for s in here)})
    return rows


def _clock(minute):
    return f"{int(minute // 60):02d}:{int(minute % 60):02d}"
