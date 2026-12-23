# External validation and the cost of timely data

23 December 2026 · [K07–K08 design](K07-K08-design.md) · [Deadline sensitivity](K09-design.md) · [Fixed-list comparison](K10-design.md) · [Earlier studies](findings.md)

## K07 · The original advantage did not generalize across both panels

We used the unchanged 0.3.0 scoring logic on two additional panels. Each contains 35,064 hourly observations per channel and supplies 14 non-overlapping tests of 90 days. These are separate datasets from ECL and ETTh2. Their time windows are dependent and they are not random samples of the world's sites. The simulated delay remains 24 hours. The weather panel comes from a local archive with unverified station identity and clock conventions. It supplies a cross-domain check only.

R divides the decrease in mean absolute error by the sum of the two errors. Within each fold, compare selected R against the better of the rankings by past raw savings and past absolute level. The direct rule requires ten or more folds, at least 90% wins, a mean margin of at least 0.01 and positive average selected R.

| Panel | Budget | Selected R | Raw ranking R | Level ranking R | Mean margin | Wins / ties / losses | Top-list hits | Rule |
|---|---:|---:|---:|---:|---:|---:|---:|---|
| European demand (OPSD) | 5/14 | 0.231191 | 0.225783 | 0.225174 | 0.004952 | 11 / 0 / 3 | 33/70 | Missed |
| Weather (WTH) | 1/7 | 0.186672 | 0.096765 | 0.096765 | 0.089907 | 14 / 0 / 0 | 10/14 | Met |

On OPSD, Denmark appeared 12 times and Italy 11 times. The raw savings rule saved 502.43 fleet MAE units versus 312.99 using relative gain. The relative list missed both consistency and magnitude criteria. WTH repeatedly selected station pressure (12/14). The two raw controls use incompatible units on WTH and yielded identical mean R. This is a weak baseline for a general conclusion. The fixed-list comparison below tests whether repeated selection adds value.

### Cross-target value

Each remaining target chooses one timely source on training data. Both the smaller pool and exploratory unrestricted pool must beat delayed-peer and own-history controls. The margin is the mean of the smaller comparison per period. The threshold is 0.005 and 13/14 positive periods are needed. Each loss count includes every non-winning fold here because no folds tied.

| Panel and scope | Mean distinct sources used | vs delayed peer | vs own history | Margin | Wins / losses |
|---|---:|---:|---:|---:|---:|
| OPSD shortlist | 2.93 | 0.013834 | 0.008853 | 0.005696 | 11 / 3 |
| OPSD unrestricted | 4.93 | 0.018498 | 0.000052 | 0.000052 | 10 / 4 |
| WTH shortlist | 1.00 | 0.016263 | 0.028423 | 0.009590 | 9 / 5 |
| WTH unrestricted | 3.50 | 0.037338 | 0.027707 | 0.016750 | 11 / 3 |

None met the consistency rule. Some average gains are positive. Automatic cross-source intervention remains unsupported. Similar physical signals may share measurement processes and weather variables can be derived from one another.

## K10 · Is reranking worth the effort?

This exploratory control was added after seeing K07 results. The fixed list uses only the first training period. Compare later periods against rolling selection, keeping the budget unchanged. Each member added since the preceding list counts once, including reactivation. Break-even divides the total change in summed R by the number of activations. It assumes additive, equal slot value. All figures are score units. Actual integration effort and monetary value are unknown.

| Panel | Rolling wins / ties / losses | Mean advantage | Activations | Break-even per activation |
|---|---:|---:|---:|---:|
| ECL | 9 / 0 / 0 | +0.037657 | 17 | +0.099681 |
| ETTh2 | 0 / 4 / 1 | −0.019252 | 2 | −0.048130 |
| OPSD | 8 / 0 / 5 | +0.000748 | 33 | +0.001473 |
| WTH | 0 / 11 / 2 | −0.005337 | 4 | −0.017346 |

Only ECL shows a consistent benefit from changing the list. WTH's successful relative ranking test does not imply that refreshing the list helped. A single first list is itself sensitive to the initial season. Keep both controls visible. Do not price a switch or automate it without local costs.

## K08 · Actual provider publication times

We retrieved [Elexon AGWS](https://bmrs.elexon.co.uk/api-documentation/endpoint/datasets/AGWS/stream) for half-hour periods starting in 2025 UTC, allowing publication through 3 January 2026 at 00:00 UTC. The stream covers actual or estimated British solar, onshore and offshore wind generation. The provider's [publication-time API](https://developer.data.elexon.co.uk/) gives a historical publication clock. The client may receive a response later.

We measured delay from the end of the [30-minute interval](https://www.elexon.co.uk/bsc/glossary/settlement-period-duration/). Of 52,560 possible source-period cells, 52,512 had a release. We ignored 15 later versions and found 48 missing cells across 16 half hours. No negative delays or simultaneous conflicting values occurred. The common publication of different types means the cells are dependent.

- Median delay was **118 minutes 22 seconds**, the 95th percentile 118 minutes 23 seconds and the 99th percentile 118 minutes 25 seconds.
- Twelve cells exceeded one day. The largest delay was 113,440 minutes 23 seconds, almost 79 days, for a period ending 8 February 2025 at 16:00 UTC. An archival timestamp alone cannot identify the cause. Missing intervals and the finite retrieval horizon can bias this distribution.
- Each hourly value requires two half hours. We averaged the first release of each half hour and used the later of their first publications. There were 42 missing hourly cells. We excluded 10 October and 26 December for incomplete targets and kept 88 of the last 90 UTC days, 6,336 targets. Previous incomplete hours were skipped when finding historical matches.

| Availability at the daily 23:00 UTC forecast | Solar MAE | Offshore wind MAE | Onshore wind MAE | Mean over types | Changed inputs vs recorded |
|---|---:|---:|---:|---:|---:|
| Hypothetical immediate | 427.37 | 2718.08 | 2267.83 | 1804.43 | 339 |
| Recorded publication | 427.38 | 2721.39 | 2274.17 | 1807.65 | 0 |
| Hypothetical 24 hours | 475.18 | 3093.41 | 2592.16 | 2053.59 | 5,991 |

The 24-hour scenario overstates the observed penalty in this example. The mean difference from immediate access was 3.22 with publication timing versus 249.16 with fixed delay. The forecast uses the newest available matching hour in 28 days and scores first releases. The experiment does not measure errors against final metered truth. It gives no direct evidence for the same delay distribution elsewhere.

## K09 · Requests, costs and deadline sensitivity

The historical download used 14 successful requests, 15,084,975 response-body bytes and a median request duration of 0.684 seconds on one machine. Those timings describe archive retrieval. No paid subscription was used. [Elexon's BMRS terms, section 1.6](https://www.elexon.co.uk/bsc/data/balancing-mechanism-reporting-agent/copyright-licence-use-bmrs-api/) describe free access for market participants, and [IRIS](https://www.elexon.co.uk/bsc/data/kinnect-insights-solution/) offers free push delivery. Client operations, storage, retries and delivery guarantees are separate. For comparison, [Open-Meteo](https://open-meteo.com/en/pricing) describes a non-commercial free tier with quotas, variable call weights and commercial subscriptions. It was not the source of WTH. Price and usage rules must be checked per service.

One AGWS request covers all three channels. Polling the full shared feed every 5, 15 or 60 minutes would take **8,640, 2,880 or 720 requests per 30 days**. These are schedule calculations. They assume sufficient query range, reliable responses, no pagination or retries, and the same price per request. Hourly polling would use one twelfth as many requests as polling every five minutes. This cannot be interpreted as a monetary saving on a free API.

| Assumption | Changed inputs vs recorded | Mean MAE for all three polling schedules |
|---|---:|---:|
| On the grid, zero transport | 0 | 1807.65 |
| On the grid, one second of transport | 264 | 1811.82 |
| One minute early, one second of transport | 0 | 1807.65 |

All ideal schedules include the issue time, so their equality follows from the grid. A response even one second late can miss that deadline. Starting early worked on these dates. It could miss newer data at other sites. Evaluate polling phase and actual receipt times before increasing frequency. These results apply to a single daily forecast, with no test of intraday decisions.

### Live observation on 23 December 2026

The bounded K09 observation **did not detect a new publication**. We issued 14 queries five seconds apart from 13:59:55 through 14:01:00 UTC, inclusive. Every response contained three rows with the latest publication at 13:30:13 UTC. The last response completed at 14:01:00.501 UTC on the client. The query window included publications since 13:25 UTC. No estimate of the new release's initial delivery time can be obtained from this minute. This does not establish an outage.

Three separate exploratory six-hour queries sent at 14:01:07, 14:02:00 and 14:02:53 UTC also returned the same latest publication. The final response completed at 14:02:53.930. We did not observe a transition. Later publication, API visibility and ingestion lag cannot be distinguished by these queries.

An earlier six-hour sample requested at 13:48:17.942 UTC completed at 13:48:18.689. Its latest publication was 13:30:13. This measures receipt of a historical response. Elapsed HTTP time, age of the newest data and delay from the end of generation are three different quantities. The client clock was not independently calibrated.

## Reproduction

Open Power System Data. 2020. [Data Package Time series, version 2020-10-06](https://doi.org/10.25832/time_series/2020-10-06). Primary sources are listed by OPSD. We used the [hourly CSV](https://data.open-power-system-data.org/time_series/2020-10-06/time_series_60min_singleindex.csv) with ENTSO-E Transparency demand, complete national columns only. We shifted interval starts forward one hour. The raw SHA-256 was `6a7f2bc571314cbf9c321cc03437691cd4be95c3a6f075e60ff99e8035c704c8`. WTH.csv came from an existing local archive, SHA-256 `153fead3ea2a83dc5c4127d3994af6b167322f6f5e292c99491f43a2caf14cd4`. Raw data are excluded.

Use empty preparation directories to preserve original responses. Only the optional downloader contacts the public API. It stores response bodies and local timings. The client observation mode waits for the next half hour and makes at most 14 requests. A later download may differ from the archived version. The verifier requires the same prepared input bytes and checks [fold summaries](reference.json), [switching results and the hourly replay](access-reference.json). Transport observations cannot be reproduced exactly.

```sh
python external.py OPSD time_series_60min_singleindex.csv
python external.py WTH WTH.csv
python tkx.py --sources --data reports/k07/OPSD.csv --output reports/OPSD
python tkx.py --sources --data reports/k07/WTH.csv --output reports/WTH
python fetch_agws.py reports/archive
python agws.py reports/archive
python tkx.py --arrivals reports/agws/hourly.csv --output reports/agws
python verify_study.py reports/k07/OPSD.csv reports/k07/WTH.csv reports/agws/hourly.csv
python fetch_agws.py reports/observation --observe
```
