# Which sources are worth expediting?

See [external validation, recorded publication times and switching costs](external-results.md) for subsequent checks.

23 December 2026 · Historical replay with simulated delays. We had inspected both datasets previously. All rankings use earlier data only. Each 90-day selection window ends four days before its 90-day test. Test periods do not overlap, though earlier tests can later supply training data. These periods provide limited evidence about other sites or future operation.

## K04 · Relative improvement and raw savings favor different sources

[Design recorded before K04 and K05 scoring](K04-K05-design.md) · [Fold summaries](reference.json)

For each channel compare a daily forecast under 24 hours of delay with a timely one. R is the drop in MAE divided by the sum of both MAEs. Double zeros score zero. R is dimensionless. A score of 0.238 does **not** mean a 23.8% reduction in error.

On ECL, a 321-channel hourly electricity panel, five channels were expedited per test. Each row uses the same budget. Raw savings divide total savings by 321, including unchanged channels.

| Ranking from past data | Mean later R among selected | Fleet MAE saved |
|---|---:|---:|
| Relative gain R | 0.237981 | 2.011 |
| Raw MAE savings | 0.111091 | 22.034 |
| Mean absolute level | 0.100659 | 21.528 |
| Uniform draw, exact expectation | 0.094817 | — |
| Best R in hindsight | 0.258937 | — |

The R list beat the better of the two simple historical rules in **10/10** periods with mean margin **0.126864**. This clears the engineering rule. Of 50 slots, 31 also ranked in the test top five. MT_103 and MT_124 each appeared nine times. MT_313, dominant in raw units, never appeared. Twelve training and thirteen test channel-periods had zero loss for both predictions. Multiplying columns by different factors geometrically spaced from 0.001 to 1,000 preserved the selected lists in all 16 periods across both panels.

**Decision.** Use relative ranking when each channel's proportional improvement matters. For total error in comparable units, the historical raw rule saved much more. Business costs, criticality of individual targets and the price of timely access remain unspecified.

ETTh2 has seven heterogeneous channels and a budget of one. Mean R was 0.135717, versus 0.133708 for raw savings and 0.100154 for level. Four of six comparisons tied, one won and one lost. The 0.002009 mean margin and six periods are both insufficient. Four of six picks matched the future best. Neither arm had double zeros. Mixed units limit the interpretation of raw controls. The ECL advantage has **not** generalized here.

## K05 and K06 · Does a source help other channels?

K05 used the direct shortlist. Each remaining target requested one source based on training residuals. Compare timely source model C against delayed source model B and own-history model A. The margin averages the smaller of the two target-averaged scores **within each period**. The [K06 exploratory control](K06-design.md) followed the K05 failure. It allowed any other source for each of the same targets and relaxed the total budget.

| Panel and pool | Mean distinct sources | Mean R(B,C) | Mean R(A,C) | Mean margin | Wins |
|---|---:|---:|---:|---:|---:|
| ECL shortlist | 5 | −0.002673 | −0.015868 | −0.015960 | 0/10 |
| ECL unrestricted | 95.2 | 0.005571 | −0.003622 | −0.003622 | 1/10 |
| ETTh2 shortlist | 1 | −0.010915 | −0.025153 | −0.030836 | 1/6 |
| ETTh2 unrestricted | 4.33 | 0.035107 | 0.001807 | −0.002276 | 3/6 |

On ECL the wider search raised the margin by 0.012338 but required 63–129 sources. Timely readings helped relative to delayed peers on average. Using only the target's own history and calendar still performed better on average. The ECL shortlist loss is heavily influenced by the first test, yet every other margin is also negative. ETTh2's wider search raised its margin by 0.028560. Neither strategy cleared the rule.

One recurrent ECL match in the wider search was MT_296 → MT_297. It beat both controls in 7 of 9 matches with mean R(B,C) of 0.01310 and R(A,C) of 0.00959. The reverse matched eight times, beat both five times and averaged 0.00592 and −0.00514. These examples were inspected after scoring 3,160 matches per ECL strategy. There is no multiplicity correction or independent replication. They cannot establish causal direction. The negative aggregate result applies to this lag set, matching rule and ridge model. Other predictive relationships remain possible.

**Decision.** Keep matches available for inspection. Do not automatically share sources or reallocate a fleet budget based on them. A stronger test would freeze a small set of candidate pairs and evaluate it against own-history forecasts with original arrival logs at an independent site.

### Margins by test start

ECL uses 316 remaining targets per period. The last column counts distinct sources used by K06.

| Start | K04 | K05 | K06 | Sources |
|---|---:|---:|---:|---:|
| 2012-07-15 | 0.127276 | -0.124767 | -0.002385 | 83 |
| 2012-10-13 | 0.136454 | -0.008317 | -0.002929 | 96 |
| 2013-01-11 | 0.110054 | -0.006145 | -0.005279 | 81 |
| 2013-04-11 | 0.114318 | -0.000528 | -0.004824 | 129 |
| 2013-07-10 | 0.110272 | -0.000603 | -0.004653 | 94 |
| 2013-10-08 | 0.136676 | -0.006149 | -0.003419 | 91 |
| 2014-01-06 | 0.134874 | -0.006947 | -0.010862 | 63 |
| 2014-04-06 | 0.129497 | -0.003540 | -0.003475 | 127 |
| 2014-07-05 | 0.124527 | -0.000003 | -0.003377 | 102 |
| 2014-10-03 | 0.144694 | -0.002602 | 0.004980 | 86 |

ETTh2 uses six remaining targets per period. Results are descriptive.

| Start | K04 | K05 | K06 | Sources |
|---|---:|---:|---:|---:|
| 2017-01-02 | 0.000000 | -0.050628 | 0.039741 | 3 |
| 2017-04-02 | 0.000000 | -0.027388 | -0.110973 | 4 |
| 2017-07-01 | -0.041419 | 0.002044 | -0.001678 | 2 |
| 2017-09-29 | 0.000000 | -0.049424 | 0.030486 | 6 |
| 2017-12-28 | 0.053474 | -0.008185 | 0.034036 | 5 |
| 2018-03-28 | 0.000000 | -0.051435 | -0.005270 | 6 |

## K02 and K03 · Earlier raw-unit experiments

The [K02 protocol](K02-protocol.md) used 6,933,600 ECL targets per scenario from 15 July 2012 through 31 December 2014. Under 12 hours of delay, MT_313 was the best single choice in all ten periods. Random selection saved 0.098 in expectation. The largest historical channel always matched the historical savings choice.

| Delay (h) | Budget | Overlap | Historical savings | Volume rule | 95% interval for difference |
|---:|---:|---:|---:|---:|---:|
|12|1|10/10|9.813|9.813|[0, 0]|
|24|1|10/10|14.509|14.509|[0, 0]|
|48|1|10/10|21.997|21.997|[0, 0]|
|12|5|33/50|14.320|14.082|[−0.023, 0.487]|
|24|5|39/50|22.034|21.528|[0.263, 0.733]|
|48|5|38/50|31.490|30.994|[−0.056, 1.010]|

Only the secondary 24-hour, five-channel comparison showed a positive lower limit. Intervals are descriptive given the few dependent periods and multiple comparisons. Frozen minimum repair sets restored the original daily vs weekly preference in 1/2, 1/2 and 1/3 eligible recurrences at 12, 24 and 48 hours.

[K03](K03-protocol.md) excluded the largest historical candidate while retaining every target. At 12 hours the historical rule found the best remaining choice 8/10 times but saved 2.021 versus 2.235 for volume. Volume also did better on average at 24 and 48 hours. The intervals included zero.

## Reproduction

The exact hourly input files are excluded. [Reference summaries](reference.json) include their SHA-256 digests, selections, direct scores, raw savings, cross-target scores and source counts. The verifier requires matching input bytes, recomputes each period and compares floats with absolute and relative tolerances of 1e−8. It checks summaries, not every edge. The example generator produces different data.

```sh
python verify_study.py ECL.csv ETTh2.csv
python tkx.py --sources --data ECL.csv --output reports/ECL
python tkx.py --sources --data ETTh2.csv --output reports/ETTh2
python tkx.py --transfer --data ECL.csv --days 90
```

Reference environment used Python 3.14.2, NumPy 2.4.1, pandas 2.3.3 and one OpenBLAS thread for the source study. [Truth_Gate](truth-gate.md) separately exercised the evidence rules with synthetic inputs.
