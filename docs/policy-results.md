# When should we spend more on data?

23 December 2026 · [K11 client test](K11-design.md) · [K12 and K13 design](K12-K13-design.md) · [K14 follow-up](K14-design.md) · [Reproduction summaries](policy-reference.json)

The planner separates two questions. A request log lets us measure how old the newest response is at each decision. Forecast replay lets us estimate the error associated with polling a shared feed at different intervals. The experiments use different data and clocks. Neither assumes a monetary value for an error.

## K11 · Real client responses and information age

On 23 December 2026, starting at 15:18:30 UTC, this client made 48 [Elexon frequency](https://bmrs.elexon.co.uk/api-documentation/endpoint/system/frequency) requests 15 seconds apart. All returned within their own slot. Median HTTP completion time was 0.337 seconds. There were just seven distinct newest measurement timestamps. Requests returned 285,097 body bytes in total. A quick response can contain an old measurement.

At each following 15-second deadline we used only replies already received. Information age is the time since the newest accessible measurement. We selected an interval using the first 24 deadlines and checked the next 24. Slower schedules are subsets of real responses. They assume that fewer requests would leave response timing unchanged. They are not separate live trials. The declared loss is mean age plus 30 seconds of equivalent loss per call divided across deadlines. There is no measured monetary charge.

| Interval | Earlier mean age (s) | Later mean age (s) | Later calls | Later bytes | Later loss |
|---|---:|---:|---:|---:|---:|
| 15 s | 102.5 | 97.5 | 24 | 142,801 | 127.50 |
| 30 s | 112.5 | 112.5 | 12 | 71,029 | 127.50 |
| 60 s | 112.5 | 112.5 | 6 | 35,886 | 120.00 |
| 120 s | 112.5 | 112.5 | 3 | 18,315 | 116.25 |

The earlier choice of 120 seconds minimized later loss at the original offset. Compared with 15 seconds it used 87.5% fewer calls while adding 15 seconds of mean age in the second half. The switch from 15 to 120 seconds occurs at a penalty of 11.43 seconds on the earlier data and 17.14 seconds on the later data. A short sample cannot establish a production schedule.

### K15 · A different start time changes that conclusion

The [exploratory offset check](K15-design.md) retained the original choice and shifted the first query on the 15-second grid. We scored 16 later deadlines after eight warm-up slots. At 120 seconds, average age ranged from 97.5 to 202.5 seconds depending on the offset. Only **two of eight** offsets strictly beat the 15-second reference at the original penalty. Worst loss by interval was 127.50, 127.50, 150.00 and 206.25 respectively. There was no strict improvement over dense polling in the worst case. A single observation phase is inadequate evidence for slowing a feed.

[The regression test](../test_access.py) reproduces the decision and phase counts from relative ages at each deadline. It omits actual measurement values and client timestamps. The original request trace stays local. To sample a different period explicitly, run `python observe_access.py reports/client.jsonl` then `python tkx.py --receipts reports/client.jsonl`. See [the input format](../README.md#interactive-access-planner).

## K12 · Forecast cost on a later year

We froze an access policy using the first releases of [Elexon AGWS](https://bmrs.elexon.co.uk/api-documentation/endpoint/datasets/AGWS/stream) from February to November 2025. We tested the same months of 2026. These are next-hour forecasts at every whole hour, a different workload from the [daily issuance in K08](external-results.md). For wind use the newest accessible observation. For solar use the newest matching hour of day. Forecasts use at most 28 days of history. Three series share a request. The clock assumes one query 60 seconds before its scheduled hour and one second for delivery. Those are simulated queries against provider timestamps. The client did not poll this archive hourly in 2025–2026.

Minimize mean absolute error across scorable hours and sources plus a penalty multiplied by scheduled calls per hour. Missing targets are excluded equally and the call rate includes the whole schedule. With a single unit of account, a possible penalty is the incremental price of a request divided by the cost of one unit of mean absolute error for one hour. This linear assumption needs validation for each use case. The declared penalty of **100** is illustrative. It is neither a tariff nor a measured business loss.

| Polling interval | Calls per 24 hours | 2025 MAE | 2026 MAE | 2026 loss including penalty |
|---|---:|---:|---:|---:|
| 1 hour | 24 | 617.27 | 711.48 | 811.48 |
| 2 hours | 12 | 674.62 | 766.10 | 816.10 |
| 4 hours | 6 | 778.55 | 871.03 | 896.03 |
| 6 hours | 4 | 866.28 | 965.78 | 982.44 |
| 12 hours | 2 | 1092.40 | 1179.11 | 1187.44 |
| 24 hours | 1 | 1343.40 | 1439.20 | 1443.36 |

The earlier choice was hourly. It also minimized later aggregate loss, with a margin of just 4.62 over two hours. The hypothesis of a stable **interior** policy failed. The selected schedule was itself the high-frequency boundary. Hourly won in February–April and September–October. Two hours won in May–August and November. Forecast errors can change with weather, missing data and publication patterns. This is insufficient evidence to hard-code a seasonal rule.

| Transition to a slower schedule | Break-even penalty in 2025 | Break-even penalty in 2026 |
|---|---:|---:|
| Hourly to every two hours | 114.70 | 109.25 |
| Two to four hours | 415.73 | 419.69 |
| Four to six hours | 1052.69 | 1137.03 |
| Six to twelve hours | 2713.48 | 2559.96 |
| Twelve to twenty-four hours | 6023.94 | 6242.14 |

The planner computes these intersections for all candidate plans, including the possibility of dominated schedules. Only earlier data enter the choice. The later column is for diagnosis. For example, at a penalty of 200, a two-hour interval wins in both years and halves the scheduled call count compared with hourly. Raw 2026 MAE then increases by 54.62. This is a sensitivity example after scoring.

### Data quality and timing

- We scored 7,259/7,272 hours in 2025 and 6,615/7,272 in 2026. May 2026 had 557/744 hours, June 366/720 and November 637/720. Selection bias from missing periods is possible.
- The January–November 2026 archive had 4,281 publications preceding interval end in March and April. Each affected source-period had a later eligible release. The importer originally stopped on the early records. The [amendment](K12-K13-design.md#k12-data-amendment-before-scoring) excludes these rows in the holdout converter. Estimates and metered values cannot be distinguished reliably here. We retained 45,318 first post-end releases and skipped 15 subsequent versions. Excluding March and April targets still favored hourly at the declared penalty, 806.01 versus 807.24 for two hours. This sensitivity retains the original history.
- Adding five minutes to every publication time increased hourly MAE from 711.48 to 762.21. Hourly still edged out two hours on penalized loss, 862.21 versus 864.73. The extra delay is a stress scenario.
- A real example illustrates clock uncertainty. The [previous observation](external-results.md#live-observation-on-23-december-2026) and follow-ups through 14:02:53 UTC on 23 December 2026 did not contain the new half-hour entry. A later request at 15:24:41 UTC returned records for 11:30–12:00 with publication time 14:00:14 UTC. The historical stamp alone would imply availability in an earlier query that did not return the record. We cannot identify the first visibility time or the cause. Client clocks were not independently calibrated.

## K13 · Does a source stay critical?

We kept all K04 selectors unchanged. A recurring source appeared in the current and two preceding training lists. A hit means membership in the later top list. The comparison starts at the third fold. The 2020 extension uses the two preceding 2019 lists for context. The first four datasets were previously inspected. The last row covers three new chronological periods in an existing panel.

| Dataset | Recurring hits | Other selected hits | Recurring mean R | Other mean R |
|---|---:|---:|---:|---:|
| ECL | 16/20 | 10/20 | 0.24635 | 0.22935 |
| ETTh2 | 1/1 | 2/3 | 0.16681 | 0.12043 |
| WTH | 4/6 | 4/6 | 0.18457 | 0.18014 |
| European demand through 2019 | 10/18 | 18/42 | 0.23592 | 0.22719 |
| European demand in 2020 | 6/7 | 5/8 | 0.24769 | 0.23592 |

Recurrence was associated with higher hit rates in four comparisons and tied on weather. The criterion requiring an advantage in all five failed. The ETTh2 count of one and the three new test periods warrant particular caution. Slots share time periods and channels. The selector and probability of recurrence depend on budget and channel count.

On the 2020 extension, the unchanged relative selector exceeded both simple references in all three periods. Margins were 0.01827, 0.01000 and 0.01060. Only 2,054/2,160 test hours in the first period and 2,054/2,160 training hours in the second remained after requiring complete targets and lags for all 14 countries. All other windows were complete. Three periods cannot establish the ten-period K04 rule.

## K14 · Seven-day failures inside positive periods

Few full periods met the K13 stress criterion. This prompted an **exploratory** seven-day breakdown with the same source lists. A stress slot has a weekly daily-predictor MAE more than 25% above the source's training MAE. Stress labels use later outcomes and cannot guide the original decision. We score 12 full weeks per 90-day test, omitting the last six days. The table counts source-weeks, except the last column which counts source-periods.

| Panel | Recurring hits | Other hits | Positive weeks | Negative weeks | Positive periods with a negative week |
|---|---:|---:|---:|---:|---:|
| ECL | 118/240 | 70/240 | 466/480 | 2 | 2/39 |
| ETTh2 | 9/12 | 9/36 | 45/48 | 3 | 2/4 |
| WTH | 37/72 | 32/72 | 137/144 | 7 | 6/12 |
| OPSD through 2019 | 117/216 | 217/504 | 717/720 | 3 | 2/60 |
| OPSD 2020 | 45/84 | 38/96 | 180/180 | 0 | 0/15 |

The recurring group had a higher weekly hit rate in each panel. This is a hypothesis for future testing because the shorter window followed inspection of K13. It does not overturn K13. In ECL, 12 weeks had zero gain. Across the 2020 slots, timely access helped in every scored week but only 83/180 selections stayed in the weekly top five.

On OPSD through 2019, top-list membership fell from 323/651 other weekly slots to 11/69 stress slots. In 2020 it was 77/162 versus 6/18. ECL showed 177/422 versus 11/58. ETTh2 went in the opposite direction, 12/39 versus 6/9. The stress measure shares a loss term with R, so part of the association may be mechanical. These are diagnostic counts with no causal or universal interpretation.

**Project decision.** Show recurrence, negative weeks, hit rates and timing sensitivity separately. Keep automatic source replacement disabled. Establish actual per-call and error costs before using a polling choice in production.

## Reproduction

Use the [0.4 preparation steps](external-results.md#reproduction) for 2025 and the original four panels. Use empty download and preparation folders for the additional archive. Earlier research used Python 3.14.2, NumPy 2.4.1 and pandas 2.3.3. The verifier checks the prepared inputs, fold summaries and later results. Provider archives may change.

```sh
python fetch_agws.py reports/archive26 --holdout
python agws.py reports/archive26 --holdout --output reports/agws26
python tkx.py --optimize reports/agws/hourly.csv reports/agws26/hourly.csv --daily-source Solar
python reliability_check.py time_series_60min_singleindex.csv
python verify_study.py ECL.csv ETTh2.csv reports/k07/OPSD.csv reports/k07/WTH.csv --forecast reports/agws/hourly.csv reports/agws26/hourly.csv --opsd time_series_60min_singleindex.csv
```
