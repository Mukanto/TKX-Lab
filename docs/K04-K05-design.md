# K04 and K05 · Source value across units and across targets

Frozen before computing the new ECL and ETTh2 outcomes, 23 December 2026. These datasets and K02 results have already been inspected. The study is a retrospective, time-ordered evaluation. A commit establishes the order of work, not independent registration.

## Shared design

Reuse K02 windows. Score the next 24 hourly values at 23:00 UTC. Use the last 90 full days for selection, leave four full days for label arrival and setup, then score 90 days. Repeat backwards in non-overlapping test blocks after reserving 28 days of history. Test data can become history in later folds. No cross-fold tuning. Selection, scaling, matching and parameters are frozen per fold. Primary panel: ECL, 321 series, 10 folds, five expedited channels. Secondary check: ETTh2, seven heterogeneous series, one expedited channel. Use one channel for any panel below 10, otherwise five. No missing or revised observations in these experiments. Assume measurements are available at their timestamp plus either 24 hours or zero hours for expedited sources. Simulated access times cannot establish operational value.

## K04 · Scale-independent direct value

At target hour t, the delayed daily predictor is x(t−48) and its timely alternative x(t−24). For each channel compute R = (L_delayed − L_timely) / (L_delayed + L_timely), with L the period MAE. Assign zero for two zero losses and count such cases. No offset in original units. R lies in [−1, 1]. Independent positive unit changes or constant offsets leave it unchanged in exact arithmetic. R is symmetric and **not** a percent error reduction. The comparison between small and large channels deliberately gives each equal weight. Select the top k training R values with column order as a tie break, even if some are non-positive. Round ranking scores to 12 decimal places to limit numerical tie jitter.

Evaluate the mean future R of that fixed list against (1) the top k raw training MAE savings used in K02, (2) the top k training mean absolute levels. Report the uniform random expectation and oracle top k as references. Report overlap with future top k. The primary contrast per fold is selected score minus the better of the two baseline scores **in that fold**. This envelope is a conservative diagnostic, not a deployable selector. A positive contrast need not imply positive absolute benefit.

## K05 · Incremental predictive value across channels

Keep the K04 list, without reselecting for peer value. Only the remaining targets count. For each target, choose one peer from the expedited list by maximum absolute training correlation between 24-hour peer changes ending at t−24 and the target's own-history ridge residual at t. Break ties by column order. A zero-variance match gets zero correlation. No test outcomes in matching.

Fit separate linear ridge models per target on all selection hours, standardizing each predictor by its training mean and population standard deviation (constant input maps to zero). Intercept unpenalized. Mean squared training loss plus 0.01 times sum of squared coefficients. Evaluate MAE.

1. Own history A uses target lags 48, 72, 168 and 336 hours plus sine/cosine of hour of day and hour of week.
2. Stale peer B adds the selected peer at lags 48, 72 and 168.
3. Timely peer C adds its value at lag 24 to B. All three arms have the same targets, timestamps and training period.

Average R(B,C) equally across targets within each fold. Also report R(A,C) to check the entire peer pipeline against the own-only forecast. Use the smaller of the two means as the fold contrast. This tests the extra information from a specific observed peer in this model. It cannot identify causal links, conditional independence, the globally best source set, or a fault. Report pairing counts and held-out gains. Individual edges are exploratory. No post-hoc pruning or deployment based on test outcomes.

## Evidence rule and controls

Each primary ECL claim requires at least 10 folds, strictly positive contrast in at least 90% of folds, and mean contrast of at least 0.01 for K04 or 0.005 for K05. Also require mean selected R > 0 for K04. These are declared engineering thresholds, not formal tests of statistical significance. Report means, fold contrasts, signs and exceptions. Do not pool sites or treat hours as independent repetitions. Secondary ETTh2 results are descriptive. No superiority claim if a gate fails. No automatic intervention even if it passes.

Before reading K04/K05 outcomes check the evidence rule using synthetic worlds and negative controls, using Truth_Gate as an optional check of rule behavior. Include tests for positive rescaling, future mutation, issue-time availability, a known predictive peer, constant channels and an irrelevant peer. A failing or inconclusive check must remain visible. No changes to Truth_Gate itself.

## Prior work

- [Hyndman and Koehler, Another look at measures of forecast accuracy](https://robjhyndman.com/publications/another-look-at-measures-of-forecast-accuracy/) motivates comparisons across units. We compare paired losses within each channel with a bounded contrast, not MASE.
- [The Capacity and Robustness Trade-off](https://arxiv.org/abs/2304.05206) studies channel-independent prediction. It motivates the own-history control.
- [Rethinking Cross-Channel Importance in Time-Series Forecasting](https://arxiv.org/abs/2609.32187), a preprint, distinguishes statistical relation, usefulness and use by a forecaster. We separate selection by direct value from measuring cross-target utility.
- [Cross-regional load forecasting with partial lag correlation and predictive tests](https://link.springer.com/article/10.1186/s42162-026-00689-8) provides a precedent for evaluating incremental lagged information. Our simpler linear comparison makes no claim of methodological novelty.
