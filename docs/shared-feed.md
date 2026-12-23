# A fresh file can contain old reports

Use this check if one request brings back many devices, stations or other items and the client caches the newest report per item. A publisher clock may describe a recent snapshot even if some items last contacted the operator much earlier. This check answers two questions.

- Which items miss an age limit even with every recorded request?
- Which additional items miss it if we reduce requests using only the file timestamp?

Apply an item-age requirement only if that event is relevant to the consumer. A stationary item with no recent heartbeat can still have the correct value. The audit cannot determine whether a device is broken or an operator has violated a service agreement.

## Reproduce a blocked change

No network or Python packages are required. Run from the repository root with Python 3.11 or later.

```sh
python shared_feed.py examples/shared.jsonl --expect 12 --max-age 120 --max-calls 7
```

The synthetic example deliberately exits **1**. Open `reports/Shared.html` or read `reports/Shared.json`. The file timestamp passes its contract while individual items fail. Select **Most additional stale cells**, open **Inspect individual items** and filter for additional misses. Move the call budget to see what even the best fixed plan would sacrifice on this historical trace.

| Status | Meaning |
|---|---|
| 0 | The file policy met the age and call limits and every scored item passed on every path |
| 1 | A file, budget or item check blocked the change |
| 2 | Invalid input or output error |

A successful comparison against an already stale baseline does not clear the strict gate. A block does not disable live requests. Each run replaces its two output files. Use a separate `--output` directory per run.

## Log format

Use one JSON object per scheduled request, including failures. The [example](../examples/shared.jsonl) has four items. A minimal two-slot example follows.

```jsonl
{"scheduled":1000,"sent":1000.2,"received":1001,"status":200,"published":995,"cohort":["a","b"],"reports":{"a":978,"b":964}}
{"scheduled":1030,"sent":1030.1,"received":1031,"status":200,"published":1025,"reports":{"a":1008,"b":null}}
```

- Use finite, nonnegative seconds on one common clock. Slots are regularly spaced. Every slot must have a send. Set `--expect` from the intended capture length to detect truncated logs.
- Supply `cohort` exactly once. Use unique, stable string IDs. The cohort defines every deadline's population. New arrivals outside it are ignored. A disappearing item stays in the denominator. Select the cohort independently of future outcomes.
- `published` is the file timestamp. `reports` maps IDs to individual report timestamps. An omitted or null observation provides no update. The prior cached value can remain fresh. Use null timestamps and omit reports for failed responses. Never synthesize a missing response.
- The software keeps the newest time from all usable replies received by each deadline, even for out-of-order arrivals. A deadline falls one step after each schedule tick. This model suits a per-item cache. A client replacing its entire snapshot on each receipt needs a different replay.
- Numbering starts at 1. The HTML and JSON use cohort positions instead of item names. Neither contains raw readings. Timing patterns may still be sensitive. Review outputs before sharing.

## Paired loss replay

The file policy is the [one-slot reserve](poll-guard.md). On each path, suppress the same slot's response in the dense and reduced schedules. Recompute the reduced client's decisions using only its own retained replies. A lost attempt still costs a call. The intact run includes every deadline. Each loss path displays but excludes deadline 1 because a lost first reply cannot be covered at startup. The worst path maximizes the **additional** stale count, with ties favoring the intact path, then the earliest loss.

A cell is one item at one deadline. A fresh cell has a retained report no older than the supplied age ceiling. In the per-item view F means fresh, S means already stale under dense polling, A means stale only after reducing requests, and a dash means unscored. The hidden count includes both S and A whenever the file passes the age check at that instant. The number at risk under dense polling is a union across paths. It can exceed the misses on any single path.

## What is provable?

For each cell form the set of requests with usable, timely reports. A cell with exactly one eligible request forces that request on the intact path of **any** policy preserving dense freshness. With exactly two, a fixed plan must retain both, since either one could be lost. With three or more, no single request is indispensable to that cell. The report supplies an example for every forced fixed request. Per-request counts overlap.

For a fixed plan, intact regressions are cells with at least one eligible request and none retained. On erasing a retained request, those regressions remain after excluding deadline 1. Additional regressions arise precisely where that request was the only retained option and another eligible request exists in the dense log. Erasing an omitted request cannot increase regressions. The implementation uses bit sets and checks each budget up to **16 slots** inclusively, stopping at zero extra misses. Ties favor fewer intact misses, fewer calls, then the earliest slot list. For longer logs the policy replay and individual necessity checks remain available. The exact budget chart is omitted. Use short bounded windows for large inventories. CPU and memory costs grow with both dimensions.

The unrestricted search may omit the first request. **Require both startup calls** constrains the comparison to plans retaining slots 1 and 2, with no feasible plan for smaller budgets. This gives a second chance after losing the first response. It cannot guarantee a fresh second reading. The switch affects only the fixed-plan budget chart.

The optimum is retrospective and covers fixed plans. It does not certify a future schedule. A zero-addition plan can still inherit stale reports. A hard all-items age limit, historical preservation and an acceptable degradation budget are separate decisions.

## Context

[GBFS clock guidance](https://gbfs.org/documentation/data-quality/) distinguishes publisher knowledge from individual reports. [Datadog's freshness examples](https://www.datadoghq.com/knowledge-center/how-to-measure-data-freshness/) include per-device coverage. This implementation connects those clocks to a specific polling change by comparing identical missing replies, reconstructing subsequent calls and showing a concrete witness when a request cannot be skipped. No claim of priority follows from this comparison.
