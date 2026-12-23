# K07–K08 · External panels and publication times

Recorded on 23 December 2026 before computing the external scores. We inspected time coverage, column definitions, missingness and sample API responses. Prior work on the local weather archive is possible. Neither panel was used for the earlier TKX-Lab source study. This is retrospective external validation, without a new field trial.

## K07 · Frozen evaluation

Keep the [K04/K05 design](K04-K05-design.md), [K06 control](K06-design.md), 90-day windows, four-day separation, late and timely lags, training-only choice, coefficients, budgets, floors and consistency checks unchanged. Use the shipped source implementation. Compare results separately by panel. Generalization across both panels requires the same rule to pass in each. Keep K06 exploratory. Count wins and ties separately, show both cross-target references, report raw savings only in compatible units. No tuning on these results.

- European demand. Use the [OPSD 2020-10-06 hourly single-index data](https://data.open-power-system-data.org/time_series/2020-10-06/), UTC interval starts in 2016–2019. Move to interval ends. Keep all complete two-letter national columns ending in `_load_actual_entsoe_transparency` (AT, BE, CH, DE, DK, ES, HR, HU, IT, NL, PL, PT, SE, SI). Exclude subareas to avoid nested totals. Complete-case selection uses coverage across the panel. Upstream transformations may include interpolation. Budget five.
- Weather. Local WTH.csv, 2010–2013, naive hourly clock treated as UTC for replay only. Use visibility, dry bulb, wet bulb and dew point in Celsius, relative humidity, wind speed and station pressure. Exclude duplicate Fahrenheit representations, altimeter and circular wind direction. Some variables still share physical or computational relationships. Budget one. Site identity and original arrival records are unverified.

## K08 · Descriptive access audit

Use [Elexon AGWS](https://bmrs.elexon.co.uk/api-documentation/endpoint/datasets/AGWS/stream), actual or estimated solar, onshore and offshore wind generation. Request publications in 2025 plus two days for late records. For settlement intervals starting in 2025 UTC, measure delay from **end** of each half hour to the earliest recorded publication for that interval and type. Keep first values and count later versions separately. Inspect missing, conflicting and early records before replay. Do not silently interpolate or substitute later corrections. Require both half hours to calculate an hourly average. Availability is the later publication.

Report median, upper quantiles, maximum and coverage. Compare a daily same-hour forecast using observed publication times with hypothetical immediate availability and simulated 24-hour delay. Issue at 23:00 UTC. Use the final 90 complete days, 28 days of history and common targets. If gaps prevent a complete replay, report them and restrict the comparison to complete eligible days. No generalization rule on this single period.

Separate the provider timestamp, actual receipt by this client for sampled requests and hypothetical polling schedules. Record response bytes, elapsed time and successful requests. Compare 5, 15 and 60 minute polling from UTC midnight with ideal publication access, assuming a poll at an exact publication timestamp includes that record. Charge requests per feed, including all three types together. Report documented tariffs where available and otherwise use explicit units or user-supplied costs. No subscription purchase or financial return claim.
