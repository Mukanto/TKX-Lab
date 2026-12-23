# K14 · Short failures inside a long test

Exploratory follow-up on 23 December 2026. After K13 we saw almost no 90-day conditions above the stress threshold. Keep the K13 source lists, membership labels, predictors and 1.25 multiplier. Do not optimize a new threshold.

Within every K13 test period that has two preceding lists, score sequential non-overlapping seven-day blocks starting at the test boundary. Ignore a trailing partial week. In the 2020 panel keep the K13 common-hour mask inside each block and report usable hours. For each selected slot, count weeks with positive R, strictly negative R, zero R and later top-k membership. Compare weekly R with each source's training-period daily MAE for stress classification using the same daily MAE definition as K13. Stress is the weekly daily-predictor MAE above 1.25 times that training MAE. Calculate stress and remaining slots separately. State how many selected slots with positive full-period R had at least one negative week.

Repeated slots and adjacent weeks are dependent. This is a descriptive diagnostic for local failures, with no new deployment rule.
