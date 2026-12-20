"""One station, one van: what a van parked beside the station can do, and when it can go home.

This is simple enough to check by hand. Take the recorded returns (+1) and departures (-1) at one station in time
order. A return to a full station and a departure from an empty one is a rider refused. The van waits beside the
station until it can take at least half a load and still leave as many bikes as there were at 05:00. Then it drives
to the depot, unloads and comes back. While it is away nobody makes room.
"""
import math

from . import config as cfg


def round_trip(bikes, depot_km=cfg.DEPOT_KM, kmh=cfg.VAN_KMH):
    """Minutes to load, drive to the depot, unload and drive back. With 20 bikes and 2 km: 45.6."""
    return 2 * (cfg.VAN_STOP_MIN + cfg.VAN_BIKE_MIN * bikes) + 2 * depot_km * cfg.ROAD_FACTOR / kmh * 60


def one_day(moves, docks, opening, shift=None, depot_km=cfg.DEPOT_KM):
    """moves = [(minute, +1 or -1), ...]; shift = (from hour, to hour) of the parked van, None if nobody comes."""
    comes, end = (shift[0] * 60, shift[1] * 60) if shift else (math.inf, 0)       # comes: when the van is next at the station
    stock, waiting, loads, refused = opening, False, [], []

    def load_up(minute):
        nonlocal stock, waiting, comes
        bikes = min(cfg.VAN_BIKES, stock - opening)
        if waiting and minute < end and bikes >= cfg.VAN_BIKES // 2:
            stock -= bikes
            loads.append((minute, bikes))
            waiting, comes = False, minute + round_trip(bikes, depot_km)

    for minute, step in moves:
        while comes <= minute:                          # the van gets here before this rider: is there a load already?
            now, waiting, comes = comes, True, math.inf
            load_up(now)
        if 0 <= stock + step <= docks:
            stock += step
        else:
            refused.append((minute, "no dock" if step > 0 else "no bike"))
        load_up(minute)
    late = [m for m, _ in refused if shift and m >= end]
    return {"refused": len(refused), "refused_after": len(late), "no_dock": sum(why == "no dock" for _, why in refused),
            "no_bike": sum(why == "no bike" for _, why in refused), "carried": sum(n for _, n in loads), "loads": loads, "refusals": refused}


def net_by(moves, hour):
    """Returns minus departures up to a given hour."""
    return sum(step for minute, step in moves if minute < hour * 60)


def crossings(moves, docks):
    """Starting empty: the minutes at which one bike more than the docks can hold comes in."""
    stock, out = 0, []
    for minute, step in moves:
        stock = max(0, stock + step)
        if stock > docks:
            stock = docks
            out.append(minute)
    return out
