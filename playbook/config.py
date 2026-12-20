"""The dates, places and assumptions of the project. The shuttle and the reward are set in replay.py and experiments.py."""
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"          # official monthly trip files (not in the repository)
RESULTS = ROOT / "results"
SITE_DATA = ROOT / "docs" / "data"

YEARS = (2024, 2025, 2026)

# Peak-bloom dates: National Park Service, https://www.nps.gov/subjects/cherryblossom/bloom-watch.htm
PEAK_BLOOM = {2024: "2024-03-17", 2025: "2025-03-28", 2026: "2026-03-26"}


def _march(year):
    return pd.date_range(f"{year}-03-01", f"{year}-03-31")


MARCH_DAYS = [str(d.date()) for y in YEARS for d in _march(y)]                                          # 93 days
WEEKEND_DAYS = [str(d.date()) for y in YEARS for d in _march(y) if d.dayofweek >= 5]                    # 29 days
# Test days for every plan: the weekend days of the National Cherry Blossom Festival that fall in
# March. The festival opens on 20 March, so the calendar picks these days, not the results.
FESTIVAL_OPENS = 20
TEST_DAYS = [d for d in WEEKEND_DAYS if int(d[-2:]) >= FESTIVAL_OPENS]                                  # 12 days

# Study area: every station within 2 km of the Jefferson Memorial station
CENTER = (38.879819, -77.037413)
RADIUS_KM = 2.0
S14 = "31247"            # Jefferson Dr & 14th St SW: fills up
S12 = "31248"            # Smithsonian / Jefferson Dr & 12th St SW: 324 m away
DOCKS_14 = 27

# Replay assumptions
DAY_START_H = 5          # a replayed day runs from 05:00 to midnight
OPENING = 0.30           # every station opens about a third full
VAN_BIKES = 20           # a van carries 20 bikes ...
VAN_KMH = 15.0           # ... and drives 15 km/h through festival traffic
ROAD_FACTOR = 1.35       # street distance / straight-line distance
VAN_STOP_MIN = 2.0       # park and leave
VAN_BIKE_MIN = 0.5       # load or unload one bike
DEPOT_KM = 2.0           # from every station to a depot where a van can always unload
VAN_HOURS = (8, 20)      # a van that serves every station works from 8 am to 8 pm
VAN_RULE = (0.85, 0.50, 0.15)   # it takes stations over 85% full down to half, and fills stations under 15% up to half
SHIFT = (10, 17)         # the van parked at 14th St works from 10 am to 5 pm ...
GATE_HOUR = 13           # ... or goes home at 1 pm, unless at least GATE more bikes came in than went out since 05:00
GATE = 20
UNKNOWN_DOCKS = 19       # one station has closed since and has no listed dock count
