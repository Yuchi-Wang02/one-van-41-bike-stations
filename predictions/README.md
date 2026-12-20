# Five predictions for March 2027

Written down on 19 December 2026, before the trees bloom, from the springs of 2024, 2025 and 2026. The predictions as made are in [2027.json](2027.json). The festival weekend days in March are 20, 21, 27 and 28 March 2027.

| | Prediction | Chance | What 2024, 2025 and 2026 showed |
|---|---|---:|---|
| 1 | 14th St overflows on at least one festival weekend day in March | 80% | yes, yes, yes |
| 2 | 14th St does not overflow on any March day before the 20th | 80% | yes, yes, yes |
| 3 | The 1 pm rule makes the right call on every festival weekend day in March | 60% | no, yes, yes |
| 4 | No day beats the record of 117 classic bikes taken out | 75% | worst day: 95, 117, 22 |
| 5 | On the last full weekend of March, 11.3 to 17.7% of the city's rides start near the Basin | 80% | 15.9%, 14.5%, 13.0% |

**Where the chances come from.** A yes-or-no prediction that was true in k of 3 years gets (k + 1) / 5. "No new record" gets 3 in 4, because each of the four years is equally likely to hold it. The range in prediction 5 is an 80% prediction interval from the three values.

**What counts as an overflow.** The running count of classic bikes rises by more than 27, the number of docks. Prediction 3 counts all bikes, for the rule and for the overflow. In the past three years both counts gave the same nine days. "Near the Basin" means a station within 2 km of the Jefferson Memorial.

## How to score them in April 2027

1. The March file normally appears in the first days of April. Download `202703-capitalbikeshare-tripdata.zip` from [capitalbikeshare.com/system-data](https://capitalbikeshare.com/system-data) and put it in `data/raw/`, still zipped. `playbook.fetch` only gets the three study years.
2. Run `python -m playbook.forecast 2027`. It prints right or wrong for each prediction, what was seen, and the Brier score: the average squared gap between the chance and what happened. 0 is perfect; saying 50% every time gives 0.25.
3. Add the printout to this folder, whatever it says.

`python -m playbook.forecast 2026` shows what the printout looks like. That rehearsal makes the same predictions for 2026 from 2024 and 2025 only: 5 of 5 right, Brier score 0.105. It was done after the fact.

## When a prediction is void

Predictions 1 to 4 are void if station 31247 is closed or its dock count changes. The script does not check this. Look up the dock count in the [station feed](https://gbfs.lyft.com/gbfs/2.3/dca-cabi/en/station_information.json) during March 2027, because the feed shows only the present. Prediction 5 does not depend on the station and counts either way.

## The one rule here

Nobody edits `2027.json` after it is published. `run_all` writes it only if it is missing, and the commit history shows any change. If a prediction turns out to be badly worded, the note goes into this page and the file stays as it is. Do not add 2027 to `YEARS` in `config.py` before scoring: the script would then work out its predictions again instead of reading `2027.json`.
