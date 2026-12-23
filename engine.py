"""Replay hourly forecasts using observed and delayed measurement availability."""
from __future__ import annotations

import csv
import math
import hashlib
from dataclasses import dataclass
from pathlib import Path
from itertools import combinations

import numpy as np
import pandas as pd

VERSION = "0.7.0"
LABELS = ["Last value", "Daily", "Weekly", "Weekly median"]
DELAYS = (0, 1, 3, 6, 12, 24, 48)
HISTORY = 28 * 24
EPS = 1e-10


def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def read(path, *, allow_missing=False):
    with open(path, encoding="utf-8-sig", newline="") as fh:
        header = next(csv.reader(fh), [])
    if len(header) < 2 or header[0] != "date" or len(set(header)) != len(header):
        raise ValueError("The first column must be date and all column names must be unique.")
    if any(not n.strip() or n.strip() != n for n in header):
        raise ValueError("Column names must be nonempty with no surrounding whitespace.")
    frame = pd.read_csv(path, dtype={"date": str}, encoding="utf-8-sig")
    if not isinstance(frame.index, pd.RangeIndex) or frame.empty:
        raise ValueError("Empty file or inconsistent row length.")
    stamps = pd.to_datetime(frame.pop("date"), format="ISO8601", utc=True).to_numpy("datetime64[ns]")
    if np.isnat(stamps).any() or (stamps.astype("datetime64[h]") != stamps).any() or not (
            np.diff(stamps) == np.timedelta64(1, "h")).all():
        raise ValueError("Expected consecutive whole hours in ascending order.")
    vals = frame.to_numpy(dtype=np.float64)
    if (not allow_missing and np.isnan(vals).any()) or (np.abs(vals) > 1e100).any():
        raise ValueError("Found missing, infinite or out-of-range values.")
    return stamps.astype("datetime64[s]"), header[1:], vals


def schedule(stamps, days):
    if days < 1:
        raise ValueError("At least one day is required.")
    end = len(stamps) - (int(stamps[-1].astype("datetime64[h]").astype(int)) + 1) % 24
    starts = np.arange(end - days * 24, end, 24)
    if starts[0] < HISTORY:
        raise ValueError(f"Need 28 days of history before {days} complete test days.")
    return starts


@dataclass
class Replay:
    losses: np.ndarray     # model x channel
    leads: np.ndarray      # model x horizon
    daily: np.ndarray      # model x day
    late: int
    fallback: int


def predict(history):
    """D x 672 x C. Unavailable inputs are NaN. Channels are independent."""
    d, length, c = history.shape
    if length != HISTORY:
        raise ValueError("Expected 28 days of history.")
    def latest(x, axis):
        idx = x.shape[axis] - 1 - np.argmax(np.flip(np.isfinite(x), axis=axis), axis=axis)
        return np.take_along_axis(x, np.expand_dims(idx, axis), axis=axis).squeeze(axis)
    last = latest(history, 1)
    if not np.isfinite(last).all():
        raise ValueError("No available reading in the previous 28 days at some forecast origins.")
    flat = np.broadcast_to(last[:, None, :], (d, 24, c))
    weeks = history.reshape(d, 28, 24, c)[:, ::7, :, :]
    day = latest(history.reshape(d, 28, 24, c), 1)
    week = latest(weeks, 1)
    # Median is the empirical minimizer of absolute error for each hour of week.
    valid = np.isfinite(weeks).any(axis=1)
    safe = np.where(valid[:, None, :, :], weeks, flat[:, None, :, :])
    median = np.nanmedian(safe, axis=1)
    fallbacks = int(np.isnan(day).sum() + 2 * (~valid).sum())
    return (flat, np.where(np.isnan(day), flat, day), np.where(valid, week, flat), median), fallbacks


def batch(values, starts, delay):
    # Reading at row t arrives at t + delay[t,c]. Issue at start - 1, equality allowed.
    idx = starts[:, None] + np.arange(-HISTORY, 0)
    lag = delay if np.isscalar(delay) else delay[idx]
    hidden = idx[:, :, None] + lag > (starts - 1)[:, None, None]
    hist = np.where(hidden, np.nan, values[idx])
    preds, fallback = predict(hist)
    truth = values[starts[:, None] + np.arange(24)]
    return preds, truth, int(np.isnan(hist).sum()), fallback


def replay(values, starts, delay):
    a = np.asarray(delay)
    if a.shape not in [(), values.shape] or not np.isfinite(a).all() or a.min() < 0:
        raise ValueError("Delays must be finite nonnegative hours with matching dimensions.")
    if len(starts) == 0 or min(starts) < HISTORY or max(starts) + 24 > len(values):
        raise ValueError("Forecast window outside input data.")
    loss = np.zeros((len(LABELS), values.shape[1]))
    lead = np.zeros((len(LABELS), 24))
    daily = np.empty((len(LABELS), len(starts)))
    size = max(1, 500_000 // (HISTORY * values.shape[1]))
    late = fallback = 0
    for j in range(0, len(starts), size):
        part = starts[j:j+size]
        preds, truth, unseen, missing = batch(values, part, delay)
        late += unseen
        fallback += missing
        for m, pred in enumerate(preds):
            e = np.abs(truth - pred)
            loss[m] += e.sum(axis=(0, 1))
            lead[m] += e.sum(axis=(0, 2))
            daily[m, j:j+len(part)] = e.mean(axis=(1, 2))
    return Replay(loss / (24 * len(starts)), lead / (values.shape[1] * len(starts)), daily, late, fallback)


def sign(x):
    return 1 if x > EPS else -1 if x < -EPS else 0


def repair(base, live):
    """base/live are per-meter MAE(A)-MAE(B). Never discard a target."""
    n = len(base)
    before = math.fsum(base) / n
    after = math.fsum(live) / n
    res = dict(base=before, live=after, fixed=after, ids=[], state="same")
    if not sign(before) or not sign(after):
        res["state"] = "tie"
    elif sign(before) != sign(after):
        res["state"] = "flip"
        gain = sign(before) * (base - live)
        for i in np.argsort(-gain, kind="stable"):
            if gain[i] <= 0:
                break
            res["ids"].append(int(i))
            res["fixed"] = after + sign(before) * math.fsum(gain[res["ids"]]) / n
            if sign(res["fixed"]) == sign(before):
                break
        if sign(res["fixed"]) != sign(before):
            raise ArithmeticError("Could not verify the minimum intervention numerically.")
    return res


def verify(values, starts, ontime, live, a, b, result):
    # Independent-column models permit a compact physical replay of repaired channels.
    ids = result["ids"]
    if not ids:
        return
    rerun = replay(values[:, ids], starts, 0)
    np.testing.assert_allclose(rerun.losses, ontime.losses[:, ids], rtol=1e-11, atol=1e-11)
    mixed = live.losses.copy()
    mixed[:, ids] = rerun.losses
    gap = math.fsum(mixed[a] - mixed[b]) / mixed.shape[1]
    if not math.isclose(gap, result["fixed"], rel_tol=1e-9, abs_tol=1e-10) or sign(gap) != sign(result["base"]):
        raise ArithmeticError("Replaying the intervention did not reproduce the decision.")
    result["fixed"] = gap


def events(stamps, values):
    """Completed runs of identical multichannel readings. No causal diagnosis."""
    same = np.all(values[1:] == values[:-1], axis=1)
    edges = np.flatnonzero(np.diff(np.r_[False, same, False])).reshape(-1, 2)
    found = []
    for start, end in edges:
        if end - start + 1 < 6:
            continue
        date = str(stamps[start])[:13].replace("T", " ") + ":00"
        length = int(end - start + 1)
        # Compare only already closed events, by duration, hour and day of month.
        def distance(prev):
            return abs(length - prev["hours"]) + 0.5 * abs(int(date[11:13])-int(prev["start"][11:13])) + 6 * (date[8:10] != prev["start"][8:10])
        near = min(reversed(found), key=distance, default=None)
        found.append(dict(start=date, hours=length, previous=near["start"] if near else None,
                          open=bool(end == len(values)-1), row=int(start+2)))
    return found


def run(path, days=90, delay_path=None):
    stamps, names, values = read(path)
    starts = schedule(stamps, days)
    scenarios = [(str(h), h) for h in DELAYS]
    if delay_path:
        ts, cols, delays = read(delay_path)
        if not np.array_equal(stamps, ts) or names != cols:
            raise ValueError("Dates and channels in the delay file must match the measurements.")
        scenarios.append(("file", delays))
    data = dict(version=VERSION, file=Path(path).name, sha256=digest(path), names=names,
                delays=digest(delay_path) if delay_path else None, labels=LABELS,
                dates=[str(stamps[t])[:10] for t in starts], cases=days*24*len(names),
                events=events(stamps, values), scenarios={})
    base = replay(values, starts, 0)
    for key, delay in scenarios:
        curr = base if key == "0" else replay(values, starts, delay)
        pairs = {}
        for a, b in combinations(range(len(LABELS)), 2):
            item = repair(base.losses[a]-base.losses[b], curr.losses[a]-curr.losses[b])
            verify(values, starts, base, curr, a, b, item)
            pairs[f"{a}-{b}"] = item
        data["scenarios"][key] = dict(
            pairs=pairs, losses=curr.losses.tolist(), mean=curr.losses.mean(axis=1).tolist(),
            leads=curr.leads.tolist(), daily=curr.daily.tolist(), late=curr.late, fallback=curr.fallback)
    return data
