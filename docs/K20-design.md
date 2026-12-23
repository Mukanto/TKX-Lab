# K20 · Will one slot of reserve transfer?

24 December 2026 local time. Freeze before the scored capture. Discovery requests checked endpoints, field names and TTL. The threshold of five minutes is an illustration for a consumer, not a provider promise. K19 informed the choice of method.

## Two new services and one returning control

- [NOAA SWPC GOES](https://services.swpc.noaa.gov/json/goes/primary/xrays-6-hour.json) · Poll 12 times one minute apart. Use the latest time_tag with a finite nonnegative flux in the 0.1–0.8 nm band. Treat the timestamp as labeled, without guessing an averaging-window offset. Age ceiling 300 seconds, at most 7 calls.
- [Bluebikes](https://bluebikes.com/system-data) · Poll the Boston GBFS station status feed 12 times one minute apart, respecting the observed 60-second TTL. Freeze the lexicographically first installed, renting station ID at the first usable inventory, irrespective of its age. Track only its last_reported time. Age ceiling 300 seconds, at most 7 calls. Also replay the file-level last_updated as a diagnostic proxy and examine the initial active station cohort. Neither can replace the primary station.
- [Elexon FREQ](https://bmrs.elexon.co.uk/api-documentation/endpoint/system/frequency) · Use the K19 query for 24 slots spaced 30 seconds apart. Age ceiling 180 seconds, at most 14 calls. This changes the sampling grid and is a diagnostic control.

Start together. One request per scheduled slot, no retries by the collector. Preserve failed attempts. Stop a feed on access denial or rate limit. A partial log, skipped sends, fewer than two distinct valid measurement times, or failure to establish identity is inconclusive for transfer. Do not swap feeds or stations. Future timestamps are unusable. Publish relative timing for the individual tests, without readings or raw payloads.

## Decision

Use the unchanged 0.7.0 one-slot rule, cold start, intact deadlines and all single-loss paths with retries recomputed. Score every intact deadline and deadlines 2 onward under a lost reply. Every send costs one. Demand both age and budget compliance on **both new services**. Report peak age, worst calls, the best fixed set with hindsight, all periodic controls and any lower-bound match. Independently rescan each path. Do not pool services or treat slots as independent replicates.

Run exploratory diagnostics for timing margin, two consecutive missed responses and the gap between a feed clock and individual stations. A replay pass alone cannot justify a live change. These are short traces. All counterfactual paths assume that the retained replies stay unchanged.
