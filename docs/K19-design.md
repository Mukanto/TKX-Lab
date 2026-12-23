# K19 · A freshness budget under a lost response

23 December 2026. Freeze before collecting a second Elexon FREQ log. K11 informed the use case, thresholds and rule. This is an engineering acceptance test, with no claim of independent sites or a new mathematical principle.

## Decision

Could a consumer checking every 15 seconds skip at least 40% of requests while always having a measurement at most 180 seconds old, even after any one missing reply? The age ceiling is illustrative, chosen with knowledge of K11. Use the next 48 scheduled slots from observe_access.py once. Retain missing slots, failed responses and cold starts. A partial run or skipped send is insufficient evidence for this test. Do not replace the sample because a rule fails.

At each scheduled time, use only the freshest measurement already received on the retained path. Request if empty or that measurement would be **older than 165 seconds at the coming deadline**. The 15-second reserve gives one extra opportunity. Check the cache again at the deadline, one step after the scheduled time. Never let old arrivals overwrite fresher data. A deleted reply still costs a send. Recompute all later actions on each path, including retries. The log must supply the results of those alternative calls. Assume that thinning and losing one reply leave every other reply unchanged.

## Acceptance and controls

- Require all 48 deadlines on the intact path and deadlines 2–48 on every single-response deletion path. Show any unprotected first deadline separately. The first deadline cannot survive losing the only available request from a cold start.
- Require at most 28 calls even on the most expensive path. An unfilled cache at a scored deadline fails. No averaging away a violation. Report both criteria separately, including any failure under full polling.
- Compare with polling every 1, 2, 4 or 8 slots. For each stride try every phase, always requesting the first slot as well. Report qualifying phases and worst cases. No fitting the reserve or ceiling on the new trace.
- Verify failures against a separate literal replay. Publish relative timings sufficient to reproduce the test without measurement values. Compare with an offline minimum fixed subset covering the intact and single-loss deadlines when feasible. It can see the future and cannot bound a policy that changes its actions after a loss.

This test covers a recorded workload only. The next step after passing would be shadow testing on longer logs from other services. No change to a live polling schedule is authorized by a replay.
