# K12–K13 · Forecast cost and source reliability

23 December 2026. Choices below precede new scoring. K08 examined 2025 AGWS, K07 used 2016–2019 OPSD. We checked missingness and coverage of 2020 OPSD. Individual recent AGWS responses have been inspected for transport timing. No February–November 2026 AGWS outcomes have been scored. There is no independent registration.

## K12 · How often is it worth refreshing a shared feed?

Use [Elexon AGWS](https://bmrs.elexon.co.uk/api-documentation/endpoint/datasets/AGWS/stream). Convert first releases as in K08. Use intervals starting in January–November of each year and include publications through 3 December. Compare February–November hourly targets by UTC end time, with January as history. Only score complete targets with forecasts for all plans. Restrict training labels to those published before 1 December 2025. Freeze the whole policy on 2025. Test on 2026, separately by calendar month as well as overall.

Issue at each whole hour for the next hour. For wind persist the most recent accessible hourly value. For solar use the latest available matching hour of day. Limit history to 28 days. These are transparent baselines for studying access. Do not tune forecast models. Simulate one shared query every 1, 2, 4, 6, 12 or 24 hours, aligned to UTC midnight, launched 60 seconds early. Assume a one-second delivery, motivated by the local K08 response timings, and complete backfill of published history. Also test the chosen interval with an extra five minutes of visibility lag, prompted by the K09 missed release. Do not treat archive publication as historical client receipt.

For each hour, average absolute error across types. Minimize mean error plus the price per request times scheduled requests per hour. Include every scheduled request, even on unscored hours. Use an illustrative penalty of 100 aggregate error units per request and report the full price frontier. Prefer the cheapest tied option. Compare the frozen plan with hourly and daily schedules and a hindsight optimum. No currency valuation or assumed bill. Require lower overall penalized loss than both extremes and strict wins over both in at least eight of ten test months to call the interior plan stable. A boundary solution or missed condition leaves this claim unsupported.

## K13 · Does repeated selection predict future reliability?

Use K04 scores, budget, gap and fixed folds on the four earlier panels. Tag a selected source as recurring if selected in both previous training lists. No test scores enter the tag. Compare recurring versus other selected slots from fold three onward. A hit means later top-k membership. Also report positive R, mean R and worst R. Separately inspect slots for which the test mean absolute 24-hour change exceeds 1.25 times the training value. This retrospective stress label cannot guide selection. Empty groups have no estimate.

New holdout uses the same 14 OPSD countries. Extend the existing 14 folds with three consecutive 90-day tests starting 1 January 2020 at 00:00 UTC. Retain the 90-day selection and four-day gap. When one source lacks the target or a required lag, remove that hour for every source, separately in training and testing. Publish coverage. Never fill a gap from a later observation. Assess recurrence as a diagnostic only. Require both groups to be observed and recurring hit rates to exceed the other group's across all four earlier datasets and in the new period before making a general claim. There are few independent periods and no causal interpretation.

## Context

[Update or Wait](https://arxiv.org/abs/1601.02284) motivates measuring information age separately from request frequency in [K11](K11-design.md). [Giacomini and White](https://doi.org/10.1111/j.1468-0262.2006.00718.x) motivate checking predictive performance under changing conditions. Our conditional tables are descriptive. We do not implement their formal test or claim a new general optimization method.

## K12 data amendment before scoring

The strict importer rejected 4,281 early publications in March and April 2026. Every affected type and interval also has a post-end value. AGWS includes estimates. Their exact semantics are unresolved. Record the excluded count and retain only first publications at or after interval end. Do not change the generic timestamp validator or the chosen training sample. Repeat the summary without those two target months and leave the original rule unchanged. Report both. Missing intervals vary substantially by month, so show time coverage and flag months with less than 90% coverage. Never turn a missing target into a zero.
