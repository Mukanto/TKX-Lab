# Weekly reliability on three new panels

23 December 2026 · [Frozen protocol](https://github.com/Mukanto/TKX-Lab/blob/5756936/docs/K16-K17-design.md) · [Exploratory cost analysis](K18-design.md) · [Numerical reference](weekly-reference.json)

**The weekly advantage did not replicate across all three panels.** Repeated selections were less likely to stay on top in Australian demand, more likely in Beijing and inconclusive in Melbourne. The stricter abstention screen passed its checks only in Melbourne, where the usable history was short. Both comparisons remain diagnostics. The application does not change which feeds are collected.

## K16 · Do repeated selections stay near the top?

The earlier [K14 result](policy-results.md#k14--seven-day-failures-inside-positive-periods) prompted this test. The K16 and K17 design was pushed before archive acquisition. The public commit records the sequence of work. It is not an independently administered registration.

We compare yesterday's reading to a two-day-old reading for the same hour under simulated delay. A channel's R is the reduction in mean absolute error divided by the sum of both errors. Two zero errors produce zero. We selected the top k on 90 days of history and kept that list through 12 full test weeks after a four-day gap. A **hit** means the selected source also ranked in the top k in that particular week. A **gain** means R was positive even if another source ranked higher.

A recurring source appeared on both preceding training lists. The comparison group consists of the other currently selected sources. A source-week is one selected source in one eligible week. It is not an independent experimental replicate.

| Panel | k / sources | Recurring hits | Other hits | Gap, percentage points | Gap after omitting any one period | Verdict |
|---|---:|---:|---:|---:|---:|---|
| Australian demand | 1/5 | 5/36 (13.9%) | 145/564 (25.7%) | −11.8 | −13.2 to −9.0 | Contradicted |
| Melbourne pedestrians | 5/35 | 159/208 (76.4%) | 7/22 (31.8%) | +44.6 | +23.8 to +60.7 | Inconclusive |
| Beijing PM2.5 | 5/12 | 51/110 (46.4%) | 94/240 (39.2%) | +7.2 | +0.8 to +11.9 | Supported on this panel |

The rule required at least three distinct scored periods per group and a positive difference on each panel. The recurring and other groups came from 3 and 47 periods for Australia, 4 and 2 for Melbourne, and 8 and 9 for Beijing. Australia just reaches the support floor. With k = 1 the two groups necessarily come from different periods there. A period effect could explain part of the difference. Leave-one-period-out ranges describe sensitivity, not confidence intervals. Do not infer causal effects of repetition or pool the datasets.

| Panel | Recurring mean R | Other mean R | Recurring positive / negative | Other positive / negative |
|---|---:|---:|---:|---:|
| Australia | 0.2083 | 0.2184 | 36 / 0 | 561 / 3 |
| Melbourne | 0.2655 | 0.2039 | 208 / 0 | 22 / 0 |
| Beijing | 0.1234 | 0.1166 | 98 / 12 | 216 / 24 |

No selected source-week had an exactly zero score. In Australia 597 of 600 selected slots had positive value, yet only 150 were weekly winners. In Beijing the recurring group had a higher hit rate but also a slightly higher rate of nonpositive gain. A rank comparison and a decision to pay for access require different evidence.

## K17 · When does the strict screen help?

The rule uses only training information. Keep a source if it recurs, has positive training R and also has positive R and a top-k rank in each 45-day half. Require at least 540 usable hours in each half. Rejecting a pick leaves its slot empty. The rejected picks remain in the evaluation to measure missed opportunities.

| Panel | Kept slots | Scored periods with kept picks | Rank miss rate, all → kept | Nonpositive rate, all → kept | Hits withheld | Positive gains withheld |
|---|---:|---:|---:|---:|---:|---:|
| Australia | 12/600 (2.0%) | 1 | 75.0% → 83.3% | 0.5% → 0% | 148 | 585 |
| Melbourne | 186/230 (80.9%) | 4 | 27.8% → 18.8% | 0% → 0% | 15 | 44 |
| Beijing | 8/350 (2.3%) | 1 | 58.6% → 75.0% | 10.3% → 25.0% | 143 | 308 |

The screen missed the coverage, period count and five-point improvement requirements in both Australia and Beijing. In Beijing it also increased the nonpositive rate. A rule that rarely speaks can appear safe because of few trials. The report shows counts and does not turn an empty group into a zero error rate. No thresholds were relaxed after scoring.

## K18 · What is the cost of saying nothing?

This [exploratory replay](K18-design.md) followed K16–K17 on the same data. Define a wrong suggestion as either a weekly rank miss or a nonpositive gain. Assign one loss unit to an error, zero to a correct suggestion and 0.25 to withholding. This is an example, with no assumed business price. Compare keeping all, keeping recurring picks, applying the strict screen and withholding all.

At each test start use only the last three consecutive periods with at least six usable weeks **each**. Never skip backward over a sparse period. The last six days of each previous period were left out of weekly scoring, leaving time for the simulated delay before the next selection cutoff. Prefer fewer suggestions on a loss tie. Score controls on identical decisions. When history is insufficient, the replay makes no decision and reports the exclusion.

| Panel | Paired periods / scored | Paired slots | Rank loss, replay / issue all / withhold all | Benefit loss, replay / issue all / withhold all |
|---|---:|---:|---:|---:|
| Australia | 47/50 | 564 | 0.250 / 0.750 / 0.250 | 0.005 / 0.005 / 0.250 |
| Melbourne | 1/4 | 50 | 0.200 / 0.320 / 0.250 | 0 / 0 / 0.250 |
| Beijing | 6/9 | 245 | 0.250 / 0.608 / 0.250 | 0.098 / 0.098 / 0.250 |

In Australia and Beijing the replay withheld every rank claim and issued every benefit suggestion. It tied a simple constant policy for each goal. Melbourne's apparent rank improvement rests on one period. There is no evidence here to automate policy switching.

The interactive report lets readers change the loss definition and abstention cost. The hindsight view uses all periods to show where the preferred policy changes. For example, withholding all rank claims in Australia minimizes historical loss up to a cost of 0.75, while keeping every benefit suggestion minimizes it above about 0.0053. Choosing a cost after inspecting results is sensitivity analysis. It provides no fresh validation. The binary benefit objective ignores the magnitude of the gain and cannot price an intervention.

## Coverage and data limitations

| Archive | Nominal hours | Candidate periods | Sparse training | Waiting for two lists | Screened periods | Scored weeks / possible after screening |
|---|---:|---:|---:|---:|---:|---:|
| Australian demand | 115,368 | 52 | 0 | 2 | 50 | 600/600 |
| Melbourne | 43,824 | 18 | 11 | 2 | 5 | 46/60 |
| Beijing | 35,064 | 14 | 1 | 4 | 9 | 70/108 |

All channels must be observed at the target and both daily lags. Training requires 1,080 common hours and each week at least 84. No imputation. Gaps can distort the population represented by surviving weeks. A failed training period resets recurrence. Six trailing days per test do not enter weekly scoring. These tests use nominal archive clocks and hypothetical access times. No original client receipts are available for these datasets.

- [Australian Electricity Demand Dataset](https://zenodo.org/records/4659727), Godahewa and colleagues. We averaged consecutive pairs of half-hour values on the common nominal time span. Different archive series lengths were truncated to that intersection. We preserved state labels as provided.
- [Melbourne Pedestrian Counts Dataset](https://zenodo.org/records/4656626), Godahewa and colleagues, based on City of Melbourne counts. We used January 2015 coverage to select 35 sensors. The TSF gives a start and sequential values, with different implied ends and no per-observation clock. We floor the one-second offset in starts. The archive cannot establish exact alignment, outages or gap compression. Of 1,533,840 nominal cells in 2015–2019, 128,863 were absent. One sensor ending early can break eligibility for the entire panel. Only four periods starting between January and October 2016 supplied scored weeks. Generalization beyond those periods is especially uncertain.
- [Beijing Multi-Site Air Quality](https://archive.ics.uci.edu/dataset/501/beijing+multi+site+air+quality+data), UCI, Zhang and colleagues. We used PM2.5 only at 12 sites from March 2013 through February 2017. There were 8,739 missing cells out of 420,768. Measurements are used only for a time-series benchmark.

## Reproduction

Download the original ZIP files from the linked publishers. The archive readers check the [pinned SHA-256 values](weekly-reference.json) and read only those files in memory. The official Beijing ZIP contains another ZIP. Use the outer download. The raw archives are excluded from this repository.

```sh
python tkx.py --weekly australian_electricity_demand_dataset.zip pedestrian_counts_dataset.zip "beijing+multi+site+air+quality+data.zip"
python verify_weekly.py australian_electricity_demand_dataset.zip pedestrian_counts_dataset.zip "beijing+multi+site+air+quality+data.zip"
```

Open `reports/Weekly.html` and switch panels. `reports/Weekly.json` retains training labels, reasons, weekly records and the original 0.25 replay. The verifier uses the same readers, then independently recomputes the calendar, ranks, coverage, shortlists and scores using pandas. It checks every eligible slot and compares the published summaries. The original run used Python 3.14.2, NumPy 2.4.1 and pandas 2.3.3.
