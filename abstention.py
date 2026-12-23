"""K18: separate weekly rank risk from failure to improve a forecast."""
from collections import defaultdict
from fractions import Fraction

POLICIES = ("withhold", "accepted", "recurring", "all")
TARGETS = ("rank", "benefit")


def counts(rows, target):
    if target not in TARGETS:
        raise ValueError("Expected rank or benefit.")
    result = {p: {"issued": 0, "errors": 0, "withheld": len(rows)} for p in POLICIES}
    for row in rows:
        error = not row["hit"] if target == "rank" else row["score"] <= 0
        for p in ("all", "recurring", "accepted"):
            if p == "all" or row[p]:
                result[p]["issued"] += 1
                result[p]["errors"] += int(error)
                result[p]["withheld"] -= 1
    return result


def select(stats, cost):
    price = Fraction(str(cost))
    if not 0 <= price <= 1:
        raise ValueError("Withholding cost must be between zero and one.")

    def key(name):
        v = stats[name]
        return v["errors"] + price*v["withheld"], v["issued"]
    return min(POLICIES, key=key)


def envelope(stats):
    """Positive-width intervals, with a stated tie rule at intersections."""
    points = {Fraction(0), Fraction(1)}
    for a in stats.values():
        for b in stats.values():
            dx = a["withheld"] - b["withheld"]
            if dx:
                crossing = Fraction(b["errors"]-a["errors"], dx)
                if 0 < crossing < 1:
                    points.add(crossing)
    points = sorted(points)
    spans = []
    for lo, hi in zip(points, points[1:]):
        policy = select(stats, (lo+hi)/2)
        if spans and spans[-1]["policy"] == policy:
            spans[-1]["to"] = float(hi)
        else:
            spans.append({"policy": policy, "from": float(lo), "to": float(hi)})
    return spans


def replay(periods, cost):
    """Paired scoring. Each decision uses only the preceding three folds."""
    history, decisions = [], []
    selected = {"issued": 0, "errors": 0, "withheld": 0}
    n = full_errors = 0
    for period in periods:
        current = period["counts"]
        if period["weeks"] and len(history) == 3 and all(p["weeks"] >= 6 for p in history):
            earlier = {rule: {k: sum(p["counts"][rule][k] for p in history)
                              for k in current[rule]} for rule in POLICIES}
            policy = select(earlier, cost)
            decisions.append({"start": period["start"], "policy": policy})
            n += current["all"]["issued"]
            full_errors += current["all"]["errors"]
            for key in selected:
                selected[key] += current[policy][key]
        history = (history + [period])[-3:]
    return dict(decisions=decisions, totals=selected, count=n, full_errors=full_errors,
                loss=(selected["errors"]+cost*selected["withheld"])/n if n else None,
                all_loss=full_errors/n if n else None, withhold_loss=cost if n else None)


def analyze(folds, rows):
    grouped = defaultdict(list)
    for r in rows:
        grouped[r["start"]].append(r)
    result = {}
    for target in TARGETS:
        stats = counts(rows, target)
        periods = []
        for fold in folds:
            block = grouped[fold["start"]]
            periods.append(dict(start=fold["start"], weeks=len({r["week"] for r in block}),
                                counts=counts(block, target)))
        result[target] = dict(counts=stats, ranges=envelope(stats) if rows else [],
                              periods=periods, example=replay(periods, 0.25))
    return result
