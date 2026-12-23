"""K16/K17. Frozen weekly rank replication and selective prediction audit."""
from pathlib import Path

import numpy as np

from abstention import analyze
from engine import VERSION, digest, read
from sources import plan, weeks
from transfer import windows
from weekly_data import read_archive

DAY = 24
SIZE = 90*DAY


def eligibility(x):
    ok = np.isfinite(x).all(axis=1)
    return np.flatnonzero(ok & np.roll(ok, 24) & np.roll(ok, 48) & (np.arange(len(x)) >= 48))


def screen(history, left, prior, budget):
    """Only measurements through training end and the last two training lists are visible."""
    end = left + SIZE
    x = history[left-48:end]
    valid = eligibility(x)
    if len(valid) < SIZE//2:
        return None, [], len(valid)
    selection = plan(x, valid, budget)
    if len(prior) < 2:
        return selection, [], len(valid)
    halves = [valid[valid < 48+SIZE//2], valid[valid >= 48+SIZE//2]]
    half_plans = [plan(x, subset, budget) if len(subset) >= SIZE//4 else None for subset in halves]
    labels = []
    for i in selection["selected"]:
        recurring = all(i in ids for ids in prior[-2:])
        reasons = [] if recurring else ["not recurring"]
        if selection["training_scores"][i] <= 0:
            reasons.append("nonpositive training gain")
        for name, half in zip(("first", "second"), half_plans):
            if half is None:
                reasons.append(name+" half sparse")
            elif half["training_scores"][i] <= 0:
                reasons.append(name+" half nonpositive")
            elif i not in half["selected"]:
                reasons.append(name+" half rank dropped")
        labels.append(dict(source=i, recurring=recurring, reasons=reasons, accepted=not reasons))
    return selection, labels, len(valid)


def summarize(rows):
    n = len(rows)
    hits = sum(row["hit"] for row in rows)
    scores = [row["score"] for row in rows]
    positive = sum(s > 0 for s in scores)
    return dict(count=n, periods=len({r["start"] for r in rows}), hits=hits,
                positive=positive, negative=sum(s < 0 for s in scores),
                miss_rate=(n-hits)/n if n else None, nonpositive=(n-positive)/n if n else None,
                mean=sum(scores)/n if n else None)


def difference(rows):
    a, b = (summarize([r for r in rows if r["recurring"] == tag]) for tag in (True, False))
    if a["count"] and b["count"]:
        return b["miss_rate"]-a["miss_rate"]
    return None


def assess(rows):
    groups = {"all": summarize(rows)}
    for key, opposite in (("recurring", "other"), ("accepted", "withheld")):
        for name, flag in ((key, True), (opposite, False)):
            groups[name] = summarize([r for r in rows if r[key] == flag])
    gap = difference(rows)
    supported = min(groups[k]["periods"] for k in ("recurring", "other")) >= 3
    gaps = [difference([r for r in rows if r["start"] != d]) for d in sorted({r["start"] for r in rows})]
    valid = [x for x in gaps if x is not None]
    all_rows, kept = groups["all"], groups["accepted"]
    coverage = kept["count"]/len(rows) if rows else None
    checks = dict(coverage=bool(rows) and kept["count"]*5 >= len(rows), periods=kept["periods"] >= 3,
                  lower_miss=bool(kept["count"]) and
                  20*(kept["hits"]*len(rows)-all_rows["hits"]*kept["count"]) >= len(rows)*kept["count"],
                  no_more_harm=bool(kept["count"]) and kept["nonpositive"] <= all_rows["nonpositive"])
    return dict(groups=groups, gap=gap, leave_one_out=[min(valid),max(valid)] if valid else None,
                undefined_omissions=len(gaps)-len(valid),
                recurrence="inconclusive" if not supported else "supported" if gap > 0 else "contradicted",
                coverage=coverage, checks=checks, qualified=all(checks.values()))


def evaluate(stamps, names, x):
    if len(names) < 2:
        raise ValueError("Weekly comparisons need at least two sources.")
    k = 1 if len(names) < 10 else 5
    rows, folds, prior = [], [], []
    usable = eligibility(x)
    for left, right in windows(stamps, 90):
        start = str(stamps[right])[:10]
        selection, labels, count = screen(x[:left+SIZE], left, prior, k)
        fold = dict(start=start, training_hours=count, labels=labels, selected=[], weeks=[])
        folds.append(fold)
        if selection is None:
            prior.clear()
            fold["status"] = "sparse training"
            continue
        fold["selected"] = selection["selected"]
        prior.append(selection["selected"])
        if not labels:
            fold["status"] = "history needed"
            continue
        fold["status"] = "screened"
        tags = {d["source"]: d for d in labels}
        subset = usable[(usable >= right) & (usable < right+SIZE)]
        for block in weeks(x, subset, right, 90, selection):
            fold["weeks"].append(block["hours"])
            if block["hours"] < 84:
                continue
            for slot in block["slots"]:
                label = tags[slot["source"]]
                rows.append(dict(**slot, start=start, week=block["week"],
                                 accepted=label["accepted"], recurring=label["recurring"]))
    return dict(version=VERSION, names=names, budget=k, folds=folds, rows=rows,
                summary=assess(rows), policies=analyze(folds, rows), hours=len(stamps), missing=int(np.isnan(x).sum()))


def run(path):
    path = Path(path)
    if path.suffix.lower() == ".zip":
        title, t, names, x = read_archive(path)
    else:
        title = path.name
        t, names, x = read(path, allow_missing=True)
    result = evaluate(t, names, x)
    scored = [f["start"] for f in result["folds"] if any(h >= 84 for h in f["weeks"])]
    return dict(result, title=title, sha256=digest(path), scored_dates=scored,
                archive=path.suffix.lower() == ".zip")


def snapshot(data):
    folds = data["folds"]
    periods = [f for f in folds if f["status"] == "screened"]
    return dict(title=data["title"], channels=len(data["names"]), hours=data["hours"],
                folds=len(folds), screened=len(periods),
                sparse=sum(f["status"] == "sparse training" for f in folds),
                eligible_weeks=sum(h >= 84 for f in periods for h in f["weeks"]),
                summary=data["summary"],
                policies={key: {k: v for k, v in value.items() if k != "periods"}
                          for key, value in data["policies"].items()})
