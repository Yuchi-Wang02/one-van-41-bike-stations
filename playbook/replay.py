"""Replay a real day, trip by trip, under a plan, and count the trips that fail.

A failed trip is a recorded trip that does not work in the replay: no bike at the start, or no dock at the end.

Rules
* A rider who finds no bike gives up: that trip fails and does not happen.
* A rider who finds no free dock rides on to the nearest station that has one.
  The trip counts once as failed, and the bike takes up a dock somewhere else.
* Stations outside the study area always have bikes and docks.
* All vans are the same van: 20 bikes, 15 km/h, and a depot 2 km away where it can always unload.
Every trip in the file did happen, with the bikes and the help of that day. People who gave up are not in the file.
"""
import heapq

import numpy as np
import pandas as pd

from . import config as cfg
from .data import km, load_trips, station_table, stations_in
from .rack import round_trip

PARKED_VAN_BACK, START, FINISH, SHUTTLE_LANDS, VAN_FREE, VAN_ARRIVES = range(6)      # at the same minute they happen in this order
DEPOT = "depot"


class Days:
    """The trips of each study day, as (start minute, end minute, start station, end station, is it an e-bike)."""

    def __init__(self, days, from_hour=cfg.DAY_START_H):
        trips, _ = load_trips()
        self.trips = {d: self._one(trips, d, from_hour) for d in days}
        table = station_table()
        self.docks = {s: r["docks"] for s, r in table.items()}
        self.where = {s: (r["lat"], r["lon"]) for s, r in table.items()}
        self.nearest = {s: [r for _, r in sorted((km(self.where[s], self.where[o]), o) for o in table if o != s)] for s in table}

    @staticmethod
    def _one(trips, day, from_hour):
        here = set(stations_in(int(day[:4])))
        midnight = pd.Timestamp(day)
        opening, closing = midnight + pd.Timedelta(hours=from_hour), midnight + pd.Timedelta(days=1)
        leaves = trips.start_station_id.isin(here) & (trips.start >= opening) & (trips.start < closing)
        returns = trips.end_station_id.isin(here) & (trips.end >= opening) & (trips.end < closing)
        t = trips[leaves | returns]
        minute = lambda x: (x - midnight).dt.total_seconds().to_numpy() / 60
        a = np.where(leaves[t.index], t.start_station_id, None)
        b = np.where(returns[t.index], t.end_station_id, None)
        return list(zip(minute(t.start).tolist(), minute(t.end).tolist(), a, b, (t.rideable_type == "electric_bike").tolist()))

    def moves(self, day, classic_only=False):
        """Per station: the day's (minute, +1 return or -1 departure) in time order."""
        ev = {}
        for t1, t2, a, b, electric in self.trips[day]:
            if classic_only and electric:
                continue
            if a:
                ev.setdefault(a, []).append((t1, -1))
            if b:
                ev.setdefault(b, []).append((t2, 1))
        return {s: sorted(x) for s, x in ev.items()}

    def steps(self, day, classic_only=False):
        """Per station: only the +1 / -1 sequence."""
        return {s: [v for _, v in x] for s, x in self.moves(day, classic_only).items()}


def replay(days, day, opening, parked=None, leave=None, corral=False, vans=0, van_hours=cfg.VAN_HOURS, van_rule=cfg.VAN_RULE,
           first=None, van_kmh=cfg.VAN_KMH, depot_km=cfg.DEPOT_KM, shuttle=None, points=0.0, spill=True, docks_factor=1.0, docks_at=None,
           ebikes_need_docks=True, record=None):
    """Run one day.

    opening  {station: bikes at 05:00}
    parked   {station: (from hour, to hour)}: a van waits at this station and takes bikes to the depot, as in rack.py
    leave    the bikes it leaves in the station (None: as many as at 05:00)
    corral   people stay at the parked van's station and take bikes beside it, also while the van is away;
             after the shift the van goes on until no bike stands beside the station
    vans     number of vans that serve every station and react to the live docks, between van_hours
    van_rule (a, b, c): they take stations fuller than a down to b, and fill stations emptier than c up to half
    first    a station that these vans put first: they go there whenever half a load waits. The load is what stands above the
             05:00 number when they set off, so riders who come or go during the drive change what is left
    depot_km how far the depot is from every station (None: there is none, vans unload only at other stations)
    shuttle  (bikes at 14th St, free docks at 12th St) that trigger a run of up to ten bikes over the 324 m
    points   share of riders who accept a reward for returning at 12th St when 14th St is nearly full
    spill=False   riders who find no dock leave the area
    docks_factor, docks_at = {station: docks}   what if there were more or fewer docks
    ebikes_need_docks=False   an e-bike may lock up beside a full station
    record   optional list that collects (minute, station, what happened, stock)
    """
    here = stations_in(int(day[:4]))
    docks = {s: max(1, round(days.docks[s] * docks_factor)) for s in here}
    docks.update({s: n for s, n in (docks_at or {}).items() if s in docks})
    stock = {s: min(opening[s], docks[s]) for s in here}
    shift = {s: (a * 60, b * 60) for s, (a, b) in (parked or {}).items() if s in docks}
    back = {s: begin for s, (begin, _) in shift.items()}                    # when the parked van is at its station again
    keep = {s: stock[s] if leave is None else leave for s in shift}
    first = (first, stock[first]) if first else (None, 0)
    docks[DEPOT], stock[DEPOT] = 10**6, 0
    on_shift = lambda s, t: s in shift and shift[s][0] <= t < shift[s][1]
    has_place = lambda s, t: stock[s] < docks[s] or (corral and on_shift(s, t))
    coming = dict.fromkeys(docks, 0)          # bikes a van is already on its way to bring (+) or take (-)
    begin, end = van_hours[0] * 60, van_hours[1] * 60
    done = dict.fromkeys(range(vans), end)
    dice = np.random.default_rng(2027)
    no_bike, no_dock = {}, {}
    moved = stops = beside = 0
    shuttle_ready = 0.0
    queue, n = [], 0

    def push(t, kind, item):
        nonlocal n
        n += 1
        heapq.heappush(queue, (t, kind, n, item))

    def note(t, s, what):
        if record is not None:
            record.append((t, s, what, stock[s]))

    def drive(a, b):
        distance = 0 if a == b else depot_km if DEPOT in (a, b) else km(days.where[a], days.where[b])
        return distance * cfg.ROAD_FACTOR / van_kmh * 60

    def load_up(t, s):
        """The parked van leaves with a load if it is there and finds enough bikes."""
        nonlocal moved, stops
        load = min(cfg.VAN_BIKES, stock[s] - keep[s])
        if back[s] <= t and load >= cfg.VAN_BIKES // 2 and (t < shift[s][1] or stock[s] > docks[s]):
            stock[s] -= load
            moved, stops = moved + load, stops + 1
            note(t, s, "van")
            back[s] = t + round_trip(load, depot_km, van_kmh)
            push(back[s], PARKED_VAN_BACK, s)

    for k, (t1, t2, a, b, _) in enumerate(days.trips[day]):
        push(t1, START, k) if a else push(t2, FINISH, k)
    for s, t in back.items():
        push(t, PARKED_VAN_BACK, s)
    for v in range(vans):
        push(begin, VAN_FREE, (v, cfg.S14, 0))

    while queue:
        t, kind, _, item = heapq.heappop(queue)
        if kind == START:
            _, t2, a, b, _ = days.trips[day][item]
            if stock[a] <= 0:
                no_bike[a] = no_bike.get(a, 0) + 1
                note(t, a, "no bike")
                continue
            stock[a] -= 1
            note(t, a, "out")
            if b:
                push(t2, FINISH, item)
        elif kind == FINISH:
            b, electric = days.trips[day][item][3:]
            if points and b == cfg.S14 and stock[b] >= 0.8 * docks[b] and stock[cfg.S12] < docks[cfg.S12] and dice.random() < points:
                b = cfg.S12
            if has_place(b, t):
                stock[b] += 1
                note(t, b, "in")
            elif electric and not ebikes_need_docks:
                note(t, b, "parked beside the rack")
            else:
                no_dock[b] = no_dock.get(b, 0) + 1
                note(t, b, "no dock")
                if spill:
                    for s in days.nearest[b]:
                        if s in docks and has_place(s, t):
                            stock[s] += 1
                            note(t, s, "in (sent on)")
                            break
        elif kind == SHUTTLE_LANDS:           # bikes that find no dock wait for one, and the shuttle waits with them
            bikes = min(item, docks[cfg.S12] - stock[cfg.S12])
            stock[cfg.S12] += bikes
            note(t, cfg.S12, "shuttle")
            if item > bikes and t < 24 * 60:
                push(t + 2, SHUTTLE_LANDS, item - bikes)
                shuttle_ready = max(shuttle_ready, t + 14)
        elif kind == VAN_FREE:
            v, at, load = item
            done[v] = max(done[v], t)
            free = [s for s in here if not on_shift(s, t)]
            job = next_job(at, load, free, stock, coming, docks, van_rule, first, depot_km, drive) if t < end else None
            if job:
                s, bikes = job
                coming[s] += bikes
                push(t + drive(at, s), VAN_ARRIVES, (v, s, load, bikes))
            elif t + 5 < end:
                push(t + 5, VAN_FREE, (v, at, load))
        elif kind == VAN_ARRIVES:
            v, s, load, bikes = item
            coming[s] -= bikes
            bikes = max(bikes, -stock[s]) if bikes < 0 else min(bikes, max(0, docks[s] - stock[s]))
            stock[s] += bikes
            moved, stops = moved + abs(bikes), stops + 1
            note(t, s, "van")
            push(t + cfg.VAN_STOP_MIN + cfg.VAN_BIKE_MIN * abs(bikes), VAN_FREE, (v, s, load - bikes))
        for s in shift:
            beside = max(beside, stock[s] - docks[s])
            load_up(t, s)
        if shuttle and kind in (START, FINISH) and 600 <= t < 1260 and t >= shuttle_ready \
                and stock[cfg.S14] >= min(shuttle[0], docks[cfg.S14]) and docks[cfg.S12] - stock[cfg.S12] >= shuttle[1]:
            bikes = min(10, stock[cfg.S14], docks[cfg.S12] - stock[cfg.S12])
            stock[cfg.S14] -= bikes
            moved, stops = moved + bikes, stops + 1
            shuttle_ready = t + 24            # twelve minutes there, twelve back
            push(t + 12, SHUTTLE_LANDS, bikes)

    minutes = sum(t - begin for t in done.values()) + (11 * 60 if shuttle else 0)
    for s, (a, b) in shift.items():
        minutes += max(back[s], b) - a + (b - a if corral else 0)
    a, b = sum(no_bike.values()), sum(no_dock.values())
    return {"failed": a + b, "no_bike": a, "no_dock": b, "at_14th": no_bike.get(cfg.S14, 0) + no_dock.get(cfg.S14, 0),
            "hours": minutes / 60, "moved": moved, "stops": stops, "beside": beside, "no_bike_at": no_bike, "no_dock_at": no_dock}


def next_job(at, load, stations, stock, coming, docks, rule, first, depot_km, drive):
    """Where a free van goes: the stop that fixes the most docks per minute of work.

    If no station needs it and it is at least half loaded, it unloads where that is quickest: at a station with room or at the depot.
    If half a load waits at the station that comes first, it goes there, and unloads beforehand if it has to.
    """
    fuller_than, down_to, emptier_than = rule
    half_load, best = cfg.VAN_BIKES // 2, None

    def consider(s, bikes):
        nonlocal best
        rate = abs(bikes) / (drive(at, s) + cfg.VAN_STOP_MIN + cfg.VAN_BIKE_MIN * abs(bikes))
        if bikes and (best is None or rate > best[0]):
            best = (rate, s, bikes)

    station, keep = first
    waiting = stock[station] + coming[station] - keep if station in stations else 0
    if waiting >= half_load and cfg.VAN_BIKES - load >= half_load:
        return station, -min(waiting, cfg.VAN_BIKES - load)
    for s in stations if waiting < half_load else []:
        expected, half = stock[s] + coming[s], docks[s] // 2
        if expected > fuller_than * docks[s] and load < cfg.VAN_BIKES:
            consider(s, -min(expected - int(docks[s] * down_to), cfg.VAN_BIKES - load))
        elif expected < emptier_than * docks[s] and load > 0:
            consider(s, min(half - expected, load))
    if best is None and load >= half_load:
        for s in stations:
            room = docks[s] // 2 - (stock[s] + coming[s])
            if room >= 4 and s != station:
                consider(s, min(load, room))
        if depot_km is not None:
            consider(DEPOT, load)
    return best[1:] if best else None
