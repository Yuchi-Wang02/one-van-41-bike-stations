"""The hand moves that the trip file proves.

A station with C docks can hold between 0 and C bikes. If the recorded trips would push the stock
above C or below 0, bikes must have left or entered the docks without a trip record.
Trying every possible opening stock and keeping the smallest answer gives a floor:
at least this many bikes were moved, however well the station was stocked that morning.

The published floor counts classic bikes only. A classic bike must be returned to a dock;
an e-bike can sometimes be locked beside a full station, so e-bikes cannot prove anything here.
"""
import numpy as np


def forced_moves(steps, docks, opening):
    """Bikes brought in and carried away if somebody acts only when the station is empty or full."""
    stock, added, removed = opening, 0, 0
    for step in steps:                      # -1 = a ride starts here, +1 = a ride ends here
        stock += step
        if stock < 0:
            added, stock = added + 1, 0
        elif stock > docks:
            removed, stock = removed + 1, docks
    return added, removed


def failed_by_opening(steps, docks):
    """Trips that fail for every opening stock 0..docks when nobody helps (all openings at once)."""
    stock = np.arange(docks + 1)
    failed = np.zeros(docks + 1, dtype=int)
    for step in steps:
        stock = stock + step
        failed += (stock < 0) | (stock > docks)
        stock = np.clip(stock, 0, docks)
    return failed


def minimum_moves(steps, docks):
    """The floor: fewest bikes moved by hand over all opening stocks."""
    by_opening = failed_by_opening(steps, docks)
    best = int(by_opening.argmin())
    added, removed = forced_moves(steps, docks, best)
    return {"moved": added + removed, "added": added, "removed": removed, "best_opening": best}
