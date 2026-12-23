# Can the consumer afford to skip a request?

Run this check before changing how often a client polls one feed. It answers a narrow question about the newest measurement timestamp available at each deadline. It does not establish that the value was correct, that every event was captured or that a later correction was seen. Do not use this rule for a queue where every event matters.

## Bring a trace

1. Agree on a maximum acceptable age in seconds, the number of decisions and the total call budget before scoring. These limits belong to the consuming application.
2. Log one **actual attempt** per equally spaced slot. Use the same query, clock and cache semantics as the intended client. Include failures. Never backfill an unobserved response.
3. Start with an empty cache. Each deadline is at the next tick, including one tick after the final send. A reply received exactly at the deadline counts. A late response can help later decisions. The next action sees prior replies received by its scheduled time.
4. Run the check on a new trace. Use a separate output folder per trace. The command overwrites Guard.html and Guard.json in the specified directory.

```sh
python poll_guard.py examples/frequency.jsonl --expect 48 --max-age 180 --max-calls 28 --output reports/trial
```

The JSONL input uses seconds on one common nonnegative clock. One example row follows.

```json
{"scheduled":1000,"sent":1000.1,"received":1000.4,"status":"200","measured":940}
```

Use the newest **measurement time** for `measured`. Use null for missing or unusable measurements and for a missing response time. The guard treats any response without a usable measurement as a paid attempt with no update. A measurement requires HTTP 200. Skipped sends and truncated logs cannot supply the alternative responses. Record timeouts explicitly. A trace produced by [observe_access.py](../observe_access.py) has the necessary fields. The example contains only shifted timing and status fields. Generated HTML contains relative timings, and both outputs include a digest of the input. Review reports before sharing.

### How to read the result

| Exit | Meaning | Next step |
|---|---|---|
| 0 | The one-slot reserve met both limits on this trace | Check unseen traces, clock drift, correlated outages and a monitored trial |
| 1 | A scored deadline or the budget failed | Reproduce the witness in the report |
| 2 | Invalid input or output error | Correct the trace or destination before deciding |

For automation, read `reason` in the generated JSON. The first applicable result wins. Both age and budget checks remain available under `guard`.

| Code | Interpretation |
|---|---|
| TRACE_LIMIT | Even full polling fails the age contract |
| BUDGET_FLOOR | The budget is below a proved lower bound |
| RULE_AGE | Full polling meets the age limit and the reserve misses it |
| RULE_COST | The reserve passes on age alone and overspends |
| PASS | The reserve passes both checks on the supplied trace |

If full polling fails the age test, no subset can pass under the same reply-loss scenario. Check the source, transport and freshness requirement. If the budget is below the adaptive lower bound, changing the scheduling algorithm alone cannot solve the problem. Otherwise a blocked policy leaves room to investigate other schedules. A passing replay does not change any system setting.

For an application that cannot tolerate a lost **first** reply, this contract is insufficient. Provide startup redundancy or delay service readiness and model that explicitly.

### Use the decision rule in shadow mode

```python
from poll_guard import should_poll

# At the scheduled tick, use a separate cache updated only with retained replies.
would_request = should_poll(newest=940, deadline=1015, max_age=180, reserve=15)
assert not would_request
```

Keep sending all requests while testing. Log what the proposed client would do. Feed the simulated cache only with measurements from requests it would have sent, when those replies actually arrive. Preserve the greatest measurement timestamp. A missed response consumes a call. The rule does not enforce a hard cap during execution. The acceptance test independently rejects schedules that exceed the budget.

## What the calculation proves

Suppose each call can be sent once, only at its recorded slot. No external cache, prediction or other feed can substitute. Removing calls or erasing one response leaves other timings and payloads unchanged. Measurement-age limits apply only at the decision instants. Calls all cost one.

**Adaptive replay.** The client calls if its cache is empty or the cached measurement would be older than the ceiling minus one step at the next deadline. The expiry control removes the reserve. A branch deletes the reply of a call on the intact path. The policy then re-evaluates every later action. A call absent from the intact path cannot be the first lost reply. Post-loss branches with the same cache and pending replies have identical futures, so only the largest call count and its witness need to survive. Worst age is tracked separately for each deadline.

**Minimum fixed schedule.** Each usable reply covers an interval of deadlines from receipt through measurement time plus the age ceiling. We need one cover at deadline 1 and two distinct replies at every later deadline to withstand a loss. Scan from left to right. At a deficit, take the unused eligible reply with the latest expiry. Any feasible completion must add a reply covering that deadline. Replacing that addition with the greedy choice cannot harm earlier deadlines already covered by the prefix or reduce later coverage. Repeating gives a minimum fixed set. An uncovered deficit demonstrates infeasibility even with full polling. This schedule uses hindsight.

**Minimum for an adaptive client.** Repeat the scan with one cover everywhere. Every time another call becomes necessary, record the deadline as a pivot. No usable reply can cover two pivots. Otherwise the earlier greedy choice would have reached the later one. With h pivots, at least h successful calls are required on the intact path.

If h is at least two, erase the first reply the policy requests that could serve the second pivot. The client cannot anticipate the deletion before sending. It still needs separate successful replies for all pivots, including the first deadline already served, so the worst case needs at least h + 1 calls. When h is one, losing the initial reply forces another call to serve deadline 2. If a policy meets the age limit with this many worst-case calls, its count is optimal **on this trace under the stated contract**. Above this floor the test makes no optimality claim. The fixed and adaptive minima can differ because retries depend on what arrived.

## Related work and scope

[dbt source freshness](https://docs.getdbt.com/docs/deploy/source-freshness) checks age thresholds. [Research on freshness and update cost](https://arxiv.org/abs/2204.14123) studies threshold policies. [Filibuster](https://christophermeiklejohn.com/filibuster/2021/10/08/filibuster-3.html) explores service faults systematically. [Interval multicover](https://doi.org/10.1002/net.22263) is an established optimization problem.

The contribution here is an auditable workflow connecting a cached measurement, changed retry decisions, an explicit per-decision time limit, fixed schedule comparison and a checkable lower bound in one offline report. These sources do not establish that this combination is unique.
