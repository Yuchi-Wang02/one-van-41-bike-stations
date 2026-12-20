"""Five dated claims about March 2027, written down before the trees bloom, and the script that scores them.

    python -m playbook.forecast 2026     rehearsal: the same claims for 2026, made from 2024 and 2025 only
    python -m playbook.forecast 2027     the real thing, once the March 2027 trip file is in data/raw

Chances come from two counting rules.
* A yes/no claim that was true in k of n years gets (k + 1) / (n + 2).
* "No new record" after n years gets n / (n + 1): the next year is the highest of n + 1 with chance 1 / (n + 1).
The range for the share of rides is an 80% prediction interval from a t distribution with n - 1 degrees of freedom.
"""
import json
import sys

import numpy as np
import pandas as pd
from scipy import stats

from . import config as cfg
from .data import km, read_month
from .hidden import minimum_moves
from .rack import net_by

FROZEN = cfg.ROOT / "predictions" / "2027.json"


def facts(year, trips=None):
    """What the claims need to know about one March."""
    t = read_month(year)[0] if trips is None else trips
    start_day, end_day = t.start.dt.strftime("%Y-%m-%d"), t.end.dt.strftime("%Y-%m-%d")

    def moves(station, day, classic_only, from_hour):
        midnight = pd.Timestamp(day)
        use = t.rideable_type.eq("classic_bike") if classic_only else True
        out = t.start[use & t.start_station_id.eq(station) & start_day.eq(day)]
        back = t.end[use & t.end_station_id.eq(station) & end_day.eq(day)]
        minute = lambda x: (x - midnight).dt.total_seconds() / 60
        m = sorted([(v, -1) for v in minute(out)] + [(v, 1) for v in minute(back)])
        return [x for x in m if x[0] >= from_hour * 60]

    days = pd.date_range(f"{year}-03-01", f"{year}-03-31")
    weekend = [str(d.date()) for d in days if d.dayofweek >= 5]
    festival = [d for d in weekend if int(d[-2:]) >= cfg.FESTIVAL_OPENS]
    floor = lambda day, classic: minimum_moves([v for _, v in moves(cfg.S14, day, classic, 0)], cfg.DOCKS_14)["removed"]
    classic = {str(d.date()): floor(str(d.date()), True) for d in days}
    over = {d: floor(d, False) > 0 for d in festival}
    rule = {d: net_by(moves(cfg.S14, d, False, cfg.DAY_START_H), cfg.GATE_HOUR) >= cfg.GATE for d in festival}
    place = t.dropna(subset=["start_station_id"]).groupby("start_station_id")[["start_lat", "start_lng"]].median()
    near = {s for s, r in zip(place.index, place.to_numpy()) if km(tuple(r), cfg.CENTER) <= cfg.RADIUS_KM}
    last = t[start_day.isin(festival[-2:])]
    return {"overflow_on_a_festival_weekend_day": any(classic[d] > 0 for d in festival),
            "no_overflow_before_the_festival": not any(classic[d] for d in classic if int(d[-2:]) < cfg.FESTIVAL_OPENS),
            "rule_right_every_day": all(rule[d] == over[d] for d in festival),
            "worst_day": max(classic.values()),
            "last_weekend_share": float(last.start_station_id.isin(near).mean())}


def claims(past):
    """The claims for the next March, from the facts of earlier years."""
    n = len(past)
    chance = lambda key: (sum(bool(p[key]) for p in past) + 1) / (n + 2)
    record = max(p["worst_day"] for p in past)
    share = np.array([p["last_weekend_share"] for p in past]) * 100
    half = stats.t.ppf(0.9, n - 1) * share.std(ddof=1) * np.sqrt(1 + 1 / n)
    low, high = round(share.mean() - half, 1), round(share.mean() + half, 1)
    return [
        {"id": 1, "claim": "14th St overflows on at least one festival weekend day in March", "key": "overflow_on_a_festival_weekend_day", "counts": "classic bikes",
         "chance": chance("overflow_on_a_festival_weekend_day")},
        {"id": 2, "claim": "14th St does not overflow on any March day before the 20th", "key": "no_overflow_before_the_festival", "counts": "classic bikes",
         "chance": chance("no_overflow_before_the_festival")},
        {"id": 3, "claim": "The 1 pm rule makes the right call on every festival weekend day in March", "key": "rule_right_every_day", "counts": "all bikes",
         "chance": chance("rule_right_every_day")},
        {"id": 4, "claim": f"No day beats the record of {record} classic bikes taken out", "key": "worst_day", "counts": "classic bikes", "at_most": record, "chance": n / (n + 1)},
        {"id": 5, "claim": f"On the last full weekend of March, {low} to {high}% of the city's rides start near the Basin", "key": "last_weekend_share",
         "between": [low, high], "chance": 0.8},
    ]


def score(made, seen):
    """Right or wrong, claim by claim. The Brier score is the mean squared miss: 0 is perfect, 0.25 is a coin flip."""
    rows = []
    for c in made:
        value = seen[c["key"]]
        if "at_most" in c:
            right = value <= c["at_most"]
        elif "between" in c:
            right = c["between"][0] <= 100 * value <= c["between"][1]
        else:
            right = bool(value)
        rows.append({"id": c["id"], "claim": c["claim"], "chance": round(c["chance"], 3), "seen": value, "right": bool(right)})
    return rows, float(np.mean([(r["chance"] - r["right"]) ** 2 for r in rows]))


def freeze(past):
    FROZEN.parent.mkdir(exist_ok=True)
    FROZEN.write_text(json.dumps({"made_on": "2026-12-19", "for": "March 2027", "from_years": list(cfg.YEARS), "station": cfg.S14,
                                  "docks": cfg.DOCKS_14, "festival_weekend_days_in_march": ["2027-03-20", "2027-03-21", "2027-03-27", "2027-03-28"],
                                  "void": "Claims 1 to 4 are void if station 31247 is closed or its dock count changes.",
                                  "claims": claims(past)}, indent=1) + "\n")


if __name__ == "__main__":
    year = int(sys.argv[1]) if len(sys.argv) > 1 else 2027
    made = json.loads(FROZEN.read_text())["claims"] if year > cfg.YEARS[-1] else claims([facts(y) for y in cfg.YEARS if y < year])
    rows, brier = score(made, facts(year))
    for r in rows:
        print(f"{'right' if r['right'] else 'WRONG'}  {r['chance']:.0%}  {r['claim']}  (seen: {r['seen']})")
    print(f"Brier score {brier:.3f}")
