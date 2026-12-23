# K16 and K17 · New-panel weekly reliability and abstention

23 December 2026. Recorded before downloading or scoring the three new archives. K14 is discovery only. This Git history fixes the plan and is not a third-party registration. Do not replace a failed or inconclusive dataset.

## Panels

- [Australian electricity demand](https://zenodo.org/records/4659727), five state series, full common coverage. Average pairs of consecutive half hours, discarding incomplete pairs.
- [Melbourne pedestrian counts](https://zenodo.org/records/4656626), 2015-01-01 through 2019-12-31. Retain sensors with at least 90% observed hourly values in January 2015. No later outcomes determine membership. Include real zeros.
- [Beijing air quality](https://archive.ics.uci.edu/dataset/501/beijing+multi+site+air+quality+data), PM2.5 at all 12 stations from March 2013 through February 2017.

Use the supplied hourly sequences and nominal local clocks without inferring real arrival times. Treat archive order as the tie order for Monash and sort Beijing station names. Record calendar and missingness limitations before interpreting results. Never impute. Keep only hours with observations for every channel at t, t−24 and t−48. A training window needs at least half of 2,160 hours, a week at least 84 hours. A failed training window breaks recurrence history. Publish attrition.

## K16 · Does recurrence predict a later weekly hit?

Replicate K14. Anchor disjoint 90-day tests at the last full day, reserve 28 days of history, train for 90 days and leave a four-day gap. A simulated delay of 24 hours turns a t−24 daily prediction into t−48. Rank each channel by R = (delayed MAE − timely MAE) / (delayed MAE + timely MAE). A double zero scores zero. Use 12-decimal ranks and stable column order. Select five channels, or one below ten channels. Freeze the list and score twelve consecutive full weeks from the first test day. Ignore the final six days.

Recurring means selected on both preceding training lists as well as the current one. Both prior lists must exist for any comparison. Within the current picks, compare the proportion of later weekly top-k hits for recurring versus other picks. Report counts, difference in percentage points, positive and negative R and mean R. Never pool datasets. The directional hypothesis requires a strictly positive hit-rate difference in **all three** panels, with at least three separate eligible test periods per group per panel. Inadequate support is inconclusive. A supported nonpositive difference contradicts the general claim. Also show the range after dropping each test period in turn. Shared weeks and channels are dependent. No significance claim.

## K17 · Can the system identify weak suggestions before testing?

A separate decision rule acts on each **selected** channel. Allow it only if it recurs, its training R is positive, and it has strictly positive R and a top-k rank in both consecutive 45-day training halves. Each half needs 540 usable hours. Insufficient history or coverage means abstain. No replacement picks. This is a screening rule for **rank reliability**. It cannot certify value, safety or return on investment.

For the same eligible weeks as K16, report coverage, miss rate and nonpositive-gain rate for all, recurrence only, accepted and withheld. Count discarded positive gains and top-list hits. The screen qualifies for general use only if, in each panel, it retains at least 20% of source-weeks across at least three periods, reduces the full-list miss rate by at least 5 percentage points, and does not increase nonpositive-gain rate. Otherwise keep it diagnostic only. Empty groups have unknown risk. No threshold search on these panels.

The coverage and error comparison is motivated by [selective prediction](https://arxiv.org/abs/1901.09192). Our deterministic rule does not use a neural model or provide a statistical risk bound.
