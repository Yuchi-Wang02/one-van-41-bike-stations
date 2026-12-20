<a href="https://yuchi-wang02.github.io/one-van-41-bike-stations/#dashboard"><img src="docs/art/dashboard.gif" width="100%" alt="The Tableau dashboard in use. One van parked at 14th St keeps 23 trips per van hour. The shuttle keeps 1, two vans keep 7."></a>

# One Van, 41 Bike Stations: Where Should It Go?

**Park it at the one that overflows most and take the extra bikes to a depot. In a replay of 53,116 Capital Bikeshare trips on 12 cherry blossom festival days, that means 49% fewer failed trips than with no van, in 66 van hours. A van that drives to whichever station needs it most takes 145 hours for 48%.** A trip fails when the rider finds no bike at the start or no free dock at the end.

[**Try the dashboard**](https://yuchi-wang02.github.io/one-van-41-bike-stations/#dashboard) · [Read the story](https://yuchi-wang02.github.io/one-van-41-bike-stations/) · [Run sheet (PDF)](docs/run-sheet.pdf) · [Planner (Excel)](excel/Bike_Van_Planner.xlsx) · [Methods](METHODS.md)

| Built with | What it does |
|---|---|
| **Tableau** | [Ten linked pages](tableau/). Click an hour or a day, and every page keeps it |
| **Python** | [A replay](playbook/replay.py) of nine plans, the one-van plans tested on a year they had not seen |
| **SQL** | [Four queries](sql/) on 1.6 million trip records. One finds the bikes that somebody carried away |
| **Excel** | [A planner](excel/) with live formulas: how many vans does one station need? |
| **One page** | [A run sheet](docs/run-sheet.pdf) for the van driver: the night before, 10 am, 1 pm and 5 pm |

## The problem

Capital Bikeshare has about 800 stations in and around Washington, DC. The 41 in this project are within 2 km of the Jefferson Memorial, beside the cherry trees. On cherry blossom weekends one of them, at Jefferson Dr & 14th St SW, takes in far more bikes than its 27 docks can hold. It overflowed on 9 of 93 March days in 2024, 2025 and 2026: 8 of the 12 March weekend days of the cherry blossom festival, and one weekday.

The public trip files do not say so. They list 1,565,644 rides, and no bike that somebody carried away. But you can count them. Take the classic bikes, add one for each return and take one off for each departure: on 30 March 2025 the count climbs by 144. At least 117 bikes were taken out by hand. With e-bikes it is 125, but an e-bike can sometimes be locked beside a full station.

<img src="docs/art/readme_proof.png" alt="The running count at 14th St on 30 March 2025 climbs to 144, far above the 27 docks" width="100%">

## The plans

A failed trip is a recorded trip that does not work in the replay: no bike at the start, or no dock at the end. "Nobody helps" is the replay without any help. The real days were different: somebody took bikes out, and all these trips worked. The file does not say how many vans or hours that took, so every plan is measured against no help. Trips kept are the ones that no longer fail. Every van is the same van, with the same depot 2 km away. The shuttle takes up to 10 bikes a run and needs no depot.

| Plan, 12 festival weekend days | Failed trips | Change | Hours | Trips kept per hour |
|---|---:|---:|---:|---:|
| Nobody helps | 3,100 | | | |
| Shuttle bikes 324 m to 12th St, best of 35 settings | 2,942 | −5% | 132 | 1 |
| Reward riders who return at 12th St | 2,878 | −7% | | |
| One van for all 41 stations, 10 am to 5 pm | 1,833 | −41% | 85 | 15 |
| One van for all 41 stations, 8 am to 8 pm | 1,611 | −48% | 145 | 10 |
| The same, but 14th St comes first | 1,394 | −55% | 146 | 12 |
| **The run sheet: one van parked at 14th St** | **1,573** | **−49%** | **66** | **23** |
| The run sheet and a second van for all stations | 1,143 | −63% | 211 | 9 |
| Two vans for all stations, 8 am to 8 pm | 1,155 | −63% | 289 | 7 |

**The run sheet.** Wait at 14th St from 10 am and drive bikes to the depot. At 1 pm go home, unless 20 more bikes have come in than gone out since 5 am. Then stay until 5 pm.

**Why it works.** In the replay, riders who find this station full go on to the next free dock and fill the stations around it. More than half of the gain is there, where the van never goes.

<img src="docs/art/readme_maps.png" alt="Two maps of failed trips at the stations around the Tidal Basin. With nobody helping, 744 trips fail at 14th St and 365 at 12th St. With one van parked at 14th St it is 97 and 97, and the stations within 1 km improve too." width="100%">

Each petal is 10 failed trips, at the station where they fail. The 13 other stations within 1 km lose 65% of them. Three stations across the river are counted, not drawn.

**Is that fair to the van that drives around?** Tell it that 14th St comes first and it does better than the parked van: 1,394 failed trips. But that takes twelve hours a day and a live map of every station, and the 80 extra hours keep only 179 more trips, about 2 per hour. From 10 am to 5 pm the two are level: 1,558 failed trips if the van also serves the other 40 stations, 1,576 if it only serves 14th St. Going home at 1 pm on quiet days then saves 20 hours and costs nothing: 1,573.

My first advice was the shuttle, until the replay gave it 5%.

## Does it hold?

**On a year it has not seen.** I chose the settings on two springs and tested them on the third. In seven hours a day, the parked van cuts failed trips by 45%. A van for all stations, with the best of 80 rules, cuts them by 36%, or by 43% with 14th St first. With twelve hours a day those two reach 49% and 52%.

**What would break it.** Stations that are too full in the morning. Every plan starts with them 30% full at 5 am. Half full, the parked van leaves 3,899 failed trips and the twelve-hour van for all stations 2,946. The other danger is a depot that is far away. At 3 km the two are about level, 1,686 failed trips against 1,647. At 4 km the parked van falls behind, 1,831 against 1,659.

**What comes next.** [Five predictions for March 2027](predictions/2027.json) were written down on 19 December 2026. When the March file comes out in April 2027, one command scores them.

## Run it

```
pip install -r requirements.txt
python -m playbook.fetch       # three official trip files, about 60 MB
python -m playbook.run_all     # every number in results/, a few minutes
python sql/run_sql.py          # the main counts again, in SQL
pytest
```

| Folder | What is inside |
|---|---|
| `tableau/` | The dashboard as a Tableau workbook, and how each page is built |
| `playbook/` | The analysis, in plain Python and pandas |
| `sql/` | The proof and three more questions as SQL queries |
| `excel/` | The planner: how many vans one station needs, with live formulas |
| `results/` | Every table behind the numbers here |
| `predictions/` | The predictions for March 2027 and how to score them |
| `docs/` | The site and the run sheet |
| `tests/` | Checks you can do by hand, and checks that the published numbers match the data |

## What this cannot tell you

It is a replay of past trips, not a trial. It covers three springs and only March. The depot is made up, and so are the van's speed and loading times. Bringing the stations to 30% full the night before is not in the hours. The file holds only riders who found a bike and a dock, and it shows an overflow only where somebody had already made room, so it cannot point to a station that nobody helped. Today's dock counts are applied to all three years.

## Credits

By Yuchi Wang. It began as a two-person class dashboard. Trips: [Capital Bikeshare](https://capitalbikeshare.com/system-data). Peak-bloom dates: [National Park Service](https://www.nps.gov/subjects/cherryblossom/bloom-watch.htm). Maps: © [OpenStreetMap contributors](https://www.openstreetmap.org/copyright). Claude helped with the code and the text. The paintings were generated with Google Gemini. The code is under the MIT license; the trip data has its own and is not included. Not affiliated with Capital Bikeshare, Lyft, DDOT or the National Park Service.
