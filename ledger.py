"""Reconstruct decisions for a fixed cohort from timestamped outcome revisions."""
import csv
from datetime import datetime, timezone
import math
from collections import defaultdict
from engine import digest, sign


def instant(s):
    d = datetime.fromisoformat(s)
    if d.tzinfo is None:
        raise ValueError("Include Z or a UTC offset.")
    return d.astimezone(timezone.utc)


def number(s):
    v = float(s)
    if not math.isfinite(v) or abs(v) > 1e100:
        raise ValueError("A finite number is required.")
    return v


def rows(path, required):
    with open(path, encoding="utf-8-sig", newline="") as file:
        reader = csv.DictReader(file)
        if not required <= set(reader.fieldnames or []) or len(set(reader.fieldnames)) != len(reader.fieldnames):
            raise ValueError(f"Expected unique headers including {sorted(required)}")
        for i, row in enumerate(reader, 2):
            if None in row or any(not (row[k] or "").strip() for k in required):
                raise ValueError(f"Missing field or extra column at row {i}.")
            yield i, row


def audit(forecasts, outcomes):
    # Fixed cohort. The first snapshot is at the last forecast's issue time.
    cohort = {}
    models = set()
    violations, unknown = [], []
    for i, r in rows(forecasts, {"series", "issued_at", "target_at", "model", "prediction"}):
        issued = instant(r["issued_at"])
        target = instant(r["target_at"])
        if issued >= target:
            violations.append([i, "Forecast issued at or after the target"])
        if not r.get("inputs_available_at"):
            unknown.append(i)
        elif instant(r["inputs_available_at"]) > issued:
            violations.append([i, "Latest input arrived after forecast issue"])
        key = (r["series"], target, issued)
        m = r["model"]
        forecasts_at = cohort.setdefault(key, {})
        if m in forecasts_at:
            raise ValueError(f"Duplicate forecast at row {i}.")
        forecasts_at[m] = number(r["prediction"])
        models.add(m)
    if len(models) != 2 or any(set(preds) != models for preds in cohort.values()):
        raise ValueError("Both models are required at each target and forecast origin.")
    a, b = sorted(models)
    cutoff = max(t[2] for t in cohort)
    links = defaultdict(list)
    for (series, target, issued), preds in cohort.items():
        links[series, target].append((preds[a], preds[b]))
    events = defaultdict(dict)
    seen = set()
    for i, r in rows(outcomes, {"series", "target_at", "available_at", "value"}):
        target = instant(r["target_at"])
        arrival = instant(r["available_at"])
        key = (r["series"], target)
        if arrival < target or (key, arrival) in seen or key not in links:
            raise ValueError(f"Early, duplicate or unmatched observation at row {i}.")
        seen.add((key, arrival))
        events[max(cutoff, arrival)][key, arrival] = (number(r["value"]), i)
    events[cutoff]
    history, current = [], {}
    pending, e1, e2 = len(cohort), 0.0, 0.0
    for when, changes in sorted(events.items()):
        updated = []
        for (key, arrived), (value, line) in sorted(changes.items(), key=lambda item: item[0][1]):
            old = current.get(key)
            if old is None:
                pending -= len(links[key])
            for pa, pb in links[key]:
                e1 += abs(pa-value) - (abs(pa-old) if old is not None else 0)
                e2 += abs(pb-value) - (abs(pb-old) if old is not None else 0)
            updated.append(dict(row=line, series=key[0], target=key[1].isoformat(), available=arrived.isoformat(),
                                previous=old, value=value))
            current[key] = value
        n = len(cohort) - pending
        winner = sign((e1-e2)/n) if n else 0
        state = ("VIOLATION" if violations else "UNVERIFIED" if unknown else
                 "PENDING" if pending else "TIE" if not winner else "COMPLETE")
        history.append(dict(time=when.isoformat(), pending=pending, observed=n, events=updated,
                            mae=[e1/n, e2/n] if n else None, status=state,
                            preferred=(a if winner < 0 else b) if state == "COMPLETE" else None))
    return dict(models=[a,b], total=len(cohort), violations=violations, unknown=unknown, history=history,
                input_sha256=[digest(forecasts), digest(outcomes)])
