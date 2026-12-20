"""Do the published numbers hold together?

    python -m pytest tests/test_published_numbers.py

1. Every total in results/summary.json is added up again from the tables in results/.
2. The claims for March 2027 are word for word what was written down on 19 December 2026.
3. The numbers printed in the README, on the site and on the run sheet are the numbers in results/. They are listed in QUOTED, further down.
4. If the official trip files are in data/raw, a few headline numbers are counted again from the trips (about half a minute).
"""
import json
import re
import sys

import numpy as np
import pandas as pd
import pytest

from playbook import config as cfg, experiments as ex, forecast
from playbook.data import load_trips, stations_in
from playbook.film import PLANS as film_plans
from playbook.hidden import minimum_moves
from playbook.replay import Days, replay

S = json.loads((cfg.RESULTS / "summary.json").read_text())


def table(name):
    return pd.read_csv(cfg.RESULTS / f"{name}.csv", dtype={"station": str}, keep_default_na=False)


# ---------------------------------------------------------------- 1. the summary against the tables

def test_the_proof():
    days, proof = table("overflow_days"), S["proof"]
    over = days[days.classic_taken_out > 0]
    hero = days.set_index("day").loc[proof["day"]]
    assert dict(zip(over.day, over.classic_taken_out)) == proof["by_day"]
    assert (len(over), over.classic_taken_out.sum()) == (proof["overflow_days"], proof["total"])
    assert (over.classic_taken_out == over.classic_biggest_rise - proof["docks"]).all()            # the pencil version
    assert (hero.classic_biggest_rise, hero.classic_taken_out) == (proof["biggest_rise"], proof["taken_out"])
    assert (hero.all_bikes_taken_out, hero.classic_if_twice_the_docks) == (proof["all_bikes"], proof["with_twice_the_docks"])
    assert days.all_bikes_taken_out.sum() == proof["total_all_bikes"]
    moves = table("hidden_moves")
    at_14th = moves[(moves.station == cfg.S14) & (moves.taken_out > 0)]
    assert dict(zip(at_14th.day, at_14th.taken_out)) == proof["by_day"]
    near_the_basin = moves[moves.day.isin(over.day)].taken_out.sum()
    assert proof["share_of_all_moves_near_the_basin"] == pytest.approx(at_14th.taken_out.sum() / near_the_basin)


def test_when_it_happens():
    days, when = table("overflow_days"), S["when"]
    over, festival, earlier = days.classic_taken_out > 0, days.festival_weekend, days.weekend & ~days.festival_weekend
    assert (len(days), days.weekend.sum()) == (S["data"]["march_days"], S["data"]["weekend_days"])
    assert list(days.day[festival]) == S["data"]["test_days"]
    assert (festival.sum(), (festival & over).sum()) == (when["festival_weekend_days"], when["of_which_overflow"])
    assert (earlier.sum(), (earlier & over).sum()) == (when["earlier_weekend_days"], when["earlier_overflow"])
    assert ((~days.weekend).sum(), (~days.weekend & over).sum()) == (when["weekdays"], when["weekday_overflow"])
    assert ((days.net_by_1pm >= cfg.GATE) == (days.all_bikes_taken_out > 0)).sum() == when["rule_right"]


def test_the_1_pm_rule_chosen_on_two_years():
    # The choice is made once more: the middle of the thresholds that make the fewest mistakes in the other two years.
    days, gate = table("overflow_days"), table("gate")
    for row in gate.itertuples():
        left_out, over = days.day.str.startswith(str(row.held_out)), days.all_bikes_taken_out > 0
        mistakes = {k: ((days.net_by_1pm >= k) != over)[~left_out].sum() for k in range(5, 60)}
        best = [k for k, n in mistakes.items() if n == min(mistakes.values())]
        assert row.chosen_threshold == round((best[0] + best[-1]) / 2)
        stay = days.net_by_1pm >= row.chosen_threshold
        assert (row.overflow_days, row.caught) == ((left_out & over).sum(), (left_out & over & stay).sum())
        assert (row.quiet_days, row.false_alarms) == ((left_out & ~over).sum(), (left_out & ~over & stay).sum())
    assert (gate.caught.sum(), gate.false_alarms.sum()) == (S["when"]["held_out_caught"], S["when"]["held_out_false_alarms"])


def test_the_crowd():
    weekends, crowd = table("bloom_weekends"), S["crowd"]
    mid_march = weekends[weekends.position == 3].set_index("year").basin_share
    assert mid_march.to_dict() == pytest.approx({int(y): v for y, v in crowd["same_weekend_mid_march"].items()}, abs=1e-4)
    # The rise: share on the peak weekend divided by the share on the two weekends before, averaged over three years.
    product = 1
    for _, year in weekends.groupby("year"):
        peak = list(year.is_peak_weekend).index(True)
        before = year.iloc[peak - 2:peak]
        product *= year.basin_share.iloc[peak] / ((before.basin_share * before.city_trips).sum() / before.city_trips.sum())
    assert product ** (1 / 3) == pytest.approx(crowd["rise"], abs=0.002)
    others = table("bloom_neighbourhoods").rise
    assert (len(others), others.max()) == (crowd["neighbourhoods"], pytest.approx(crowd["highest_other_rise"], abs=1e-4))


def test_the_plans():
    rows = table("compare_plans")
    assert (rows.failed == rows.no_bike + rows.no_dock).all()
    total = rows.groupby("plan", sort=False)[["failed", "at_14th", "hours", "moved", "stops"]].sum()
    assert list(total.index) == list(S["plans"]) == list(ex.PLANS)
    nobody = total.failed[ex.NOBODY]
    for name, plan in S["plans"].items():
        t = total.loc[name]
        assert (plan["failed"], plan["at_14th"], plan["elsewhere"]) == (t.failed, t.at_14th, t.failed - t.at_14th)
        assert (plan["bikes_moved"], plan["loads_or_stops"]) == (t.moved, t.stops)
        assert plan["change"] == pytest.approx(t.failed / nobody - 1)
        assert plan["hours"] == pytest.approx(t.hours, abs=0.001)                  # the table is rounded to four decimals
        assert plan["kept_per_hour"] == (pytest.approx((nobody - t.failed) / t.hours, abs=0.001) if t.hours else None)


def test_the_same_plan_has_the_same_total_in_every_table():
    days = table("compare_plans")
    (begin, end), (bikes, free), rule = cfg.SHIFT, ex.SHUTTLE, dict(zip(("fuller_than", "down_to", "emptier_than"), cfg.VAN_RULE))
    same = [(ex.NOBODY, "nobody_settings", {"opening_level": cfg.OPENING}),
            (ex.NOBODY, "more_docks", {"docks_at_14th": cfg.DOCKS_14}),
            (ex.SHUTTLING, "shuttle_settings", {"bikes_at_14th": bikes, "free_docks_at_12th": free}),
            *[(plan, "van_settings", {"plan": plan, "opening_level": cfg.OPENING, **rule}) for plan in ex.VANS_FOR_ALL],
            *[(plan, "van_speeds", {"plan": plan, "kmh": cfg.VAN_KMH}) for plan in (ex.ONE_VAN, ex.FIRST, ex.RUN_SHEET)],
            (ex.PARKED_VAN, "parked_settings", {"opening_level": cfg.OPENING, "from_hour": begin, "to_hour": end}),
            (ex.PARKED_VAN, "which_hours", {"from_hour": begin, "to_hour": end}),
            (ex.PARKED_VAN, "bikes_to_leave", {"leave": round(cfg.OPENING * cfg.DOCKS_14)})]
    for plan, name, setting in same:
        published, settings = days[days.plan == plan], table(name)
        by_year = published.groupby(published.day.str[:4]).failed.sum()
        row = settings[(settings[list(setting)] == pd.Series(setting)).all(axis=1)]
        assert row[["failed", "failed_2024", "failed_2025", "failed_2026"]].values.tolist() == [[by_year.sum(), *by_year]], name
        assert (settings.failed == settings.filter(like="failed_").sum(axis=1)).all(), name
    assert table("shuttle_settings").failed.min() == S["plans"][ex.SHUTTLING]["failed"]           # the shuttle gets its best setting
    both = table("parked_settings").query(f"opening_level == {cfg.OPENING}").merge(table("which_hours"), on=["from_hour", "to_hour"])
    assert len(both) == 5 and (both.failed_x == both.failed_y).all()                             # all five shifts of seven hours

    # Two tables go day by day, one station by station.
    failed, what_if, parked = days.set_index(["plan", "day"]).failed, table("what_if"), table("which_station")
    as_published = what_if[what_if.assumption == "As published"].set_index(["plan", "day"]).failed
    assert as_published.to_dict() == failed[as_published.index].to_dict()
    assert parked[parked.station == cfg.S14].set_index("day").kept.to_dict() == (failed[ex.NOBODY] - failed[ex.PARKED_VAN]).to_dict()
    racks = table("where_trips_fail").set_index("station")
    for column, plan in {"nobody": S["plans"][ex.NOBODY], "run_sheet": S["plans"][ex.RUN_SHEET]}.items():
        assert (racks[column].sum(), racks[column][cfg.S14]) == (plan["failed"], plan["at_14th"])


def test_the_racks_around_14th_st():
    racks = table("where_trips_fail")
    others = racks[racks.station != cfg.S14]
    for key, part in {"within_1_km": others[others.km_from_14th < 1], "farther": others[others.km_from_14th >= 1]}.items():
        ring, nobody, run_sheet = S["other_racks"][key], part.nobody.sum(), part.run_sheet.sum()
        assert (ring["racks"], ring["nobody"], ring["run_sheet"]) == (len(part), nobody, run_sheet)
        assert ring["change"] == pytest.approx(run_sheet / nobody - 1)


def test_chosen_on_two_years_tested_on_the_third():
    # The choice is made once more from the settings tables: the best setting on two years, then its failed trips in the third.
    published, vans, stations = table("held_out"), table("van_settings"), table("which_station")
    tables = {ex.NOBODY: table("nobody_settings"), ex.PARKED_VAN: table("parked_settings"), **{p: vans[vans.plan == p] for p in ex.VANS_FOR_ALL}}
    kept = stations.groupby(["station", stations.day.str[:4]]).kept.sum().unstack().dropna()      # stations open in all three years
    assert sorted(zip(published.held_out, published.plan)) == sorted((year, plan) for year in cfg.YEARS for plan in tables)
    for row in published.itertuples():
        two, settings = [f"failed_{y}" for y in cfg.YEARS if y != row.held_out], tables[row.plan].astype(object)
        best = settings.loc[settings[two].sum(axis=1).astype(int).idxmin()]
        assert row.failed == best[f"failed_{row.held_out}"]
        assert row.chosen == "; ".join(f"{k} {v}" for k, v in best.items() if k != "plan" and not k.startswith("failed"))
        if row.plan == ex.PARKED_VAN:                                                             # every time 14th St, every time 10 to 5
            assert (kept[[y[-4:] for y in two]].sum(axis=1).idxmax(), (best.from_hour, best.to_hour)) == (cfg.S14, cfg.SHIFT)
    total = published.groupby("plan").failed.sum()
    assert set(S["held_out"]) == set(tables)
    for plan, quoted in S["held_out"].items():
        rows = published[published.plan == plan]
        assert quoted["by_year"] == dict(zip(rows.held_out.astype(str), rows.failed))
        assert (quoted["failed"], quoted["change"]) == (total[plan], pytest.approx(total[plan] / total[ex.NOBODY] - 1))


def test_the_rules_of_the_van():
    settings = table("van_settings")
    rules = settings[(settings.opening_level == cfg.OPENING) & (settings.plan == ex.ONE_VAN)].failed
    assert S["van_rules"] == {"tried": len(rules), "best": rules.min(), "middle": rules.median(), "worst": rules.max()}


def test_busy_days_and_a_little_luck():
    by_day, busiest = table("compare_plans").pivot(index="day", columns="plan", values="failed"), S["busiest_days"]
    assert busiest["days"] == sorted(by_day[ex.NOBODY].nlargest(4).index)
    for where, part in {"on_them": by_day.loc[busiest["days"]], "on_the_other_8": by_day.drop(busiest["days"])}.items():
        assert busiest[where] == {plan: part[plan].sum() for plan in (ex.NOBODY, ex.ONE_VAN, ex.RUN_SHEET)}
    speeds = table("van_speeds").groupby("plan").failed
    assert S["speed_14_to_16_kmh"] == {plan: {"lowest": failed.min(), "highest": failed.max()} for plan, failed in speeds}


def test_the_rack():
    rows = table("clock_out")
    assert (rows.refused == rows.no_dock + rows.no_bike).all()
    refused = rows.groupby("go_home").refused.sum()
    assert S["rack"] == {"nobody": refused["never came"], "van_until_1pm": refused["13:00"], "van_until_4pm": refused["16:00"],
                         "van_until_5pm": refused["17:00"], "van_until_6pm": refused["18:00"]}


def test_one_big_rack_and_the_full_streets():
    pooled, area = table("pooled_floor"), table("how_full_is_the_area").set_index(["day", "time"]).share_full
    assert dict(zip(pooled.day, pooled.out_at_14th)) == S["proof"]["by_day"]                       # classic bikes here too
    assert pooled[["out_at_14th", "in_at_12th", "out_at_12th"]].sum().sum() == S["pooled"]["moved_at_both"]
    assert pooled.moved_if_one_rack.sum() == S["pooled"]["moved_if_one_rack"]
    fullest = S["area_fullest"]
    assert area[fullest["day"], fullest["time"]] == area[fullest["day"]].max() == pytest.approx(fullest["share"], abs=1e-4)


def test_the_sql_answers_are_the_python_answers():
    read = lambda name: pd.read_csv(cfg.RESULTS / "sql" / f"{name}.csv")
    by_hand, one_pm, weekends = read("02_bikes_that_left_without_a_trip"), read("03_the_1pm_rule"), read("01_same_weekend_three_years")
    assert dict(zip(by_hand.day, by_hand.taken_out_by_hand)) == S["proof"]["by_day"]
    count = table("overflow_days").set_index("day").net_by_1pm
    assert dict(zip(one_pm.day, one_pm.net_by_1pm)) == count[one_pm.day].to_dict()
    for r in table("bloom_weekends").itertuples():
        assert weekends.set_index("weekend")[f"y{r.year}"][r.position] == pytest.approx(100 * r.basin_share, abs=0.06)


# ---------------------------------------------------------------- 2. the claims for March 2027

FROZEN = {
    "made_on": "2026-12-19",
    "for": "March 2027",
    "from_years": [2024, 2025, 2026],
    "station": "31247",
    "docks": 27,
    "festival_weekend_days_in_march": ["2027-03-20", "2027-03-21", "2027-03-27", "2027-03-28"],
    "void": "Claims 1 to 4 are void if station 31247 is closed or its dock count changes.",
    "claims": [
        {"id": 1, "claim": "14th St overflows on at least one festival weekend day in March",
         "key": "overflow_on_a_festival_weekend_day", "counts": "classic bikes", "chance": 0.8},
        {"id": 2, "claim": "14th St does not overflow on any March day before the 20th",
         "key": "no_overflow_before_the_festival", "counts": "classic bikes", "chance": 0.8},
        {"id": 3, "claim": "The 1 pm rule makes the right call on every festival weekend day in March",
         "key": "rule_right_every_day", "counts": "all bikes", "chance": 0.6},
        {"id": 4, "claim": "No day beats the record of 117 classic bikes taken out",
         "key": "worst_day", "counts": "classic bikes", "at_most": 117, "chance": 0.75},
        {"id": 5, "claim": "On the last full weekend of March, 11.3 to 17.7% of the city's rides start near the Basin",
         "key": "last_weekend_share", "between": [11.3, 17.7], "chance": 0.8},
    ],
}


def test_the_claims_for_2027_have_not_changed():
    assert json.loads(forecast.FROZEN.read_text()) == FROZEN


def test_the_claims_follow_from_the_published_facts():
    facts = S["forecast"]["facts"]
    assert forecast.claims([facts[str(year)] for year in cfg.YEARS]) == FROZEN["claims"]
    rehearsal = table("rehearsal_2026")
    assert ((rehearsal.right == True).sum(), len(rehearsal)) == (S["forecast"]["rehearsal_right"], S["forecast"]["rehearsal_claims"])  # noqa: E712
    assert ((rehearsal.chance - rehearsal.right) ** 2).mean() == pytest.approx(S["forecast"]["rehearsal_brier"], abs=1e-4)


# ---------------------------------------------------------------- 3. the numbers printed on the pages

README, METHODS, SITE, SHEET = "README.md", "METHODS.md", "docs/index.html", "docs/run-sheet.html"
PROOF, WHEN, CROWD, HELD, SPEED, BUSY = (S[k] for k in ("proof", "when", "crowd", "held_out", "speed_14_to_16_kmh", "busiest_days"))
PLAN = {name: f"{plan['failed']:,}" for name, plan in S["plans"].items()}
HOURS = {name: f"{plan['hours']:.0f}" for name, plan in S["plans"].items()}
LESS = {name: f"{abs(plan['change']):.0%}" for name, plan in S["plans"].items()}
MORE_TRIPS, MORE_HOURS = (abs(S["plans"][ex.RUN_SHEET][k] - S["plans"][ex.FIRST][k]) for k in ("failed", "hours"))      # the twelve-hour van that puts 14th St first, against the run sheet
LESS_IN_A_NEW_YEAR = {name: f"{abs(plan['change']):.0%}" for name, plan in HELD.items()}
CITY = {year: f"{share:.1%}" for year, share in CROWD["same_weekend_mid_march"].items()}


def one(name, column="failed", **where):
    """One number from a table: the sum of a column over the rows that match."""
    rows = table(name)
    for key, value in where.items():
        rows = rows[rows[key] == value]
    return f"{rows[column].sum():,}"


def van_for_all(**where):
    return one("van_settings", plan=ex.ONE_VAN, **where, **dict(zip(("fuller_than", "down_to", "emptier_than"), cfg.VAN_RULE)))


def docks_that_do_the_same():
    """Docks at 14th St that bring the failed trips down to those of the run sheet with nobody there, to the nearest ten."""
    sizes = table("more_docks").sort_values("failed")
    return round(np.interp(S["plans"][ex.RUN_SHEET]["failed"], sizes.failed, sizes.docks_at_14th), -1)


def moved_by_hand_on_overflow_days():
    """Classic bikes taken out of all stations near the Basin on the nine days."""
    moves, nine = table("hidden_moves"), table("overflow_days").query("classic_taken_out > 0").day
    return moves[moves.day.isin(nine)].taken_out.sum()


def festival_days_called_right():
    days = table("overflow_days").query("festival_weekend")
    return ((days.net_by_1pm >= cfg.GATE) == (days.all_bikes_taken_out > 0)).sum()


def days_won(plan, against):
    by_day = table("compare_plans").pivot(index="day", columns="plan", values="failed")
    return (by_day[plan] < by_day[against]).sum()


# The results that the README, METHODS.md, the site and the run sheet quote in their text (the tables have their own test below):
# the number as printed, the same number from results/, the pages that print it.
QUOTED = [
    ("1,565,644", f"{S['data']['records']:,}", [README]),
    ("144", f"{PROOF['biggest_rise']}", [README, METHODS, SITE]),
    ("117", f"{PROOF['taken_out']}", [README, METHODS, SITE]),
    ("125", f"{PROOF['all_bikes']}", [README, METHODS, SITE]),
    ("90", f"{PROOF['with_twice_the_docks']}", [METHODS, SITE]),
    ("494", f"{PROOF['total']}", [METHODS]),
    ("84%", f"{PROOF['share_of_all_moves_near_the_basin']:.0%}", [METHODS]),
    ("9 of 93", f"{PROOF['overflow_days']} of {S['data']['march_days']}", [README]),
    ("8 of 12", f"{WHEN['of_which_overflow']} of {WHEN['festival_weekend_days']}", [SHEET]),
    ("0 of 17", f"{WHEN['earlier_overflow']} of {WHEN['earlier_weekend_days']}", [SHEET]),
    ("11 of 12", f"{festival_days_called_right()} of {WHEN['festival_weekend_days']}", [SHEET]),
    ("8 of the 9", f"{WHEN['held_out_caught']} of the {PROOF['overflow_days']}", [SITE]),
    ("8 of 9", f"{WHEN['held_out_caught']} of {table('gate').overflow_days.sum()}", [METHODS]),
    ("14.7%", CITY["2024"], [METHODS]),
    ("7.5%", CITY["2025"], [METHODS]),
    ("7.2%", CITY["2026"], [METHODS]),
    ("1.63", f"{CROWD['rise']:.2f}", [METHODS, SITE]),
    ("63%", f"{CROWD['rise'] - 1:.0%}", [SITE]),
    ("588", f"{CROWD['neighbourhoods']}", [METHODS, SITE]),
    ("1.18", f"{CROWD['highest_other_rise']:.2f}", [METHODS]),
    ("53,116", f"{S['trips_replayed']:,}", [README, METHODS, SITE]),
    ("49%", LESS[ex.RUN_SHEET], [README, SITE, SHEET]),
    ("48%", LESS[ex.ONE_VAN], [README, SITE]),
    ("5%", LESS[ex.SHUTTLING], [SITE, SHEET]),
    ("3,100", PLAN[ex.NOBODY], [README, METHODS, SITE]),
    ("1,573", PLAN[ex.RUN_SHEET], [README, METHODS, SITE]),
    ("1,576", PLAN[ex.PARKED_VAN], [README, METHODS, SHEET]),
    ("1,558", PLAN[ex.FIRST_SAME_HOURS], [README, METHODS]),
    ("1,833", PLAN[ex.SAME_HOURS], [README, METHODS]),
    ("1,394", PLAN[ex.FIRST], [README, METHODS, SITE]),
    ("65%", f"{-S['other_racks']['within_1_km']['change']:.0%}", [README, SITE]),
    ("45%", LESS_IN_A_NEW_YEAR[ex.PARKED_VAN], [README, SITE]),
    ("36%", LESS_IN_A_NEW_YEAR[ex.SAME_HOURS], [README, SITE]),
    ("43%", LESS_IN_A_NEW_YEAR[ex.FIRST_SAME_HOURS], [README]),
    ("49%", LESS_IN_A_NEW_YEAR[ex.ONE_VAN], [README, SITE]),
    ("52%", LESS_IN_A_NEW_YEAR[ex.FIRST], [README]),
    ("1,686", one("what_if", assumption="Depot 3 km away", plan=ex.RUN_SHEET), [README]),
    ("1,647", one("what_if", assumption="Depot 3 km away", plan=ex.ONE_VAN), [README]),
    ("1,831", one("what_if", assumption="Depot 4 km away", plan=ex.RUN_SHEET), [README, SITE]),
    ("1,659", one("what_if", assumption="Depot 4 km away", plan=ex.ONE_VAN), [README, SITE]),
    ("3,899", one("parked_settings", opening_level=0.5, from_hour=10), [README, METHODS, SITE, SHEET]),
    ("2,946", van_for_all(opening_level=0.5), [README, METHODS, SITE]),
    ("2,333", one("parked_settings", opening_level=0.4, from_hour=10), [METHODS]),
    ("2,093", van_for_all(opening_level=0.4), [METHODS]),
    ("1,504", PLAN[ex.WITH_CORRAL], [SITE]),
    ("1,723", one("which_hours", from_hour=11, to_hour=17), [SHEET]),
    ("98", f"{S['rack']['van_until_5pm']}", [SHEET]),
    ("95", f"{S['rack']['van_until_6pm']}", [SHEET]),
    ("2,429", one("compare_plans", "no_dock", plan=ex.NOBODY), [METHODS]),
    ("671", one("compare_plans", "no_bike", plan=ex.NOBODY), [METHODS]),
    ("817", one("compare_plans", "no_dock", plan=ex.RUN_SHEET), [METHODS]),
    ("756", one("compare_plans", "no_bike", plan=ex.RUN_SHEET), [METHODS]),
    ("883", one("which_station", "kept", station=cfg.S12), [METHODS]),
    ("1,524", one("which_station", "kept", station=cfg.S14), [METHODS]),
    ("845", f"{BUSY['on_them'][ex.RUN_SHEET]}", [METHODS, SITE]),
    ("1,051", f"{BUSY['on_them'][ex.ONE_VAN]:,}", [METHODS, SITE]),
    ("728 and 560", f"{BUSY['on_the_other_8'][ex.RUN_SHEET]} and {BUSY['on_the_other_8'][ex.ONE_VAN]}", [METHODS]),
    ("1,496 to 1,725", f"{SPEED[ex.ONE_VAN]['lowest']:,} to {SPEED[ex.ONE_VAN]['highest']:,}", [METHODS]),
    ("1,288 to 1,557", f"{SPEED[ex.FIRST]['lowest']:,} to {SPEED[ex.FIRST]['highest']:,}", [METHODS]),
    ("1,569 and 1,602", f"{SPEED[ex.RUN_SHEET]['lowest']:,} and {SPEED[ex.RUN_SHEET]['highest']:,}", [METHODS]),
    ("1,525", f"{S['van_rules']['best']:,}", [METHODS]),
    ("1,714", f"{S['van_rules']['middle']:,.0f}", [METHODS]),
    ("330 of their 519", f"{S['pooled']['moved_if_one_rack']} of their {S['pooled']['moved_at_both']}", [SITE]),
    ("91%", f"{S['area_fullest']['share']:.0%}", [METHODS]),
    ("0.105", f"{S['forecast']['rehearsal_brier']:.3f}", [METHODS]),
    ("None rises by more than 18%", f"None rises by more than {CROWD['highest_other_rise'] - 1:.0%}", [SITE]),
    ("about 130", f"about {docks_that_do_the_same():.0f}", [SITE]),
    ("35 settings", f"{len(table('shuttle_settings'))} settings", [README, SITE]),
    ("13 stations within", f"{S['other_racks']['within_1_km']['racks']} stations within", [SITE]),
    # With a few words around it, where the bare number also stands somewhere else on the page.
    ("<td>−49%</td><td>66</td>", f"<td>−{LESS[ex.RUN_SHEET]}</td><td>{HOURS[ex.RUN_SHEET]}</td>", [SITE]),
    ("<td>−48%</td><td>145</td>", f"<td>−{LESS[ex.ONE_VAN]}</td><td>{HOURS[ex.ONE_VAN]}</td>", [SITE]),
    ("needs 66 hours for that and the other one 145", f"needs {HOURS[ex.RUN_SHEET]} hours for that and the other one {HOURS[ex.ONE_VAN]}", [SITE]),
    ("Each van does better on 6 of the 12 days", f"Each van does better on {days_won(ex.RUN_SHEET, ex.ONE_VAN)} of the {2 * days_won(ex.ONE_VAN, ex.RUN_SHEET)} days", [SITE]),
    ("8 of the 12 March weekend days", f"{WHEN['of_which_overflow']} of the {WHEN['festival_weekend_days']} March weekend days", [README, SITE]),
    ("none of the 17 weekend days", f"{WHEN['earlier_overflow'] or 'none'} of the {WHEN['earlier_weekend_days']} weekend days", [SITE]),
    ("30% full", f"{cfg.OPENING:.0%} full", [README, METHODS, SITE, SHEET]),
    ("1,394 failed trips in 146 hours, against 1,573 in 66", f"{PLAN[ex.FIRST]} failed trips in {HOURS[ex.FIRST]} hours, against {PLAN[ex.RUN_SHEET]} in {HOURS[ex.RUN_SHEET]}", [SITE]),
    ("49% fewer failed trips than with no van, in 66 van hours", f"{LESS[ex.RUN_SHEET]} fewer failed trips than with no van, in {HOURS[ex.RUN_SHEET]} van hours", [README]),
    ("the 80 extra hours keep only 179 more trips, about 2 per hour", f"the {MORE_HOURS:.0f} extra hours keep only {MORE_TRIPS} more trips, about {MORE_TRIPS / MORE_HOURS:.0f} per hour", [README]),
    ("80 more hours keep 179 more trips, about 2 per hour", f"{MORE_HOURS:.0f} more hours keep {MORE_TRIPS} more trips, about {MORE_TRIPS / MORE_HOURS:.0f} per hour", [SITE]),
    ("takes 145 hours for 48%", f"takes {HOURS[ex.ONE_VAN]} hours for {LESS[ex.ONE_VAN]}", [README]),
    ("| 2,878 | −7% |", f"| {PLAN[ex.REWARD]} | −{LESS[ex.REWARD]} |", [README]),
    ("744 trips fail at 14th St and 365 at 12th St", "{} trips fail at 14th St and {} at 12th St".format(*(one("where_trips_fail", "nobody", station=s) for s in (cfg.S14, cfg.S12))), [README]),
    ("it is 97 and 97", "it is {} and {}".format(*(one("where_trips_fail", "run_sheet", station=s) for s in (cfg.S14, cfg.S12))), [README]),
    ("1,527 trips, and 880", "{:,} trips, and {}".format(*(S["plans"][ex.NOBODY][k] - S["plans"][ex.RUN_SHEET][k] for k in ("failed", "elsewhere"))), [METHODS]),
    ("about 275 trips", f"about {S['plans'][ex.SAME_HOURS]['failed'] - S['plans'][ex.FIRST_SAME_HOURS]['failed']} trips", [METHODS]),
    ("52 more trips for 21 more hours", "{:.0f} more trips for {:.0f} more hours".format(S["plans"][ex.RUN_SHEET]["failed"] - S["plans"][ex.NOT_HOME]["failed"],
                                                                                         S["plans"][ex.NOT_HOME]["hours"] - S["plans"][ex.RUN_SHEET]["hours"]), [METHODS]),
    ("69 more trips, for 64 more hours", "{:.0f} more trips, for {:.0f} more hours".format(S["plans"][ex.RUN_SHEET]["failed"] - S["plans"][ex.WITH_CORRAL]["failed"],
                                                                                           S["plans"][ex.WITH_CORRAL]["hours"] - S["plans"][ex.RUN_SHEET]["hours"]), [METHODS]),
    ("at least 586 classic bikes", f"at least {moved_by_hand_on_overflow_days()} classic bikes", [METHODS]),
    ("1,574 to 1,763", "{:,} to {:,}".format(*table("parked_settings").query("from_hour == 10 and .2 <= opening_level <= .35").failed.agg(["min", "max"])), [METHODS]),
    ("23, 22 and 25", "{}, {} and {}".format(*table("gate").chosen_threshold), [METHODS]),
    ("84 quiet days", f"{table('gate').quiet_days.sum()} quiet days", [METHODS]),
    ("| Nobody | 1,231 | 1,100 | 614 | 2,945 |", "| Nobody | {:,} | {:,} | {:,} | {:,} |".format(*HELD[ex.NOBODY]["by_year"].values(), HELD[ex.NOBODY]["failed"]), [METHODS]),
]


def text_of(page):
    return (cfg.ROOT / page).read_text(encoding="utf-8")


def test_the_quoted_numbers_are_the_published_numbers():
    assert [printed for printed, _, _ in QUOTED] == [published for _, published, _ in QUOTED]


@pytest.mark.parametrize("page", [README, METHODS, SITE, SHEET])
def test_the_page_prints_the_quoted_numbers(page):
    numbers = [printed for printed, _, pages in QUOTED if page in pages]
    alone = lambda number: rf"(?<![\d.,]){re.escape(number)}(?!\d|[.,]\d)"                     # 117, but not the 117 in 1,117
    assert [n for n in numbers if not re.search(alone(n), text_of(page))] == []


def test_the_tables_in_the_readme_and_the_method_notes():
    # Every row is written again from results/ and has to be on the page, letter for letter.
    readme, methods = text_of(README).replace("**", ""), text_of(METHODS)
    row = lambda label, *cells: f"| {label} | " + " | ".join(f"{c:,}" if isinstance(c, int) else c for c in cells) + " |"
    for label, name in {"Shuttle bikes 324 m to 12th St, best of 35 settings": ex.SHUTTLING, "One van for all 41 stations, 10 am to 5 pm": ex.SAME_HOURS,
                        "One van for all 41 stations, 8 am to 8 pm": ex.ONE_VAN, "The same, but 14th St comes first": ex.FIRST,
                        "The run sheet: one van parked at 14th St": ex.RUN_SHEET, "The run sheet and a second van for all stations": ex.WITH_VAN,
                        "Two vans for all stations, 8 am to 8 pm": ex.TWO_VANS}.items():
        plan = S["plans"][name]
        assert row(label, plan["failed"], f"−{LESS[name]}", f"{plan['hours']:.0f}", f"{plan['kept_per_hour']:.0f}") in readme
    for label, name in {"Nobody helps": ex.NOBODY, "One van for all stations, 8 am to 8 pm": ex.ONE_VAN, "The same, 14th St first": ex.FIRST, "The run sheet": ex.RUN_SHEET}.items():
        plan = S["plans"][name]
        assert row(label, plan["at_14th"], plan["elsewhere"], plan["failed"]) in methods
    for label, name in {"One van for all stations, 10 am to 5 pm": ex.SAME_HOURS, "The same, 14th St first": ex.FIRST_SAME_HOURS, "The parked van, seven hours": ex.PARKED_VAN,
                        "One van for all stations, 8 am to 8 pm": ex.ONE_VAN, "The same, 14th St first ": ex.FIRST}.items():
        years = HELD[name]
        assert row(label.strip(), *years["by_year"].values(), f"{years['failed']:,} (−{LESS_IN_A_NEW_YEAR[name]})") in methods
    what_if = table("what_if").groupby(["assumption", "plan"]).failed.sum().unstack()
    for assumption, failed in what_if.iterrows():
        cells = [failed[p] for p in (ex.NOBODY, ex.SHUTTLING, ex.RUN_SHEET, ex.ONE_VAN, ex.FIRST, ex.TWO_VANS)]
        assert row(assumption, *("" if pd.isna(n) else int(n) for n in cells)).replace("|  |", "| |") in methods


def test_the_dashboard_shows_the_published_plans():
    # docs/data/dashboard.js says in words what each picture of the Tableau pages shows.
    say = json.loads(text_of("docs/data/dashboard.js").split("window.DASHBOARD = ")[1].rstrip().rstrip(";"))["say"]
    for number, name in enumerate((ex.RUN_SHEET, ex.SAME_HOURS, ex.FIRST, ex.ONE_VAN, ex.WITH_VAN, ex.TWO_VANS, ex.SHUTTLING, ex.REWARD, ex.NOBODY), 1):
        plan, words = S["plans"][name], say[f"plan-{number}"]
        assert f"{plan['failed']:,} failed trips" in words
        assert (f"{plan['hours']:.0f} van hours" if plan["hours"] else "no van hours") in words


def test_the_moving_maps_show_the_published_days():
    film = json.loads(text_of("docs/data/film.js").split("window.FILM = ")[1].rstrip().rstrip(";"))
    days, where, page = table("compare_plans").set_index(["plan", "day"]), table("where_trips_fail"), text_of(SITE)
    assert (where.station[film["home"]], where.station[film["next"]]) == (cfg.S14, cfg.S12)
    for key, plan in film_plans.items():
        for day in film["days"]:
            assert len(day[key]["failed"]) == 3 * days.failed[plan, day["day"]]
            assert day[key]["hours"] == pytest.approx(days.hours[plan, day["day"]], abs=.051)
        shown = pd.Series([station for day in film["days"] for station in day[key]["failed"][1::3]]).value_counts()
        if key != "all":                                                       # the table has no column for the van that drives around
            assert [shown.get(i, 0) for i in where.index] == list(where["nobody" if key == "nobody" else "run_sheet"])
    for side, plan in {"left": ex.ONE_VAN, "right": ex.RUN_SHEET}.items():     # the page as it stands before the script runs
        assert f'<b id="n-{side}">{days.failed[plan, "2025-03-30"]}</b>' in page and f'<b id="h-{side}">{days.hours[plan, "2025-03-30"]:.1f}</b>' in page


# ---------------------------------------------------------------- 4. counted again from the trips

needs_trips = pytest.mark.skipif(not all((cfg.RAW / f"{y}03-capitalbikeshare-tripdata.zip").exists() for y in cfg.YEARS),
                                 reason="no trip files here: python -m playbook.fetch puts them in data/raw")


@needs_trips
def test_the_number_of_trips():
    trips, records = load_trips()
    assert (records, len(trips)) == (S["data"]["records"], S["data"]["trips"])


@needs_trips
def test_python_and_sql_both_find_the_published_bikes():
    sys.path.insert(0, str(cfg.ROOT / "sql"))
    import run_sql
    answer = run_sql.run(run_sql.build(), "02_bikes_that_left_without_a_trip.sql")                    # all 93 days
    days = Days(sorted({*cfg.TEST_DAYS, *S["proof"]["by_day"]}), from_hour=0)                          # 13 days, 4 of them quiet
    floor = {d: minimum_moves(days.steps(d, classic_only=True)[cfg.S14], cfg.DOCKS_14)["removed"] for d in days.trips}
    assert dict(zip(answer.day, answer.taken_out_by_hand)) == S["proof"]["by_day"]
    assert {d: n for d, n in floor.items() if n} == S["proof"]["by_day"]


@needs_trips
def test_the_share_of_rides_on_the_mid_march_weekend():
    trips, _ = load_trips()
    for year, weekend in {2024: ["2024-03-16", "2024-03-17"], 2025: ["2025-03-15", "2025-03-16"], 2026: ["2026-03-14", "2026-03-15"]}.items():
        rides = trips[trips.start_day.isin(weekend)]
        near_the_basin = rides.start_station_id.isin(stations_in(year))
        assert near_the_basin.mean() == pytest.approx(S["crowd"]["same_weekend_mid_march"][str(year)])


@needs_trips
def test_every_plan_on_two_days():
    # By 1 pm on 23 March 2025 the count is 19, one short of the rule: the parked van goes home. On 30 March it stays until 5 pm.
    published, days = table("compare_plans").set_index(["plan", "day"]), ex.test_days()
    opening = {s: round(cfg.OPENING * n) for s, n in days.docks.items()}
    for day in ("2025-03-23", "2025-03-30"):
        for plan in ex.PLANS:
            again, row = replay(days, day, opening, **ex.PLANS[plan](day)), published.loc[(plan, day)]
            assert {k: again[k] for k in row.index} == pytest.approx(row.to_dict(), abs=1e-4), (plan, day)
