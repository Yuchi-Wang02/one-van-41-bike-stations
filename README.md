<a href="https://yuchi-wang02.github.io/peak-bloom-playbook/"><img src="docs/art/readme_cover.jpg" alt="A pink road lifts off from the Tidal Basin. 27 docks. 144 bikes."></a>

# Peak Bloom Playbook

**On cherry blossom weekends one bike-share rack in Washington overflows. This project finds out when, tests what would help, and ends in one page a van driver can use.**

[Open the site](https://yuchi-wang02.github.io/peak-bloom-playbook/) · [The run sheet (PDF)](docs/run-sheet.pdf) · [The planner (Excel)](excel/Peak_Bloom_Planner.xlsx) · [Methods](METHODS.md)

## The answer: park the van

- **When.** The rack at Jefferson Dr & 14th St SW overflowed on 9 of 93 March days in 2024, 2025 and 2026. Eight of the nine are weekend days of the cherry blossom festival, and the three Marches have only 12 of those.
- **What helps.** One van that waits at that one rack from 10 am to 5 pm, or only until 1 pm on quiet days, and drives bikes to a depot. In a replay of 53,116 recorded trips it cuts failed trips by 49%, compared with nobody helping. The same van serving all 41 stations from 8 am to 8 pm cuts them by 48%, in more than twice the hours.
- **Why.** In the replay, riders who find this rack full go on to the next free dock and fill the racks around it. More than half of the gain is at other racks, where the van never goes.
- **When to go home.** At 1 pm. But if 20 more bikes have come in than gone out since 5 am, stay until 5 pm.

## How I know the rack overflows

The public trip files list 1,565,644 rides in those three Marches. They do not list bikes that somebody carried away. But the rides give it away. Take the classic bikes, add one for each return and take one off for each departure: on 30 March 2025 the count climbs by 144, in a rack with 27 docks. At least 117 bikes left by hand. With e-bikes it is 125, but an e-bike can sometimes be locked beside a full rack.

<img src="docs/art/readme_proof.png" alt="The running count at 14th St on 30 March 2025 climbs to 144, far above the 27 docks" width="100%">

## What I tested

A failed trip is a recorded trip that does not work in the replay: no bike at the start, or no dock at the end. On the day itself they all worked, while somebody was already taking bikes out. So "Nobody helps" is where the replay starts, not what happened. Trips kept are the ones that no longer fail. Every van is the same van, with the same depot 2 km away. The shuttle moves up to ten bikes at a time, twelve minutes each way.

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

**Is that fair to the van that drives around?** Tell it that 14th St comes first and it does better than the parked van: 1,394 failed trips. But that takes twelve hours a day and a live map of every rack. From 10 am to 5 pm the two are level: 1,558 failed trips if the van also serves the other 40 stations, 1,576 if it only serves 14th St. Going home at 1 pm on quiet days then saves 20 hours and costs nothing: 1,573.

<img src="docs/art/readme_maps.png" alt="Two maps of failed trips at the racks around the Tidal Basin. With nobody helping, 744 trips fail at 14th St and 365 at 12th St. With one van parked at 14th St it is 97 and 97, and the racks within 1 km improve too." width="100%">

Each petal is 10 failed trips, at the rack where they fail. Left: nobody helps. Right: one van, parked at 14th St. The 13 other racks within 1 km lose 65% of their failed trips, though the van never goes there.

**Does it hold on days it has not seen?** I chose the settings on two springs and tested them on the third. The parked van, seven hours every day, cuts failed trips by 45%. A van for all stations, with the best of 80 rules, cuts them by 36% in the same hours, or by 43% with 14th St first. In a twelve-hour day it is 49% and 52%.

**What would break it?** Racks that are too full in the morning. Every plan starts with the racks near the Basin 30% full at 5 am. Half full, the parked van leaves 3,899 failed trips and the van for all stations 2,946. The other danger is a depot that is far away. At 3 km the two are about level, 1,686 failed trips against 1,647. At 4 km the parked van falls behind, 1,831 against 1,659.

**Docks instead of a van?** The rack would need about 130, not 27, with only 8 bikes in them at 5 am.

My first advice was the shuttle. The test killed it.

## What comes next

[Five claims about March 2027](predictions/2027.json) were written down on 19 December 2026. When the March file comes out in April 2027, one command scores them.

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
| `playbook/` | The analysis, in plain Python and pandas |
| `sql/` | The proof and three more questions as SQL queries |
| `results/` | Every table behind the numbers here |
| `predictions/` | The claims for March 2027 and how to score them |
| `excel/` | The planner: how many vans one rack needs, with live formulas |
| `docs/` | The site and the run sheet |
| `tests/` | Checks you can do by hand, and checks that the published numbers match the data |

## What this cannot tell you

It is a replay of past trips, not a trial. It covers three springs and only March. The depot is made up, and so are the van's speed and loading times. Bringing the racks to 30% full the night before is not in the hours. The file holds only riders who found a bike and a dock, and it shows an overflow only where somebody had already made room, so it cannot point to a rack that nobody helped. Today's dock counts are applied to all three years.

## Credits

By Yuchi Wang. It began as a [two-person class dashboard](https://public.tableau.com/views/Ondutyatpeakbloom/Cover?:showVizHome=no). Trips: [Capital Bikeshare](https://capitalbikeshare.com/system-data). Peak-bloom dates: [National Park Service](https://www.nps.gov/subjects/cherryblossom/bloom-watch.htm). Claude helped with the code and the text. The paintings were generated with Google Gemini. The code is under the MIT license; the trip data has its own and is not included. Not affiliated with Capital Bikeshare, Lyft, DDOT or the National Park Service.
