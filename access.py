"""Cost-aware access replay. K11 uses real responses, K12 simulates shared polling."""
from datetime import datetime, timezone
import json
import math
from pathlib import Path

import numpy as np
import pandas as pd

from arrivals import first_releases
from engine import digest, VERSION


def choose(metrics, penalty):
    if not math.isfinite(penalty) or not 0 <= penalty <= 1e100:
        raise ValueError("Penalty must be finite and nonnegative.")
    return min(metrics, key=lambda k: (loss(metrics[k], penalty), metrics[k]["rate"]))


def loss(row, penalty):
    return row["error"] + penalty * row["rate"]


def frontier(metrics):
    """Exact nonnegative price intervals for the lower envelope of affine losses."""
    result = []
    for k, row in metrics.items():
        low, high = 0., math.inf
        for j, other in metrics.items():
            if j == k:
                continue
            gap = row["rate"] - other["rate"]
            diff = other["error"] - row["error"]
            if gap > 0:
                high = min(high, diff/gap)
            elif gap < 0:
                low = max(low, diff/gap)
            elif diff < 0:
                high = -1
        if high > low:
            result.append(dict(plan=k, minimum=low, maximum=None if math.isinf(high) else high))
    return sorted(result, key=lambda r: r["minimum"])


def compare_cost(train, test, penalty):
    chosen = choose(train, penalty)
    best = choose(test, penalty)
    return dict(train=train, test=test, penalty=penalty, selected=chosen,
                test_best=best, train_frontier=frontier(train), test_frontier=frontier(test),
                regret=loss(test[chosen], penalty)-loss(test[best], penalty))


def validate_log(records):
    if not records or len(records) % 16:
        raise ValueError("Supply a complete regular log with a multiple of 16 scheduled slots.")
    for row in records:
        if not isinstance(row, dict) or not {"scheduled", "sent", "received", "status",
                                            "bytes", "measured"}.issubset(row):
            raise ValueError("Expected a scheduled request record on each line.")
        for key in ("scheduled", "sent", "received", "measured"):
            t = row[key]
            if t is None and key != "scheduled":
                continue
            if type(t) not in (float, int) or not math.isfinite(t) or not 0 <= t < 1e11:
                raise ValueError("Use finite Unix times in seconds.")
        if type(row["bytes"]) is not int or row["bytes"] < 0:
            raise ValueError("Invalid response size.")
    step = records[1]["scheduled"] - records[0]["scheduled"]
    if step <= 0 or any(b["scheduled"]-a["scheduled"] != step for a, b in zip(records, records[1:])):
        raise ValueError("Schedule must be increasing with equal spacing.")
    for row in records:
        sent, received, measured = row["sent"], row["received"], row["measured"]
        if sent is not None and not row["scheduled"] <= sent < row["scheduled"]+step:
            raise ValueError("Send time outside its slot.")
        if received is not None and (sent is None or received < sent):
            raise ValueError("Receipt precedes request.")
        if measured is not None and (received is None or measured > received or str(row["status"]) != "200"):
            raise ValueError("Invalid measurement or response time.")
    return step


def received_by(records, deadlines, stride, offset=0):
    times = np.full(len(deadlines), -np.inf)
    for r in records[offset::stride]:
        if r["measured"] is not None:
            j = np.searchsorted(deadlines, r["received"], side="left")
            if j < len(records):
                times[j] = max(times[j], r["measured"])
    return np.maximum.accumulate(times)


def phase_check(records, deadlines, step, left, right):
    if right-left <= 8:
        return None
    left += 8
    ages = {(s, o): (deadlines-received_by(records, deadlines, s, o))[left:right]
            for s in (1, 2, 4, 8) for o in range(s)}
    ready = np.isfinite(list(ages.values())).all(axis=0)
    if not ready.any():
        return None
    plans = {}
    for (stride, offset), values in ages.items():
        attempts = sum(r["sent"] is not None for r in records[left+offset:right:stride])
        plans.setdefault(f"{stride*step:g}s", []).append(dict(offset=int(offset),
            error=float(values[ready].mean()), rate=attempts/(right-left)))
    return dict(decisions=int(ready.sum()), plans=plans)


def replay_log(records, penalty=30):
    step = validate_log(records)
    deadlines = np.array([r["scheduled"] + step for r in records])
    latest = {stride: received_by(records, deadlines, stride) for stride in (1, 2, 4, 8)}
    ready = np.isfinite(list(latest.values())).all(axis=0)
    mid = len(records)//2

    def summarize(left, right):
        eligible = ready[left:right]
        if not eligible.any():
            raise ValueError("No paired deadlines in one half of the request log.")
        result = {}
        for stride, times in latest.items():
            attempts = [r for r in records[left:right:stride] if r["sent"] is not None]
            ages = (deadlines[left:right]-times[left:right])[eligible]
            result[f"{step*stride:g}s"] = dict(error=float(ages.mean()), worst=float(ages.max()),
                calls=len(attempts), rate=len(attempts)/(right-left), bytes=sum(r["bytes"] for r in attempts),
                decisions=int(eligible.sum()))
        return result

    durations = [r["received"]-r["sent"] for r in records if r["measured"] is not None]
    comparison = compare_cost(summarize(0, mid), summarize(mid, len(records)), penalty)
    return dict(comparison, version=VERSION, mode="receipts", slots=len(records),
                phase_train=phase_check(records, deadlines, step, 0, mid),
                phase_test=phase_check(records, deadlines, step, mid, len(records)),
                completed=len(durations), distinct=len({r["measured"] for r in records if r["measured"] is not None}),
                start=datetime.fromtimestamp(records[0]["scheduled"], timezone.utc).isoformat(),
                median_seconds=float(np.median(durations)), excluded=int((~ready).sum()))


def receipt_study(path, penalty=30):
    with Path(path).open(encoding="utf-8-sig") as f:
        result = replay_log([json.loads(line) for line in f if line.strip()], penalty)
    return dict(result, sha256=digest(path))


INTERVALS = (1, 2, 4, 6, 12, 24)


def latest_values(times, arrivals, values, cutoffs, targets, seasonal):
    """Look up the newest eligible end time, even when releases arrive out of order."""
    forecast = np.full(len(targets), np.nan)
    hours = targets.astype("datetime64[h]").astype(np.int64) % 24
    event_hours = times.astype("datetime64[h]").astype(np.int64) % 24
    for h in (range(24) if seasonal else [None]):
        ids = np.flatnonzero(event_hours == h) if seasonal else np.arange(len(times))
        which = np.flatnonzero(hours == h) if seasonal else np.arange(len(targets))
        if not len(ids):
            continue
        order = ids[np.argsort(arrivals[ids])]
        # Indices increase with measurement time. A late old release must never roll time back.
        freshest = np.maximum.accumulate(order)
        loc = np.searchsorted(arrivals[order], cutoffs[which], side="right")-1
        usable = which[loc >= 0]
        source = freshest[loc[loc >= 0]]
        kept = times[source] >= targets[usable] - np.timedelta64(28, "D")
        forecast[usable[kept]] = values[source[kept]]
    return forecast


def scenario_errors(events, targets, names, daily_sources, extra_delay):
    truth = events.pivot(index="time", columns="source", values="value").reindex(
        index=targets, columns=names).to_numpy()
    ends = targets.to_numpy(dtype="datetime64[ns]")
    issues = ends - np.timedelta64(1, "h")
    shift = np.timedelta64(60, "s")
    losses = {}
    for interval in INTERVALS:
        period = np.timedelta64(interval, "h")
        # A request is sent one minute early and takes one second to complete.
        grid = issues + shift - np.timedelta64(1, "s")
        last = grid - (grid-np.datetime64("1970-01-01", "ns")) % period
        cutoffs = last - shift - np.timedelta64(extra_delay, "s")
        pred = []
        for name in names:
            g = events[events.source == name].sort_values("time")
            pred.append(latest_values(g.time.to_numpy(dtype="datetime64[ns]"),
                       g.available_at.to_numpy(dtype="datetime64[ns]"), g.value.to_numpy(),
                       cutoffs, ends, name in daily_sources))
        losses[f"{interval}h"] = np.abs(truth-np.column_stack(pred))
    return losses


def period_losses(path, year, daily_sources, training):
    frame = pd.read_csv(path, dtype=str, keep_default_na=False, encoding="utf-8-sig")
    events, versions = first_releases(frame)
    if not events.time.dt.floor("h").equals(events.time):
        raise ValueError("Expected hourly interval ends.")
    start = pd.Timestamp(year=year, month=2, day=1, tz="UTC")
    stop = pd.Timestamp(year=year, month=12, day=1, tz="UTC")
    if training:
        events = events[events.available_at < stop]
    names = sorted(events.source.unique().tolist())
    if not set(daily_sources).issubset(names):
        raise ValueError("Unknown daily source.")
    targets = pd.date_range(start, stop, inclusive="left", freq="h")
    errors = scenario_errors(events, targets, names, daily_sources, 0)
    slow = scenario_errors(events, targets, names, daily_sources, 300) if not training else {}
    valid = np.isfinite(list(errors.values())+list(slow.values())).all(axis=(0, 2))

    def summary(mask, series):
        chosen = valid & mask
        if not chosen.any():
            raise ValueError("No jointly scorable targets in a requested period.")
        return {f"{h}h": dict(rate=1/h, calls=int(mask.sum())//h,
                              error=float(series[f"{h}h"][chosen].mean()),
                              by_source=series[f"{h}h"][chosen].mean(axis=0).tolist())
                for h in INTERVALS}

    def window(mask):
        return dict(scheduled=int(mask.sum()), observed=int((valid & mask).sum()),
                    plans=summary(mask, errors))

    all_hours = np.ones(len(valid), dtype=bool)
    result = dict(names=names, year=year, sha256=digest(path), ignored_versions=versions,
                  overall=window(all_hours), months=[dict(month=m, **window(targets.month == m))
                                                  for m in range(2, 12)])
    if not training:
        result.update(extra_delay=summary(all_hours, slow),
                      without_early_months=window(~targets.month.isin([3, 4])))
    return result


def forecast_study(train_path, test_path, train_year=2025, test_year=2026,
                   daily_sources=(), penalty=100):
    if train_year >= test_year:
        raise ValueError("Evaluation year must follow the selection year.")
    before = period_losses(train_path, train_year, daily_sources, True)
    selected = choose(before["overall"]["plans"], penalty)
    later = period_losses(test_path, test_year, daily_sources, False)
    if later["names"] != before["names"]:
        raise ValueError("Matching source names required.")
    result = compare_cost(before["overall"]["plans"], later["overall"]["plans"], penalty)
    wins = 0
    for month in later["months"]:
        plans = month["plans"]
        month["beats_both"] = loss(plans[selected], penalty) < min(
            loss(plans[ref], penalty) for ref in ("1h", "24h"))
        wins += int(month["beats_both"])
    overall = loss(result["test"][selected], penalty) < min(
        loss(result["test"][ref], penalty) for ref in ("1h", "24h"))
    return dict(result, version=VERSION, mode="forecast", selection=before, evaluation=later,
                monthly_wins=wins, stable=wins >= 8 and overall, daily_sources=list(daily_sources))
