# The dashboard, in Tableau

[![Nine plans by failed trips and van hours, on a painted road](../docs/art/dashboard_plan.jpg)](https://yuchi-wang02.github.io/one-van-41-bike-stations/#dashboard)

**One van, 41 bike stations: where should it go?** Ten pages follow the stations around the Tidal Basin in Washington, DC, from morning to night, and lead to one decision. Pick an hour, a day or a station, and every page keeps it.

[**Open the live dashboard**](https://yuchi-wang02.github.io/one-van-41-bike-stations/live/), published on Tableau Public. On a phone, [the website](https://yuchi-wang02.github.io/one-van-41-bike-stations/#dashboard) is easier to read. Or download `One Van, 41 Bike Stations.twbx` from this folder: it opens in Tableau Desktop and in the free [Tableau Reader](https://www.tableau.com/products/reader), version 2025.3 or newer. The data is inside.

| Page | The question it answers | How it is built |
|---|---|---|
| Cover | Where should one van go? | A rider on a painted road. A click on the curl shows the next hour |
| Where | Where does the crowd start its trips? | 41 station dots on a map picture, and one dot per day for their share of all trips |
| The tide | When do 41 stations fill and empty? | The road is a polygon: net bikes since midnight. A click on it moves the clock, the rider and the sky |
| Six days | Which stations overflow their docks? | One small chart per day for two stations. Polygons shade what is above 27 docks or below zero |
| Afternoon into evening | Where do bikes pile up after 2 pm? | A map with circles sized by net bikes, and one dot per evening at the Jefferson Memorial |
| The plan | Which plan keeps the most trips for the hours it costs? | Nine plans on two scales, joined by a road where no other plan is better on both. A click on a plan shows its twelve days |
| The day | Hour by hour, which station needs bikes or open docks? | A grid of 20 stations and 16 hours with squares sized by net bikes, and a line chart for the station you follow |
| The hour | The same question, two hours at a time | Bars above and below a painted horizon, and the four stations that move most |
| Reading the figures | How do I read the numbers? | Text |
| Data and sources | Where do the numbers come from? | Text |

**What holds it together.** Parameters keep one hour, one day and one station for all pages, and one plan for the page The plan. A click changes them (parameter actions), calculated fields read them, and dynamic zone visibility shows the sky, the texts and the highlights that fit. One click to follow in Tableau Desktop, on The tide: the action *The tide: the road sets Now* writes the parameter *Now (two-hour window)*, the field *Sky is evening (from 6 pm)* reads it, and the evening sky appears. The 52 sheets read small extracts with sums, not the 1.6 million trips.

## Two definitions that differ from the replay

- **Days.** The six peak-bloom days are the weekend nearest each year's peak date: 16 and 17 March 2024, 29 and 30 March 2025, 28 and 29 March 2026. The replay uses the 12 festival weekend days. Only the page The plan shows those twelve.
- **Bikes.** The pages count all bikes since midnight. The proof on the site counts classic bikes only. So 14th St on 30 March 2025 reads +149 here and 144 there.

## Data

Trips of March 2024, 2025 and 2026: [Capital Bikeshare](https://capitalbikeshare.com/system-data). Peak-bloom dates: [National Park Service](https://www.nps.gov/subjects/cherryblossom/bloom-watch.htm). Maps: © [OpenStreetMap contributors](https://www.openstreetmap.org/copyright), and the map data in the workbook is under the [Open Database License](https://opendatacommons.org/licenses/odbl/). The paintings were generated with Google Gemini. More credits are in the [main README](../README.md#credits). Not affiliated with Capital Bikeshare, Lyft, DDOT or the National Park Service.
