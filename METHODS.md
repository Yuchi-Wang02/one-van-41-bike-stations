# Method notes

For anyone who wants to check the work. Every result quoted here is in [results/](results/README.md). `python -m playbook.fetch` gets the official trip files and `python -m playbook.run_all` rebuilds every table in a few minutes.

## 1. The count that proves the hand moves

The trip file lists rides. It never says that anyone moved a bike. A running count shows it anyway.

Start at zero. Add one when a classic bike is returned to 14th St, take away one when a classic bike leaves. On 30 March 2025 the count rose by 144. A station with 27 docks cannot take in more than 27 bikes, however empty it was that morning. On paper:

```
  144   biggest rise of the count
-  27   docks in the station
  ---
  117   bikes taken out without a trip record, at least
```

Only classic bikes count, because they have to go back into a dock. An e-bike can sometimes be locked beside a full station, so its return proves nothing. All bikes together give 125; I quote the lower number.

The 27 is today's dock count, applied to earlier years. With twice the docks the answer would still be 144 - 54 = 90.

The same count over all 93 March days finds 9 overflow days and 494 bikes. A [SQL query](sql/02_bikes_that_left_without_a_trip.sql) and the [Python code](playbook/hidden.py) get there by different routes and agree on every day.

Other stations overflow too, but far less. On those nine days at least 586 classic bikes left the stations near the Basin without a trip record, and 494 of them (84%) left 14th St. The next largest case is the station at the Jefferson Memorial, with 34 bikes on 29 March 2025.

## 2. An early bloom brings an early crowd

Share of the city's rides that start at a station within 2 km of the Jefferson Memorial. Bold marks the weekend nearest peak bloom.

| Weekend | 2024 | 2025 | 2026 |
|---|---:|---:|---:|
| Mid-March | **14.7%** | 7.5% | 7.2% |
| One week later | 14.0% | 9.6% | 10.0% |
| Two weeks later | 15.9% | **14.5%** | **13.0%** |

The trees peaked on 17 March in 2024, and on 28 and 26 March in the next two years. The mid-March share was about twice as high in the early year. In 2024 the crowd then stayed, and the station overflowed one and two weeks after the peak.

Averaged over the three years (geometric mean), the peak weekend has 1.63 times the share of the two weekends before it. Two checks on that number:

**Other labels.** In each year, call any one of those three weekends "the peak". That makes 27 labelings. The true one shows the largest rise: 1 of 27, the best score this exact test can give. A steady rise through March would pass it too, so it does not stand alone.

**Other neighborhoods.** The same sum for 588 other groups of 41 neighboring stations. The highest reaches 1.18. The groups overlap, so they are not 588 separate tests, and I take no p-value from them.

## 3. The replay

The replay takes the 53,116 recorded trips of the 12 festival weekend days in March (Saturdays and Sundays from the 20th on) and runs each day again, from 5 am to midnight, under one plan at a time. Every station near the Basin opens 30% full. Stations farther away never run out of bikes or docks.

A failed trip is a recorded trip that does not work in the replay. A rider who finds no bike gives up, and that ride never arrives anywhere. A rider who finds no free dock goes to the nearest station that has one; the trip counts once as failed, and the bike fills a dock there. With nobody helping, 3,100 trips fail: 2,429 for want of a dock and 671 for want of a bike. On the day itself all these trips worked, while somebody was already taking bikes out. So "nobody" is where the replay starts, not what happened. People who gave up on the day are not in the file at all.

Every van is the same van: 20 bikes, 15 km/h, two minutes to park and leave, half a minute a bike, and a depot 2 km away in a straight line, 2.7 km by road, where it can always unload.

- **The parked van** waits at 14th St. As soon as it can take ten bikes and still leave as many as there were at 5 am, it loads up to 20, drives to the depot and comes back. With 13 bikes, its average load, that takes 39 minutes. While it is away nobody makes room.
- **The van for all stations** starts at 14th St, sees the live docks of every station and picks the stop that fixes the most docks per minute. It takes stations that are more than 85% full down to half, and fills stations that are less than 15% full up to half. If no station needs it, it unloads where that is quickest: at a station with room or at the depot.
- **The same van with 14th St first** goes there as soon as half a load waits, and means to leave as many bikes as there were at 5 am. That is the parked van's own rule, with one difference: this van fixes its load when it sets off. If riders come or go while it drives, a few more or fewer bikes are left.

Hours count from the start of the shift to the end of it, or to the end of the last trip if that is later. The first drive from the depot and the last drive home are not counted, for any van.

## 4. Why one station does so much

| Failed trips over the 12 days | At 14th St | At the other stations | Together |
|---|---:|---:|---:|
| Nobody helps | 744 | 2,356 | 3,100 |
| One van for all stations, 8 am to 8 pm | 401 | 1,210 | 1,611 |
| The same, 14th St first | 179 | 1,215 | 1,394 |
| The run sheet | 97 | 1,476 | 1,573 |

The parked van keeps 1,527 trips, and 880 of them at stations it never visits. In the replay, riders who find 14th St full go on to the stations around it and fill those too. Keep the first station open, and the stations within 1 km lose 65% of their failed trips. Farther away it is 8%.

Parking the same van anywhere else does less: 1,524 trips kept at 14th St, 883 at 12th St, the next best of 41.

**Same hours, same tip.** From 10 am to 5 pm a van for all stations leaves 1,833 failed trips. Told to put 14th St first it leaves 1,558, and the van that never moves on leaves 1,576. So the tip is worth about 275 trips, and the tour of the other 40 stations next to nothing. With twelve hours a day the tour pays again: 1,394.

**Busy days and quiet days.** On the four worst days (24 and 30 March 2024, 29 and 30 March 2025) 845 trips fail with the run sheet and 1,051 with the van for all stations. On the other eight days it is the other way round, 728 and 560.

**What it costs.** With the run sheet 756 trips fail for want of a bike, 85 more than with nobody. For want of a dock it is 817, which is 1,612 fewer.

**Hours.** The run sheet keeps 23 trips per hour, the van for all stations 10. A second van adds about three per hour, wherever it goes. On quiet days the parked van could serve the other stations until 5 pm instead of going home at 1 pm: 52 more trips for 21 more hours. People who stay at the station and take bikes beside it while the van is away keep 69 more trips, for 64 more hours.

**Luck.** A small change in speed sends a driving van to other stations in another order. Between 14 and 16 km/h the van for all stations leaves 1,496 to 1,725 failed trips, with 14th St first 1,288 to 1,557. The run sheet moves between 1,569 and 1,602. So I read nothing into a gap of less than about 100.

## 5. Chosen on two years, tested on the third

A setting always looks good on the days it was chosen on. So I leave out one year, choose on the other two, and score the year left out.

| Failed trips in the year left out | 2024 | 2025 | 2026 | Together |
|---|---:|---:|---:|---:|
| Nobody | 1,231 | 1,100 | 614 | 2,945 |
| One van for all stations, 10 am to 5 pm | 725 | 727 | 428 | 1,880 (−36%) |
| The same, 14th St first | 566 | 589 | 516 | 1,671 (−43%) |
| The parked van, seven hours | 572 | 631 | 406 | 1,609 (−45%) |
| One van for all stations, 8 am to 8 pm | 577 | 564 | 372 | 1,513 (−49%) |
| The same, 14th St first | 513 | 483 | 423 | 1,419 (−52%) |

Every row gets the best of nine opening levels. The vans for all stations also choose among 80 rules, the parked van among five shifts of seven hours and the stations open in all three years. All three rounds pick 14th St and 10 am to 5 pm. In the same hours the parked van and the van with 14th St first are level on days they have not seen, and both do better than a van without the tip. The twelve-hour vans do better still, in 146 hours instead of 86.

On the 12 days themselves the best of the 80 rules for a van for all stations reaches 1,525 failed trips, the middle one 1,714. The rule I publish gets 1,611.

The 1 pm rule got the same test. The thresholds chosen are 23, 22 and 25. They catch 8 of 9 overflow days and give no false alarm on 84 quiet days.

## 6. What if an assumption is wrong?

Failed trips over the 12 days, changing one assumption at a time.

| Assumption | Nobody | Shuttle | Run sheet | One van for all | The same, 14th St first | Two vans for all |
|---|---:|---:|---:|---:|---:|---:|
| Hours | | 132 | 66 | 145 | 146 | 289 |
| As published | 3,100 | 2,942 | 1,573 | 1,611 | 1,394 | 1,155 |
| 20% fewer docks everywhere | 6,170 | 6,134 | 4,025 | 4,097 | 3,618 | 2,223 |
| 20% more docks everywhere | 2,127 | 1,984 | 981 | 1,033 | 826 | 815 |
| Riders refused a dock leave the area | 1,832 | 1,678 | 1,253 | 1,251 | 1,148 | 1,067 |
| E-bikes may lock up beside a full station | 2,060 | 1,943 | 1,285 | 1,258 | 1,141 | 989 |
| Vans at 10 km/h, not 15 | 3,100 | 2,942 | 1,686 | 1,882 | 1,678 | 1,313 |
| Depot 1 km away | 3,100 | 2,942 | 1,515 | 1,575 | 1,350 | 1,106 |
| Depot 3 km away | 3,100 | 2,942 | 1,686 | 1,647 | 1,568 | 1,057 |
| Depot 4 km away | 3,100 | 2,942 | 1,831 | 1,659 | 1,497 | 1,145 |
| No depot: vans unload only at other stations | 3,100 | 2,942 | | 1,741 | 1,588 | 1,325 |

What stays: the shuttle helps least, and the run sheet does about as much as one van for all stations in less than half the hours. What changes: at 4 km the trips to the depot take too long, and the parked van falls behind. If refused riders leave the area instead of trying the next station, both cut failed trips by 32%, not 49%. Two vans do better than one in every row.

**The morning matters most.** Every plan starts with the stations near the Basin 30% full at 5 am. From 20 to 35% full the parked van does at least as much as the twelve-hour van for all stations. At 40% it falls behind, 2,333 failed trips against 2,093, and half full it is 3,899 against 2,946. Somebody has to bring the stations to that level the night before, and that work is not in the hours.

**Why a depot at all?** In the replay with nobody helping, 91% of all docks near the Basin are taken at 4 pm on 29 March 2025. A van that can only move bikes from station to station still helps, but less: 1,741 failed trips against 1,611.

## 7. The predictions for 2027

On 19 December 2026 I wrote down [five predictions for March 2027](predictions/README.md), each with a chance that comes from counting. A yes-or-no prediction that was true in k of 3 years gets (k + 1) / 5.

In April 2027 a script marks each one right or wrong and prints the Brier score: the average squared gap between the chance and what happened. 0 is perfect; saying 50% every time gives 0.25. A rehearsal for 2026, made from 2024 and 2025 only, got 5 of 5 right and scored 0.105. It was done after the fact, so it tests the script, not my foresight.

## 8. Assumptions

Set in [config.py](playbook/config.py), the other docks in [station_docks.json](data/station_docks.json). The shuttle and the reward are in [replay.py](playbook/replay.py) and [experiments.py](playbook/experiments.py).

| What | Value | Where it comes from |
|---|---|---|
| Peak bloom | 17 March 2024, 28 March 2025, 26 March 2026 | Published: National Park Service |
| Festival opens | 20 March | Published: National Cherry Blossom Festival |
| Docks | 27 at 14th St, others as listed | Published: station feed, 19 December 2026 |
| Docks at one closed station | 19 | My guess |
| Bikes at 5 am | 30% of docks, 8 at 14th St | My guess; with 20% to 35% the parked van leaves 1,574 to 1,763 failed trips, half full 3,899 |
| The parked van's shift | 10 am to 5 pm | Measured; staying until 6 pm gains 5 trips |
| Bikes it leaves | as many as at 5 am, 8 at 14th St | My rule; leaving 4 to 10 gives 1,576 to 1,609 failed trips |
| 1 pm threshold | 20 | Measured; 20 to 26 all score the same |
| Van | 20 bikes, 15 km/h, streets 1.35 times the straight line, 2 minutes a stop, half a minute a bike | My guess |
| Depot | 2 km from every station | My guess; tested in section 6 |
| Shuttle | 10 bikes, 12 minutes each way | My guess; the trigger is the best of 35 |
| Reward | Half of the riders accept | My guess |

## 9. What I do not know

Three springs are few, and April is not in the data yet. I do not know who moved the bikes, how or when. The file shows an overflow only where somebody had already made room, so it cannot point to a station that nobody helped. And this is a replay of past trips, not a trial: nobody has worked from the run sheet yet.

## 10. What changed along the way

1. All 93 March days, not only the peak weekends. In 2024 the station overflowed on the two weekends after the peak.
2. Classic bikes only in the proof. The number went from 125 to 117.
3. The shuttle advice is gone. This began as a class dashboard that sent bikes 324 m to 12th St. In the replay that means 5% fewer failed trips at best.
4. The plan was a crew that set extra bikes beside the station, with a truck that cost nothing. That was not fair to the vans. Now every van is the same van, with the same depot, and the answer is simpler: park the van.
5. The van that drives around had never been told which station matters. Now one version of it knows that 14th St comes first, and all of them unload where that is quickest. With twelve hours a day it beats the parked van. In the same hours it does not.
