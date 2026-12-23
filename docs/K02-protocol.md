# K02 · Will a historical source selection transfer?

English rendering of the [original protocol](https://github.com/Mukanto/TKX-Lab/commit/dada8af), recorded before K02 scoring on 23 December 2026.

Use hourly ECL consumption from 321 channels in 2012–2014. Simulate 12, 24 and 48 hours of delay. Retain version 0.1 methods and issue times. Compare daily and weekly MAE. Weekly stays unchanged at these delays. A channel's contribution is delayed daily MAE minus timely daily MAE. Use original units and equal weights across all channels.

- Align disjoint 90-day test windows to the last complete day. Reserve 90 days for selection plus 28 preceding days of history. The four days between selection and test allow 48 hours each for labels and setup. Freeze each list throughout testing.
- Primary comparison uses 12 hours and one channel. Select the largest historical contribution. Report later savings averaged over the fleet. Compare with the exact uniform expectation and the largest historical mean absolute level. Break ties by column order. Use the best future choice only as a retrospective ceiling.
- Report positive periods, overlap with the future top list, mean gain and both differences. Use 10,000 paired percentile bootstrap draws over periods with seed 20261223. Require positive savings in at least 70% of periods and both lower 95% limits above zero. Few time-dependent periods make these intervals descriptive.
- Secondary comparisons cover one and five channels at all three delays. Separately freeze the smallest set restoring a reversed preference. If the reversal recurs in the same direction, check whether the old set restores the preference. No eligible cases means unknown. Restoration alone does not establish error reduction.

Some days including the last 90 had already been inspected. This is a chronological replay. No post-2014 outcomes or independent field tests are available. Keep windows and budgets fixed regardless of results.
