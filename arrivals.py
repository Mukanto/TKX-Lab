"""K08. Replay first releases and polling of one shared hourly feed."""
from html import escape
import math
from pathlib import Path

import numpy as np
import pandas as pd

from engine import HISTORY, VERSION, digest, schedule
from transfer_report import table

FIELDS = ["time", "available_at", "source", "value"]
POLLS = (5, 15, 60)


def first_releases(frame):
    """Validate UTC instants, retain earliest values and reject ambiguity."""
    if frame.empty or not set(FIELDS).issubset(frame):
        raise ValueError(f"Expected a nonempty arrival log with {FIELDS}.")
    x = frame[FIELDS].copy()
    if x.isna().any().any() or (x.source.str.strip() == "").any():
        raise ValueError("Missing fields in arrival log.")
    for col in ("time", "available_at"):
        if not x[col].str.contains(r"(?:Z|[+-]\d\d:\d\d)$").all():
            raise ValueError("Use ISO timestamps with Z or a UTC offset.")
        x[col] = pd.to_datetime(x[col], utc=True, format="ISO8601").dt.as_unit("ns")
    x["value"] = pd.to_numeric(x.value, errors="raise").astype(float)
    if not np.isfinite(x.value).all() or x.value.abs().max() > 1e100:
        raise ValueError("Non-finite or excessive value.")
    if (x.available_at < x.time).any():
        raise ValueError("An arrival precedes the measurement end.")
    x = x.drop_duplicates()
    if x.duplicated(["source", "time", "available_at"]).any():
        raise ValueError("Conflicting values at the same arrival time.")
    kept = x.sort_values("available_at").drop_duplicates(["source", "time"])
    return kept.sort_values(["time", "source"]), len(x) - len(kept)


def minutes(delta):
    v = delta.dt.total_seconds() / 60
    return dict(zip(("median", "p95", "p99", "max"), map(float, v.quantile([.5, .95, .99, 1]))))


def poll_at(available, interval, transport=0, advance=0):
    """UTC grid. The response arrives after transport seconds, never before publication."""
    shift = np.timedelta64(advance, "s")
    step = np.timedelta64(interval, "m")
    wait = (-(available + shift - np.datetime64("1970-01-01", "ns"))) % step
    return available + wait + np.timedelta64(transport, "s")


def daily(values, available, start, issue):
    """Newest available observation at each matching hour, looking back at most 28 days."""
    rows = np.arange(start - HISTORY, start).reshape(28, 24)
    valid = (available[rows] <= issue) & np.isfinite(values[rows])
    latest = np.where(valid, rows[..., None], -1).max(axis=0)
    if (latest < 0).any():
        return None
    return values[latest, np.arange(values.shape[1])], latest


def evaluate(events, days=90, cost=None, transport=0, advance=0):
    if cost is not None and (not math.isfinite(cost) or not 0 <= cost <= 1e100):
        raise ValueError("Supply a finite nonnegative cost per request.")
    if not 0 <= transport < 300 or not 0 <= advance < 300:
        raise ValueError("Transport and advance must be between 0 and 299 seconds.")
    if (events.time != events.time.dt.floor("h")).any():
        raise ValueError("Use whole UTC hours for measurement ends.")
    index = pd.date_range(events.time.min(), events.time.max(), freq="h")
    wide = events.pivot(index="time", columns="source", values="value").reindex(index)
    names = wide.columns.tolist()
    values = wide.to_numpy(dtype=float)
    arrival = events.pivot(index="time", columns="source", values="available_at")
    available = arrival.reindex(index=index, columns=names).to_numpy(dtype="datetime64[ns]")
    clock = index.to_numpy(dtype="datetime64[ns]")
    starts = schedule(clock, days)
    plans = {"immediate": clock[:, None], "recorded": available,
             "delay_24h": clock[:, None] + np.timedelta64(24, "h")}
    output = {k: {} for k in plans}
    for period in POLLS:
        key = f"poll_{period}m"
        plans[key] = poll_at(available, period, transport, advance)
        extra = (plans[key] - available) / np.timedelta64(1, "m")
        calls = 1440 // period
        output[key] = dict(calls_per_day=calls, calls_30d=calls * 30,
                           cost_30d=None if cost is None else calls * 30 * cost,
                           median_extra_minutes=float(np.nanmedian(extra)),
                           p95_extra_minutes=float(np.nanpercentile(extra, 95)))
    losses = {key: [] for key in plans}
    changed = dict.fromkeys(plans, 0)
    excluded = []
    for start in starts:
        truth = values[start:start+24]
        day = str(clock[start])[:10]
        if not np.isfinite(truth).all():
            excluded.append([day, "incomplete targets"])
            continue
        forecasts = {k: daily(values, times, start, clock[start-1]) for k, times in plans.items()}
        if any(v is None for v in forecasts.values()):
            excluded.append([day, "insufficient same-hour history"])
            continue
        for key, (prediction, ids) in forecasts.items():
            losses[key].append(np.abs(truth - prediction).mean(axis=0))
            changed[key] += int(np.sum(ids != forecasts["recorded"][1]))
    if len(excluded) == days:
        raise ValueError("No complete test days with matching history across all scenarios.")
    for key in plans:
        output[key].update(mae=np.mean(losses[key], axis=0).tolist(), different_inputs=changed[key])
    return dict(version=VERSION, names=names, start=str(clock[starts[0]])[:10],
                end=str(clock[starts[-1]+23])[:10], days=days, excluded=excluded,
                targets=(days-len(excluded))*24*len(names), cost_per_request=cost,
                transport_seconds=transport, advance_seconds=advance, scenarios=output,
                missing_cells=int(np.isnan(values).sum()),
                minutes={name: minutes(group.available_at-group.time)
                         for name, group in events.groupby("source")})


def timing_check(events, baseline):
    """Check sensitivity to missing the deadline by a second on the same cohort."""
    rows = []
    for advance in (0, 60):
        other = evaluate(events, baseline["days"], baseline["cost_per_request"], 1, advance)
        if other["excluded"] != baseline["excluded"]:
            return []
        for period in POLLS:
            item = other["scenarios"][f"poll_{period}m"]
            rows.append(dict(advance_seconds=advance, interval_minutes=period,
                             different_inputs=item["different_inputs"], mae=item["mae"]))
    return rows


def audit_arrivals(path, days=90, cost=None, transport=0, advance=0):
    data = pd.read_csv(path, dtype=str, keep_default_na=False, encoding="utf-8-sig")
    events, later = first_releases(data)
    result = evaluate(events, days, cost, transport, advance)
    result["timing_check"] = timing_check(events, result)
    return dict(result, file=Path(path).name, sha256=digest(path), later_versions=later,
                first_releases=len(events))


def arrival_report(r):
    names = [escape(n) for n in r["names"]]
    scenarios = r["scenarios"]
    latencies = table(["Source", "Median", "95th", "99th", "Maximum"], [
        [escape(name), *(f"{v:,.2f}" for v in stats.values())] for name, stats in r["minutes"].items()])
    errors = table(["Access", *names, "Changed inputs"], [
        [key.replace("_", " "), *(f"{v:,.4f}" for v in item["mae"]), item["different_inputs"]]
        for key, item in scenarios.items()])
    costs = table(["Poll", "Calls/day", "Calls/30 days", "Cost/30 days", "Median wait (min)", "95th (min)"], [
        [key[5:], x["calls_per_day"], x["calls_30d"],
         "Unpriced" if x["cost_30d"] is None else f'{x["cost_30d"]:.6g}',
         f'{x["median_extra_minutes"]:.2f}', f'{x["p95_extra_minutes"]:.2f}']
        for key, x in scenarios.items() if key.startswith("poll_")])
    check = table(["Poll", "Start early", "Changed inputs", *names], [
        [f'{x["interval_minutes"]} min', f'{x["advance_seconds"]} s', x["different_inputs"],
         *(f"{v:,.4f}" for v in x["mae"])] for x in r["timing_check"]
    ]) if r["timing_check"] else "<p>Excluded dates differ. No paired comparison available.</p>"
    omitted = ", ".join(day + " (" + reason + ")" for day, reason in r["excluded"]) or "None"
    return f"""<!doctype html><html lang="en"><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1"><title>TKX · Access audit</title>
<style>body{{margin:0;background:#f1f5f3;color:#153939;font:16px/1.55 'Segoe UI',sans-serif}}
header{{background:#113a3b;color:white;padding:26px 6%;overflow-wrap:anywhere}}
main{{max-width:1050px;margin:20px auto;padding:0 18px}}h1,h2{{margin:4px 0 10px}}
section{{padding:22px;border:1px solid #d9e6df;background:white;border-radius:14px;margin:16px 0}}
.scroll{{overflow:auto}}table{{width:100%;font-size:14px;border-collapse:collapse;font-variant-numeric:tabular-nums}}
td,th{{text-align:right;padding:10px;border-bottom:1px solid #dde8e1;white-space:nowrap}}
td:first-child,th:first-child{{text-align:left}}th{{background:#e1f2eb}}small{{overflow-wrap:anywhere}}
</style><header>TKX / LAB · {escape(r["file"])}<h1>When can a forecast use a reading?</h1>
{r['start']} – {r['end']} · {r['targets']:,} common test values · {len(r['excluded'])} excluded days</header>
<main><section><h2>Recorded delay in minutes</h2>{latencies}
<p>All {r['first_releases']:,} first releases in the input log. Missing hourly cells within coverage
{r['missing_cells']:,}. Later versions ignored {r['later_versions']:,}. Publication timestamps describe
the provider. Client receipt requires a local log.</p></section>
<section><h2>Next-day mean absolute error</h2>{errors}
<p>Daily forecasts at 23:00 UTC use the latest available matching hour in 28 days.
First releases serve as targets. Changed inputs count differences in the chosen timestamps
relative to recorded availability. Immediate and 24-hour access are hypothetical.</p>
<details><summary>Excluded dates</summary>{omitted}</details></section>
<section><h2>Polling one shared feed</h2>{costs}
<p>One request covers all sources. The simulated UTC schedule starts {r['advance_seconds']} seconds before
each grid point and assumes {r['transport_seconds']} seconds for delivery. Wait includes delivery.
Costs use the supplied price per request, excluding subscriptions, retries, storage and compute.</p>
</section><section><h2>What if the response takes one second?</h2>
<p>Each schedule polls at 23:00 UTC or one minute earlier. A response after the forecast deadline
cannot enter that forecast. This sensitivity check uses the same test days and assumes a one-second
response time for every poll. A local receipt log is needed to test actual service delays.</p>{check}
</section><small>TKX-Lab {r['version']} · SHA-256 {r['sha256']}</small></main></html>"""
