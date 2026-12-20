"""Do riders follow the blossoms or the calendar?

Measure: the share of all the city's rides that start within 2 km of the Jefferson Memorial.
1. The same March weekend in three years. In 2024 the trees bloomed about ten days early.
2. An exact test: would any other choice of weekends look as good?
3. Every other neighbourhood of the same size in the city, put through the same sum.
4. Rings: the rise by distance from the water.
"""
import math
from itertools import product

import pandas as pd

from . import config as cfg
from .data import km, load_trips, stations_in


def weekends(year):
    """Full Saturday-Sunday weekends in March."""
    sat = [d for d in pd.date_range(f"{year}-03-01", f"{year}-03-30") if d.dayofweek == 5]
    return [[str(d.date()), str((d + pd.Timedelta(days=1)).date())] for d in sat]


def peak_weekend(year):
    """The weekend nearest the official peak-bloom date."""
    peak = pd.Timestamp(cfg.PEAK_BLOOM[year])
    return min(range(len(weekends(year))), key=lambda i: abs((pd.Timestamp(weekends(year)[i][0]) - peak).days + 0.5))


def starts():
    """Rides started per day and station; the whole-city total includes rides without a station."""
    trips, _ = load_trips()
    by_station = trips.dropna(subset=["start_station_id"]).groupby(["start_day", "start_station_id"]).size().unstack(fill_value=0)
    return by_station, trips.groupby("start_day").size()


def share(by_station, city, stations, days):
    cols = [s for s in stations if s in by_station.columns]
    return by_station.loc[days, cols].to_numpy().sum() / city.loc[days].sum()


def weekend_table():
    by_station, city = starts()
    rows = []
    for year in cfg.YEARS:
        for i, days in enumerate(weekends(year)):
            rows.append({"year": year, "saturday": days[0], "position": round((int(days[0][-2:]) - 2) / 7) + 1,   # 3 = mid-March
                         "basin_share": share(by_station, city, stations_in(year), days), "city_trips": int(city.loc[days].sum()),
                         "is_peak_weekend": i == peak_weekend(year)})
    return rows


def rise(by_station, city, members, pick=None):
    """Mean log ratio: share on one weekend against the other two of the three weekends up to the peak."""
    total = 0.0
    for k, year in enumerate(cfg.YEARS):
        p = peak_weekend(year)
        three = [weekends(year)[i] for i in (p - 2, p - 1, p)]
        chosen = 2 if pick is None else pick[k]
        others = [d for i, w in enumerate(three) if i != chosen for d in w]
        a, b = share(by_station, city, members(year), three[chosen]), share(by_station, city, members(year), others)
        if a == 0 or b == 0:
            return float("nan")
        total += math.log(a / b)
    return total / len(cfg.YEARS)


def exact_test():
    """Rank of the true labels among all 27 ways to call one weekend per year 'the peak'."""
    by_station, city = starts()
    seen = {pick: rise(by_station, city, stations_in, pick) for pick in product(range(3), repeat=3)}
    true = seen[2, 2, 2]
    return {"rise": math.exp(true), "labelings": len(seen), "as_large": sum(v >= true - 1e-12 for v in seen.values())}


def neighbourhoods(size=41):
    """The same sum for the 41 stations nearest to every other station in the city."""
    trips, _ = load_trips()
    by_station, city = starts()
    place = trips.dropna(subset=["start_station_id"]).groupby("start_station_id")[["start_lat", "start_lng"]].median()
    years = trips.dropna(subset=["start_station_id"]).groupby("start_station_id").year.nunique()
    everywhere = [s for s in place.index if years[s] == len(cfg.YEARS)]
    basin = {s for y in cfg.YEARS for s in stations_in(y)}
    where = {s: tuple(place.loc[s]) for s in everywhere}
    rows = []
    for centre in everywhere:
        near = sorted(everywhere, key=lambda s: km(where[centre], where[s]))[:size]
        if basin & set(near):
            continue
        value = rise(by_station, city, lambda year: near)
        if not math.isnan(value):
            rows.append({"centre": centre, "lat": round(where[centre][0], 4), "lon": round(where[centre][1], 4), "rise": math.exp(value)})
    return rows


def rings(edges=(0, 0.5, 1, 1.5, 2, 2.5, 3, 4, 5)):
    """The same sum for rings around the Jefferson Memorial."""
    trips, _ = load_trips()
    by_station, city = starts()
    place = trips.dropna(subset=["start_station_id"]).groupby("start_station_id")[["start_lat", "start_lng"]].median()
    away = {s: km(tuple(r), cfg.CENTER) for s, r in zip(place.index, place.to_numpy())}
    rows = []
    for a, b in zip(edges[:-1], edges[1:]):
        inside = [s for s, d in away.items() if a <= d < b]
        rows.append({"from_km": a, "to_km": b, "stations": len(inside), "rise": math.exp(rise(by_station, city, lambda year: inside))})
    return rows
