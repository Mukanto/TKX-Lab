# Testing a polling change across services

24 December 2026 · [K20 protocol](https://github.com/Mukanto/TKX-Lab/blob/d8405f4/docs/K20-design.md) · [K21 exploratory analysis](K21-design.md) · [Numerical reference](feed-reference.json) · [Shared feed guide](shared-feed.md)

**The file passed while its contents failed.** In a Boston bike-share replay, polling by the file clock alone reduced twelve calls to four on the intact path. It left 812 more station-deadline cells stale than dense polling. The [shared feed audit](shared-feed.md) blocks that change. The separate cross-service test passed on the selected station, but failed on GOES.

## K20 · Frozen test

We sent 48 requests across three services starting on 23 December 2026 at 21:48:30 UTC. The run spans twelve minutes of decision time. The two new services had a 300-second ceiling and a seven-call budget for twelve one-minute slots. The Elexon control used 24 half-minute slots, a 180-second ceiling and fourteen calls. We counted every intact deadline and all except the first deadline on a single-loss path. A lost first reply leaves an empty cache. All call reductions and deletions below are replayed.

All 48 calls returned HTTP 200 with usable timestamps. The peak age includes the intact path and all single losses.

| Clock | Distinct times | Intact / worst calls | Intact / peak age (s) | Minimum fixed calls | Passing periodic phases of 15 | Result |
|---|---:|---:|---:|---:|---:|---|
| GOES | 11 | 12 / 12 | 330 / 390 | Infeasible | 0 | Trace limit |
| Boston station | 7 | 6 / 7 | 219 / 279 | 11 | 0 | Pass |
| Elexon control | 6 | 12 / 13 | 165 / 195 | Infeasible | 0 | Trace limit |
| Boston file, diagnostic | 12 | 4 / 5 | 228 / 288 | 6 | 1 | Pass |

Both new services had to pass. GOES missed even on the intact dense path. Elexon missed under a single loss even with dense requests. A slower schedule cannot repair either failure on these grids. The Boston station had 21 seconds of headroom and the file had 12. Neither matched its adaptive lower bound. The one passing periodic file schedule had stride 2 and offset 1.

**Exploratory burst check.** Starting after the first slot, remove a requested reply and the next attempted reply on that changed path. Include only starts where both attempts occur. Each tested pair had a miss somewhere in its path, in 10/10 GOES, 5/5 station, 10/10 Elexon and 3/3 file cases. Some paths already had misses with fewer deletions. These counts do not attribute all misses to the second loss.

### The clocks

- [NOAA GOES X-ray flux](https://www.spaceweather.gov/products/goes-x-ray-flux). We used the newest time tag of a valid 0.1–0.8 nm reading. One-minute averages and their labeling matter. The test cannot determine the exact age of each contributing sample.
- [Bluebikes](https://bluebikes.com/system-data). On the first usable Boston inventory we chose the first installed and renting station in lexicographic ID order. The primary timestamp is its last report to the operator. The publisher timestamp is a separate diagnostic, as explained in the [GBFS clock guidance](https://gbfs.org/documentation/data-quality/).
- [Elexon frequency](https://bmrs.elexon.co.uk/api-documentation/endpoint/system/frequency). Same endpoint as K19 with a different sampling interval and new traffic. Its result cannot be attributed solely to the interval change.

## K21 · When the file hides older reports

The first Boston snapshot contained two older station reports even though the file met our five-minute ceiling at the first deadline. This motivated a paired comparison on the same trace. The result is exploratory. We retained the original 584 station IDs at each of twelve deadlines for 7,008 cells. No re-selection. The model retains the freshest report per station, including when an ID is missing in a later response.

| Path | Calls | Scored cells | Already stale | Newly stale | Total stale | Stations with new misses |
|---|---:|---:|---:|---:|---:|---:|
| Intact | 4 | 7,008 | 26 | 812 | 838 | 501 |
| Reply 4 lost | 5 | 6,424 | 31 | 1,216 | 1,247 | 581 |

Every scored file timestamp passed. Every stale count is relative to the same 300-second ceiling. We removed reply 4 from **both** clients for the worst path. The reduced client polled in slots 1, 4, 5, 8 and 11. At deadline 4 alone, 8 station reports were already stale and 575 additional reports became stale. Dense polling still left 106 cells exposed to at least one failure across paths. That union is distinct from a per-path count.

### How much could a different fixed plan recover?

Each of the twelve replies was the only eligible source for at least one cell on the intact path. Preserving every fresh cell requires all twelve requests in this window, including for a policy allowed to retry. If some degradation is acceptable, the exact comparison across all 4,096 fixed schedules shows how much the budget matters.

| Maximum calls | Worst added, unrestricted | Worst added, require calls 1 and 2 | Intact added for that startup plan |
|---|---:|---:|---:|
| 7 | 778 | 792 | 34 |
| 8 | 236 | 236 | 26 |
| 12 | 0 | 0 | 0 |

The unrestricted seven-call optimum skipped the first request and added 608 stale cells without a loss. That observation prompted the second, exploratory calculation requiring both startup calls. At eight calls, the optimal fixed plan for both searches used slots 1, 2, 4, 5, 7, 8, 10 and 11. Moving from seven to eight calls cut the worst additional count by 556 under the startup constraint. A deployment decision still requires new traffic and an application-specific tolerance.

These are support counts for historical observations, not independent trials. Changing actual traffic may affect delivery and caching. We did not measure the accuracy of reported bike counts, impacts on riders, or the source of a missing heartbeat. The five-minute age bound is an illustrative consumer requirement. This study cannot establish a violation by a provider.

## Reproduction

```sh
python verify_feeds.py
python -m unittest test_shared
```

The verifier checks all four [published clock series](feed-reference.json). For each request the pair encodes measurement age at its own deadline and the first deadline at which it could be used, with one-based indexing. Relative times reproduce the decision grid. No absolute dates, station IDs or measurement values are needed.

For the shared comparison the reference groups cells by eligible requests. Bit zero means request one. A key of 5 means requests one and three could each serve that cell. Values count cells with that exact set of options. The second histogram excludes deadline one. The verifier directly evaluates the intact case and every deletion for every fixed subset from these counts. These histograms cannot recover individual station histories. We keep the raw log and per-station report local.

To make a **new** observation explicitly, run the following commands. The first makes up to 48 public requests over about twelve minutes, writes to a new folder and stores timestamps and public station identifiers. Review the provider terms before collecting. No network calls are part of the default tests.

```sh
python observe_feeds.py reports/new-run
python verify_feeds.py reports/new-run
python shared_feed.py reports/new-run/bikes.jsonl --expect 12 --max-age 300 --max-calls 7 --output reports/new-run
```

A new observation can differ. The command reports incomplete coverage rather than filling missing responses. Each individual replay has an independent literal check. The local shared-log check groups eligible requests by cell and compares every budget with the optimized implementation.
