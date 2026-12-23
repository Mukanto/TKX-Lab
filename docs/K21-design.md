# K21 · What does a fresh file hide?

Exploratory study, 24 December 2026 local time. K20 specified a clock comparison and cohort diagnostic. Seeing two stale station clocks behind a fresh first file prompted this specific analysis. The initial snapshot is part of this study. There is no new holdout claim.

Fix the installed, renting cohort from the first usable Bluebikes status inventory for the entire log. A cell is one cohort member at one deadline. A fresh cell has at least one retained observation received by that deadline whose station report is at most 300 seconds old. Late arrivals may help later decisions. An absent report adds no observation. Report timestamps refer to the station heartbeat. They cannot establish count accuracy.

Compare three views.

1. Dense polling of every slot. Count stale cells even when the file itself is fresh.
2. K19 decisions driven only by the file clock. Recompute retries on every one-reply deletion path. For each path compare station freshness against dense requests with the **same slot erased**. Count newly stale cells separately. Report intact totals and the maximum additional stale cells on any single path, without pooling paths.
3. Enumerate every fixed subset of the twelve requests. For each budget, minimize the worst number of newly stale cells, breaking ties by fewer intact regressions, fewer calls, then earliest slot list. Include the intact path and all deletions. Find the minimum fixed set that never removes a fresh cell on any path. Report slots whose omission is sufficient to break preservation, with a witness.

Use K19 startup scoring. Report any exposure before dropping a first deadline in a loss scenario. Missing local logs invalidate the analysis. Test mask calculations against direct rescans. Fixed schedules use hindsight and cannot be used as deployment recommendations. No raw station records or station identifiers are required in a published report.
