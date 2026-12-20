# Results

Written by `python -m playbook.run_all`, the files in `sql/` by `python sql/run_sql.py`. Only sums and counts are here: the license of the trip files does not allow republishing them.

`failed` always means failed trips in the replay: recorded trips that do not work in it, because there is no bike at the start or no dock at the end. They are counted at all stations near the Basin. `failed_2024`, `failed_2025` and `failed_2026` split the same number by year. "All 12 days" are the festival weekend days in March: Saturdays and Sundays from the 20th on. Where a table does not say otherwise, every station opens 30% full, and the van parked at 14th St works from 10 am to 5 pm.

| File | One row is | Columns that need explaining |
|---|---|---|
| `summary.json` | Not a table: the numbers quoted in the README, on the run sheet and on the site | `change`: against "Nobody helps", so -0.49 is 49% fewer failed trips. `hours`: van hours over the 12 days, the last trip included, plus the hours of a corral. `kept_per_hour`: trips kept for each of these hours. `at_14th`, `elsewhere`: where the failed trips are. `other_racks`: the stations closer than 1 km to 14th St, and those farther away. `busiest_days`: the four days with the most failed trips when nobody helps |
| `overflow_days.csv` | One March day at 14th St, 93 in all | `classic_biggest_rise`: the most the running count of classic bikes climbed that day, from midnight on. `classic_taken_out`: at least this many left without a trip record. `classic_if_twice_the_docks`: the same with 54 docks. `all_bikes_taken_out`: the same with e-bikes included. `net_by_1pm`: returns minus departures from 5 am to 1 pm, all bikes. `first_overflow`, `last_overflow`: first and last bike too many if the station was empty at 5 am and nobody helped |
| `hidden_moves.csv` | One station on one day where bikes must have been moved by hand | `taken_out`, `brought_in`: at least this many, classic bikes only |
| `pooled_floor.csv` | One overflow day, classic bikes only | `out_at_14th`, `in_at_12th`, `out_at_12th`: hand moves at each station on its own. `moved_if_one_rack`: hand moves still needed if the two were one station with 54 docks |
| `bloom_weekends.csv` | One full March weekend in one year | `position`: 3 is mid-March in every year. `basin_share`: share of the city's rides that start within 2 km of the Jefferson Memorial, 0.15 is 15%. `is_peak_weekend`: the weekend nearest peak bloom |
| `bloom_neighbourhoods.csv` | One other neighborhood: a station and the 40 nearest to it | `rise`: share of rides on the peak weekend divided by the share on the two weekends before, averaged over three years |
| `bloom_rings.csv` | One ring around the Jefferson Memorial | `from_km`, `to_km`: distance from the Memorial. `rise`: the same sum |
| `gate.csv` | One year left out, 1 pm rule, all its March days | `chosen_threshold`: chosen on the other two years. `caught`: overflow days on which the rule says stay. `false_alarms`: quiet days on which it says stay |
| `clock_out.csv` | One time to go home on one day, at 14th St alone | `go_home`: end of the parked van's shift, or "never came". `loads`: trips to the depot. `carried`: bikes on those trips. `refused`: riders who find no dock or no bike, the sum of `no_dock` and `no_bike`. `refused_after`: those refused after the shift; 0 if the van never came |
| `compare_plans.csv` | One plan on one festival weekend day | `no_bike` and `no_dock` add up to `failed`. `at_14th`: failed trips at 14th St. `hours`: van hours that day, plus the hours of the corral; for the shuttle, its 11 hours on duty. `moved`: for the parked van, bikes taken to the depot; for a van for all stations, bikes loaded plus bikes unloaded; for the shuttle, bikes taken along. `stops`: trips of the parked van, stops of a van for all stations, runs of the shuttle. `beside`: the most bikes that stand beside the station at one time, only with a corral |
| `where_trips_fail.csv` | One station, all 12 days | `nobody`, `run_sheet`: failed trips there under the two plans. `km_from_14th`: distance from 14th St. `km_east`, `km_north`: position seen from 14th St, below zero is west or south |
| `nobody_settings.csv` | One opening level, nobody helping, all 12 days | `opening_level`: share of docks with a bike at 5 am, the same at every station |
| `parked_settings.csv` | One shift of seven hours for the van parked at 14th St, at one opening level, all 12 days | `from_hour`, `to_hour`: 17 is 5 pm |
| `which_hours.csv` | One shift for the van parked at 14th St, all 12 days | `from_hour`, `to_hour`: 17 is 5 pm |
| `bikes_to_leave.csv` | One number of bikes that the parked van leaves in the station, all 12 days | `leave`: 8 is the published plan, as many as at 5 am |
| `van_settings.csv` | One rule for one plan with a van for all stations, at one opening level, all 12 days | The van takes bikes from stations that are more than `fuller_than` full until they are `down_to` full, and fills stations that are less than `emptier_than` full up to half. 0.85 is 85% |
| `shuttle_settings.csv` | One trigger for the shuttle, all 12 days | `bikes_at_14th`, `free_docks_at_12th`: the shuttle leaves when there are at least this many of each |
| `more_docks.csv` | One size of the 14th St station, nobody helping, all 12 days | `docks_at_14th`: 27 is today's station |
| `which_station.csv` | The van parked at one station on one day | `kept`: failed trips avoided, against nobody; below zero, more trips fail with the van |
| `held_out.csv` | One plan in one year left out | `held_out`: the year left out. `failed`: failed trips in that year with the settings that do best in the other two. `chosen`: those settings |
| `van_speeds.csv` | One plan at one speed of the vans, all 12 days | `kmh`: 15 is the published speed |
| `how_full_is_the_area.csv` | One half hour of one day, nobody helping | `share_full`: share of all docks in the area that hold a bike |
| `what_if.csv` | One plan on one day with one assumption changed | `assumption`: the only thing that changed. The parked van cannot work without a depot, so the run sheet has no row there |
| `rehearsal_2026.csv` | One prediction for 2026, made from 2024 and 2025 only | `seen`: what happened, as True or False, bikes on the worst day, or share of rides |
| `sql/*.csv` | One line of the answer to the query of the same name in [sql/](../sql) | `taken_out_by_hand`: the same number as `classic_taken_out` above |
