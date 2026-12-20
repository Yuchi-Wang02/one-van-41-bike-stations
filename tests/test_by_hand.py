"""Seventeen small cases you can check with a pencil. No data files needed.

    python -m pytest tests/test_by_hand.py

In every list +1 is a bike coming in and -1 is a bike going out. Times are minutes after midnight (600 = 10 am).
"""
import random

import pytest

from playbook import config as cfg, experiments as ex, replay as rp
from playbook.forecast import claims, score
from playbook.hidden import failed_by_opening, minimum_moves
from playbook.rack import net_by, one_day, round_trip
from playbook.replay import DEPOT, replay


# ---------------------------------------------------------------- the running count

def test_a_rise_of_5_in_a_rack_with_3_docks_means_2_bikes_were_taken_out():
    # Running count: 1, 2, 1, 2, 3, 4, 5. A station with 3 docks cannot hold 5 more bikes than it started with.
    floor = minimum_moves([+1, +1, -1, +1, +1, +1, +1], docks=3)
    assert (floor["removed"], floor["added"]) == (2, 0)


def test_the_opening_stock_does_not_matter():
    # Five bikes come in. An empty station takes 3 and 2 are too many; a full station has no room for any of the 5.
    # The smallest answer is published, so nobody can say "perhaps the station was empty that morning".
    five_come_in = [+1] * 5
    assert list(failed_by_opening(five_come_in, docks=3)) == [2, 3, 4, 5]      # opening with 0, 1, 2, 3 bikes
    assert minimum_moves(five_come_in, docks=3)["removed"] == 2


def test_bikes_may_also_have_to_be_brought_in():
    # Four bikes leave a station that holds 3 at most: one was brought in. Then five come in: two were taken out.
    floor = minimum_moves([-1] * 4 + [+1] * 5, docks=3)
    assert (floor["added"], floor["removed"], floor["moved"]) == (1, 2, 3)


# ---------------------------------------------------------------- one station, one van

@pytest.fixture
def small_van(monkeypatch):
    """A van that carries 4 bikes and leaves with at least 2. The road to the depot and back takes 21.6 minutes.

    With 2 bikes it is away for (2 + 1) + (2 + 1) + 21.6 = 27.6 minutes, with 4 bikes for (2 + 2) + (2 + 2) + 21.6 = 29.6.
    """
    monkeypatch.setattr(cfg, "VAN_BIKES", 4)


def test_a_full_van_is_away_for_45_6_minutes():
    # Load 20 bikes: 2 minutes for the stop and 20 x 0.5 for the bikes = 12. Unload them: 12 again.
    # The road: 2 km x 1.35 = 2.7 km there and 2.7 km back, 5.4 km at 15 km/h = 21.6. Together 12 + 12 + 21.6 = 45.6.
    assert round_trip(20) == pytest.approx(45.6)


def test_the_van_waits_until_it_can_take_10_bikes_and_leave_8():
    # 27 docks, 8 bikes at 5 am. Nine come in: 17 - 8 = 9, so the van waits. The tenth comes in at 11:09: it takes 10, and 8 are left.
    ten = [(660 + i, +1) for i in range(10)]
    assert one_day(ten[:9], docks=27, opening=8, shift=(10, 17))["loads"] == []
    assert one_day(ten, docks=27, opening=8, shift=(10, 17))["loads"] == [(669, 10)]


def test_nobody_makes_room_while_the_van_is_away(small_van):
    # 6 docks, 1 bike at 5 am, 5 more before 10:00. The van comes at 10:00, takes 4, leaves 2 and is away for 29.6 minutes.
    # Four riders fill the station again, so 10:10 and 10:20 are refused. At 10:29.6 the van takes 4 more, and 10:30 finds a dock.
    moves = [(540 + i, +1) for i in range(5)] + [(601 + i, +1) for i in range(4)] + [(610, +1), (620, +1), (630, +1)]
    day = one_day(moves, docks=6, opening=1, shift=(10, 17))
    assert day["loads"] == [(600, 4), (pytest.approx(629.6), 4)]
    assert day["refusals"] == [(610, "no dock"), (620, "no dock")]


def test_the_van_starts_no_trip_after_its_shift(small_van):
    # 3 docks, 1 bike at 5 am, shift from 10 to 11 am. The station is full at 10:59: the van takes 2 and is back at 11:26.6.
    # Now its shift is over. Two riders have filled the station, so 11:10 and 11:40 are refused.
    moves = [(658, +1), (659, +1), (661, +1), (662, +1), (670, +1), (700, +1)]
    day = one_day(moves, docks=3, opening=1, shift=(10, 11))
    assert (day["loads"], day["refused"], day["refused_after"]) == ([(659, 2)], 2, 2)
    # The last trip counts in its hours: from 10:00 to 11:26.6.
    assert replay(one_rack(moves, docks=3), DAY, {A: 1, B: 0, C: 0}, parked={A: (10, 11)})["hours"] * 60 == pytest.approx(86.6)

    # Another day: the van waits from 10:00 without a load and goes home. The station fills up at 11:00 sharp, too late for a trip,
    # and 11:10 is refused. rack.py and the replay have to say the same.
    moves = [(659, +1), (660, +1), (670, +1)]
    day = one_day(moves, docks=3, opening=1, shift=(10, 11))
    assert (day["loads"], day["refused"]) == ([], 1)
    day = replay(one_rack(moves, docks=3), DAY, {A: 1, B: 0, C: 0}, parked={A: (10, 11)})
    assert (day["moved"], day["failed"]) == (0, 1)


def test_the_1_pm_rule(monkeypatch):
    # 22 bikes in and 2 out before 1 pm: 20 more came in, so the van stays until 5 pm. A bike at 1 pm sharp is too late to count.
    morning = [(600 + i, +1) for i in range(22)] + [(700, -1), (779, -1), (780, +1)]
    assert net_by(morning, cfg.GATE_HOUR) == 20
    monkeypatch.setattr(ex, "_rack", lambda day: morning)
    assert ex.run_sheet(DAY) == {"parked": {A: (10, 17)}}
    # Without the first bike it is 19, and the van goes home at 1 pm.
    monkeypatch.setattr(ex, "_rack", lambda day: morning[1:])
    assert ex.run_sheet(DAY) == {"parked": {A: (10, 13)}}


# ---------------------------------------------------------------- the replay, on a street with three stations

A, B, C = cfg.S14, cfg.S12, "C"                             # A is the busy station, B is next door, C is further on
OUTSIDE = None                                              # anywhere outside the study area
DAY = "2025-03-30"


class SmallStreet:
    """Stands in for replay.Days: three stations and a handful of trips."""

    def __init__(self, trips, docks):
        self.trips = {DAY: [(leaves, arrives, start, end, False) for leaves, arrives, start, end in trips]}
        self.docks = docks
        self.nearest = {A: [B, C], B: [A, C], C: [B, A]}
        self.where = dict.fromkeys(docks, cfg.CENTER)       # so close that a van needs no time between them, only 10.8 minutes to the depot


def one_rack(moves, docks):
    """The riders of one_day() as trips from and to the outside. B and C have room for everybody who is sent on."""
    trips = [(minute - 10, minute, OUTSIDE, A) if step > 0 else (minute, minute + 10, A, OUTSIDE) for minute, step in moves]
    return SmallStreet(trips, docks={A: docks, B: 999, C: 999})


@pytest.fixture(autouse=True)
def three_stations(monkeypatch):
    monkeypatch.setattr(rp, "stations_in", lambda year: [A, B, C])


def bikes_at_the_end(opening, log):
    """The last stock written in the log for each station, and for the depot if a van has been there."""
    return {**opening, **{station: stock for _, station, _, stock in log}}


def test_the_replay_and_rack_py_agree_on_one_rack():
    # Two programs, one rule, twenty made-up days: 400 riders at random minutes, three in five bring a bike, at a station like 14th St.
    # Both refuse the same riders, and the van leaves at the same minutes with as many bikes.
    dice = random.Random(2027)
    for _ in range(20):
        moves = sorted((dice.randrange(300, 1440), dice.choice([+1, +1, +1, -1, -1])) for _ in range(400))
        alone, log = one_day(moves, docks=27, opening=8, shift=(10, 17)), []
        day = replay(one_rack(moves, docks=27), DAY, {A: 8, B: 0, C: 0}, parked={A: (10, 17)}, record=log)
        assert [(minute, what) for minute, _, what, _ in log if what in ("no dock", "no bike")] == alone["refusals"]
        assert [minute for minute, _, what, _ in log if what == "van"] == [minute for minute, _ in alone["loads"]]
        assert day["moved"] == alone["carried"]


def test_a_refused_bike_goes_to_the_nearest_free_dock_and_counts_once():
    # A and B are full, C has one free dock. The rider tries A, rides past B and ends at C: one failed trip, not two.
    street = SmallStreet([(590, 600, OUTSIDE, A)], docks={A: 2, B: 2, C: 2})
    opening, log = {A: 2, B: 2, C: 1}, []
    day = replay(street, DAY, opening, record=log)
    assert (day["failed"], day["no_dock_at"]) == (1, {A: 1})
    assert bikes_at_the_end(opening, log) == {A: 2, B: 2, C: 2}


def test_a_staffed_corral_refuses_nobody_during_the_shift(small_van):
    # 3 docks, 1 bike at 5 am, shift from 10:00 to 10:15. Two riders fill the station, the van takes 2 at 10:02 and is back at 10:29.6.
    # Six more riders come while it is away: 1 + 6 = 7 bikes, 4 of them beside the station. At 10:20 nobody is there: refused.
    riders = [(590, 601 + i, OUTSIDE, A) for i in range(8)] + [(590, 620, OUTSIDE, A)]
    street, opening, log = SmallStreet(riders, docks={A: 3, B: 9, C: 9}), {A: 1, B: 0, C: 0}, []
    corral = replay(street, DAY, opening, parked={A: (10, 10.25)}, corral=True, record=log)
    assert (corral["failed"], corral["beside"]) == (1, 4)
    # The van does not go home yet. It takes the 4 bikes away, 3 are left in the docks, and it is back at 10:59.2.
    assert (corral["moved"], bikes_at_the_end(opening, log)[A]) == (2 + 4, 3)
    assert corral["hours"] * 60 == pytest.approx(59.2 + 15)                         # the van, and the people at the corral
    # Without the corral only two of the six find a dock, and the van goes home at 10:29.6.
    alone = replay(street, DAY, opening, parked={A: (10, 10.25)})
    assert (alone["failed"], alone["beside"], alone["moved"]) == (4 + 1, 0, 2)


def test_the_shuttle_loses_no_bike_when_12th_st_is_full():
    # A is full at 10:00 with 3 bikes, B has two free docks: the shuttle takes 2 bikes and gets there at 10:12.
    # At 10:05 a rider takes one of the two docks, so only one bike fits. The other waits until a rider leaves B at 10:19.
    street = SmallStreet([(590, 600, OUTSIDE, A), (590, 605, OUTSIDE, B), (619, 640, B, OUTSIDE)], docks={A: 3, B: 3, C: 3})
    opening, log = {A: 2, B: 1, C: 0}, []
    assert replay(street, DAY, opening, shuttle=(3, 1), record=log)["moved"] == 2
    assert [(minute, stock) for minute, _, what, stock in log if what == "shuttle"][-1] == (620, 3)
    assert bikes_at_the_end(opening, log)[B] == 1 + 1 - 1 + 2                       # opening, rider in, rider out, shuttle


def test_a_van_drops_its_load_at_the_depot_when_no_rack_has_room(small_van):
    # A is full, so the van for all stations takes 4 of its 8 bikes. B and C are half full already: the 4 go to the depot.
    opening, log = {A: 8, B: 2, C: 2}, []
    day = replay(SmallStreet([], docks={A: 8, B: 4, C: 4}), DAY, opening, vans=1, record=log)
    assert bikes_at_the_end(opening, log) == {A: 4, B: 2, C: 2, DEPOT: 4}
    assert (day["moved"], day["stops"]) == (4 + 4, 2)                               # four bikes loaded, four unloaded
    # If C has 12 docks, half is 6 and there is room for 4: the van does not need the depot.
    log = []
    replay(SmallStreet([], docks={A: 8, B: 4, C: 12}), DAY, opening, vans=1, record=log)
    assert bikes_at_the_end(opening, log) == {A: 4, B: 2, C: 6}


def test_a_van_that_puts_one_rack_first(small_van):
    # C is full. A still has five free docks, but two bikes have come in since 5 am, and that is half a load.
    # At 8:00 a van for all stations starts with C and leaves 4 bikes there. If A comes first, it goes to A and leaves the 1 bike of 5 am.
    street, opening = SmallStreet([(400, 410, OUTSIDE, A), (400, 420, OUTSIDE, A)], docks={A: 8, B: 4, C: 8}), {A: 1, B: 2, C: 8}
    for first, stop in [(None, (480, C, 4)), (A, (480, A, 1))]:
        log = []
        replay(street, DAY, opening, vans=1, first=first, record=log)
        assert next((minute, station, stock) for minute, station, what, stock in log if what == "van") == stop


def test_bikes_are_conserved(small_van):
    # Twelve bikes: 8 in A (8 docks), 1 in B (2 docks), 3 in C (6 docks), and one van for all stations from 8 am.
    #  8:00  A is full: the van takes 4. B and C are half full, so the 4 go to the depot.
    #  9:10  A rider from C takes the last dock at B. 9:11: a rider from A finds no dock at B and goes back to A.
    #  9:25  The van takes one of the two bikes at B. One bike is less than half a load, so it stays in the van.
    # 23:50  The last rider leaves A and is still riding at midnight.
    trips = [(540, 550, C, B), (545, 551, A, B), (1430, 1450, A, OUTSIDE)]
    opening, log = {A: 8, B: 1, C: 3}, []
    replay(SmallStreet(trips, docks={A: 8, B: 2, C: 6}), DAY, opening, vans=1, record=log)
    stock, riding, in_the_van = {**opening, DEPOT: 0}, 0, 0
    for _, station, what, now in log:
        change, stock[station] = now - stock[station], now
        if what == "van":
            in_the_van -= change
        else:
            riding -= change
            assert change == {"out": -1, "in": 1, "in (sent on)": 1, "no dock": 0}[what]
    assert (stock, riding, in_the_van) == ({A: 3, B: 1, C: 2, DEPOT: 4}, 1, 1)
    assert sum(stock.values()) + riding + in_the_van == 12


# ---------------------------------------------------------------- the claims

def test_the_chances_come_from_counting():
    # True in 3 of 3 years: (3 + 1) / (3 + 2) = 80%. In 2 of 3 years: 60%. No new record after 3 years: 3 / 4 = 75%.
    year = {"overflow_on_a_festival_weekend_day": True, "no_overflow_before_the_festival": True, "rule_right_every_day": True}
    past = [{**year, "worst_day": 95, "last_weekend_share": 0.10, "rule_right_every_day": False},
            {**year, "worst_day": 117, "last_weekend_share": 0.12},
            {**year, "worst_day": 22, "last_weekend_share": 0.14}]
    made = claims(past)
    assert [c["chance"] for c in made] == pytest.approx([0.80, 0.80, 0.60, 0.75, 0.80])
    assert made[3]["at_most"] == 117
    # Shares 10, 12, 14%: mean 12, spread 2. The t table gives 1.886 for 2 degrees of freedom, and 1.886 x 2 x sqrt(4/3) = 4.4.
    assert made[4]["between"] == pytest.approx([7.6, 16.4])


def test_the_scoring_rule():
    # Said 80% and it came true: miss 0.2, squared 0.04. Said 60% and it did not: squared 0.36. The score is the average, 0.2.
    made = [{"id": 1, "claim": "it overflows", "key": "over", "chance": 0.8},
            {"id": 2, "claim": "no day above 117", "key": "worst", "at_most": 117, "chance": 0.6}]
    rows, brier = score(made, {"over": True, "worst": 118})
    assert [r["right"] for r in rows] == [True, False]
    assert brier == pytest.approx(0.2)
    # Exactly on the line is still right, for a record and for a range.
    edge = [made[1], {"id": 5, "claim": "11.3 to 17.7%", "key": "share", "between": [11.3, 17.7], "chance": 0.8}]
    assert [r["right"] for r in score(edge, {"worst": 117, "share": 0.113})[0]] == [True, True]
    assert [r["right"] for r in score(edge, {"worst": 117, "share": 0.178})[0]] == [True, False]
