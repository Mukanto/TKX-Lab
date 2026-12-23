# Poll Guard · one new trace

23 December 2026 · [Frozen K19 design](https://github.com/Mukanto/TKX-Lab/blob/976cfab/docs/K19-design.md) · [Usage and proof](poll-guard.md) · [Relative timing fixture](../examples/frequency.jsonl)

**Passed on the recorded trace.** The one-slot reserve used seven calls on the intact path and at most eight with one reply lost. The peak scored age was exactly 180 seconds, leaving no margin. That is 40 fewer calls than dense polling and five fewer than the best fixed schedule under the same loss contract. These are replay counts.

## What was measured

One client sent 48 requests to [Elexon FREQ](https://bmrs.elexon.co.uk/api-documentation/endpoint/system/frequency), 15 seconds apart. Each decision occurs at the end of a slot. The [collector](../observe_access.py) observed 48 HTTP 200 responses, seven distinct newest measurement times and median request duration of 0.332 seconds. The public fixture shifts the first scheduled time to 1,000 seconds and preserves differences. It omits frequency readings and exact dates. The original and shifted records gave identical policy metrics.

We paid for every send in replay, including a lost reply. The primary rule keeps one 15-second step in reserve. It requests only if the cache is empty or its newest measurement would be older than 165 seconds by the next deadline. The acceptance limit is 180 seconds. The budget is 28 requests. Both were set using knowledge of [K11](policy-results.md), before collecting K19. All 48 deadlines count with no loss. With any one reply deleted we score deadlines 2–48. Losing the first reply leaves deadline 1 unprotected from a cold start.

## Acceptance test

| Policy | Maximum calls | Peak scored age | Deadlines at risk | Both limits met |
|---|---:|---:|---:|---|
| One-slot reserve | 8 | 180 s | 0 | Yes |
| Dense, 15 s | 48 | 180 s | 0 | No, over budget |
| Every 30 s, offset 0 | 24 | Empty cache | 3 | No |
| Every 30 s, offset 1 | 25 | 195 s | 6 | No |
| Every 60 s, 4 offsets | 12–13 | 225 s or empty | 17–31 | No |
| Every 120 s, 8 offsets | 6–7 | 285 s or empty | 39–47 | No |
| Minimum fixed set in hindsight | 13 | At most 180 s | 0 | Yes |

A deadline is at risk if at least one tested path misses it. Losing reply 2 on the reserve policy brought the cache to the limit at deadline 2. The policy requested again in slot 3. No periodic offset passed both checks.

Each periodic policy calls in the first slot and then uses the specified stride and phase. Phases without a second-slot call cannot recover from losing the first reply by deadline 2. This startup requirement penalizes some fixed schedules. The minimum fixed set allows arbitrary slots with hindsight and provides a stronger comparison.

## Additional diagnostics

The expiry control, adaptive lower bound and age sweep are exploratory additions. The frozen result uses only the 180-second limit. The expiry control starts refreshing when a deadline would exceed the limit, leaving no reserve.

**Why eight is optimal in this replay.** Deadlines 1, 3, 11, 19, 27, 35 and 43 require seven different usable replies. No single recorded reply covers two of these deadlines. Losing the first attempted reply that could cover deadline 3 forces at least one more send, after deadline 1. The reserve attains this lower bound. The [proof and assumptions](poll-guard.md) apply to this trace and grid.

**Timing matters at the same cost.** Waiting until expiry used at most eight calls too. Losing reply 3 left a 195-second-old measurement at deadline 3. There were six distinct deadlines exposed to such a miss across the loss scenarios.

| Age limit | Reserve max calls | Reserve peak age | Reserve passes | Minimum fixed calls | Periodic phases passing both checks |
|---|---:|---:|---|---:|---:|
| 120 s | 26 | 180 s | No | Infeasible | 0 |
| 150 s | 14 | 180 s | No | Infeasible | 0 |
| 165 s | 8 | 180 s | No | Infeasible | 0 |
| 180 s | 8 | 180 s | Yes | 13 | 0 |
| 195 s | 8 | 195 s | Yes | 13 | 1 |
| 210 s | 8 | 210 s | Yes | 13 | 1 |
| 240 s | 8 | 240 s | Yes | 13 | 2 |

At 165 seconds even dense polling fails. At 195 seconds a periodic option meets both limits. These two shifts matter when judging the scope of the result.

## Verification

```sh
python poll_guard.py examples/frequency.jsonl --expect 48 --max-age 180 --max-calls 28
python verify_guard.py
python -m unittest test_guard
node test_guard.cjs
```

The reference checker rescans retained replies on every path and compares the 17 policies on the intact trace and 48 deletion scenarios each. Deleting an unrequested reply has no effect. The HTML simulation independently checks the policy summaries in Node. Tests also enumerate every fixed subset on 200 small generated traces. None of these replay paths are independent observations.

## What this cannot establish

This is a short second observation of the same feed on the same day. The 180-second allowance is an example, with no operational approval from Elexon. We sent all 48 requests. Fewer calls, changed retries and lost replies are simulated. Changing request frequency could change server behavior. No cash savings, forecast improvement, real-world reliability guarantee or general advantage follows from this replay. The check concerns the age of the newest available observation. It does not guarantee capturing brief events between observations.
