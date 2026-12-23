"""Reproduce the short K20 and K21 audits from a local capture."""
import argparse
from collections import Counter
from itertools import combinations
import json
from pathlib import Path

from shared_feed import shared_audit
from verify_guard import verify, literal

CASES = {"goes": (12, 300, 7), "bikes": (12, 300, 7), "freq": (24, 180, 14)}


def burst(rows, limit):
    """Lose two successive attempted replies, retaining all earlier deliveries.

    Stress only after an intact startup. The scenario must contain both attempts.
    """
    step = rows[1]["scheduled"] - rows[0]["scheduled"]
    paths = []
    for start in range(1, len(rows)):
        sent, lost, kept, ages = [], [], [], []
        for i, row in enumerate(rows):
            end = row["scheduled"] + step

            def newest(at):
                return max((r["measured"] for r in kept if r["measured"] is not None
                            and r["received"] <= at), default=None)

            old = newest(row["scheduled"])
            if old is None or end - old > limit-step:
                sent.append(i+1)
                if i == start or len(lost) == 1:
                    lost.append(i+1)
                else:
                    kept.append(row)
            t = newest(end)
            ages.append(None if t is None else end-t)
        if len(lost) == 2:
            paths.append(dict(lost=lost, calls=len(sent),
                              misses=[j+1 for j, a in enumerate(ages) if a is None or a > limit]))
    return paths


def summarize(rows, expected, limit, budget):
    if len(rows) != expected or any(row["sent"] is None for row in rows):
        return dict(verdict="INCOMPLETE", slots=len(rows))
    r = verify(rows, limit, budget)
    g = r["guard"]
    times = {row["measured"] for row in rows if row["measured"] is not None}
    paths = burst(rows, limit)
    fixed = r["minimum_fixed"]["calls"]
    return dict(verdict=r["reason"] if len(times) >= 2 else "INCONCLUSIVE",
                slots=expected, valid=sum(row["measured"] is not None for row in rows),
                observations=len(times), max_age=limit, budget=budget, calls=len(g["calls"]),
                worst_calls=g["max_calls"], peak=g["worst_age"], at_risk=g["failing_deadlines"],
                fixed_calls=len(fixed) if fixed else None, floor=r["adaptive_floor"],
                certified=r["certified_minimum"],
                periodic_pass=[[p["stride"], p["phase"]] for p in r["fixed"] if p["passed"]],
                bursts=len(paths), burst_misses=sum(bool(p["misses"]) for p in paths),
                burst_example=next((p for p in paths if p["misses"]), None))


def check_shared(rows, limit, result):
    """Independently group cells by their eligible requests and rescan each path."""
    n = len(rows)
    if n > 16:
        raise ValueError("Exhaustive reference limited to 16 slots.")
    ids = next(row["cohort"] for row in rows if "cohort" in row)
    step = rows[1]["scheduled"]-rows[0]["scheduled"]
    clock = [dict(row, measured=row.get("published")) for row in rows]
    groups = Counter()
    later = Counter()
    for i in range(n):
        at = rows[i]["scheduled"] + step
        for item in ids:
            eligible = 0
            for j in range(i+1):
                row = rows[j]
                t = row.get("reports", {}).get(item)
                if t is not None and row["received"] <= at and at-t <= limit:
                    eligible |= 1 << j
            groups[eligible] += 1
            if i:
                later[eligible] += 1
    check_counts(clock, limit, groups, later, result)
    return dict(all=dict(groups), later=dict(later))


def check_counts(clock, limit, groups, later, result):
    n = len(clock)
    step = clock[1]["scheduled"]-clock[0]["scheduled"]
    assert sum(groups.values()) == result["cells"]
    assert sum(later.values()) == result["cells"]-result["items"]

    def added(keep, removed):
        universe = later if removed else groups
        return sum(count for mask, count in universe.items()
                   if mask & ~removed and not mask & keep & ~removed)

    losses = [0] + [1 << j for j in range(n)]
    # Each loss path has its own scored population.
    diffs = []
    for lost, removed in enumerate(losses):
        chosen, ages = literal(clock, limit, dict(reserve=step), lost)
        keep = sum(1 << (j-1) for j in chosen)
        diffs.append(added(keep, removed))
        if lost == 0:
            assert chosen == result["intact"]["calls"]
            assert groups[0] == result["intact"]["dense_stale"]
            assert diffs[0] == result["intact"]["added"]
            assert [a is not None and a <= limit for a in ages] == [
                row["file_fresh"] for row in result["intact"]["timeline"]]
    assert max(diffs) == result["worst"]["added"]
    best = startup = None
    for budget in range(n+1):
        for chosen in combinations(range(n), budget):
            keep = sum(1 << j for j in chosen)
            costs = [added(keep, removed) for removed in losses]
            score = (max(costs), costs[0], budget, [j+1 for j in chosen])
            if best is None or score < best:
                best = score
            if chosen[:2] == (0, 1) and (startup is None or score < startup):
                startup = score
        q = result["startup_frontier"][budget]
        assert startup == ((q["worst"], q["intact"], len(q["calls"]), q["calls"]) if q else None)
        p = result["frontier"][budget]
        assert best == (p["worst"], p["intact"], len(p["calls"]), p["calls"])
    assert sum(groups[1 << i] > 0 for i in range(n)) == result["necessary_intact"]


def timing(rows):
    """Relative measurement age at the deadline and first usable slot for each reply."""
    step = rows[1]["scheduled"]-rows[0]["scheduled"]
    deadlines = [r["scheduled"]+step for r in rows]
    return [None if r["measured"] is None else
            [deadlines[i]-r["measured"], next((j+1 for j in range(i, len(rows))
             if deadlines[j] >= r["received"]), len(rows)+1)]
            for i, r in enumerate(rows)]


def reconstruct(pairs, step):
    rows = []
    for i, pair in enumerate(pairs):
        t = 1000000+i*step
        rows.append(dict(scheduled=t, sent=t, status=200 if pair else "missing",
                         received=1000000+pair[1]*step if pair else None,
                         measured=t+step-pair[0] if pair else None))
    return rows


def reference(folder, scores):
    sample = {}
    for name in (*CASES, "file"):
        path = folder / (("bikes" if name == "file" else name)+".jsonl")
        rows = [json.loads(t) for t in path.read_text(encoding="utf-8").splitlines()]
        if name == "file":
            rows = [dict(r, measured=r.get("published")) for r in rows]
        sample[name] = dict(relative=timing(rows), result=scores[name])
    d = scores["shared"]
    sample["shared"] = {k: d[k] for k in ("cells", "items", "necessary_intact", "frontier", "startup_frontier")}
    for key in ("intact", "worst"):
        sample["shared"][key] = {k: d[key][k] for k in ("calls", "added", "dense_stale", "timeline")}
    sample["groups"] = scores["groups"]
    return sample


def published(path):
    sample = json.loads(path.read_text(encoding="utf-8"))
    for name in (*CASES, "file"):
        rows = reconstruct(sample[name]["relative"], 30 if name == "freq" else 60)
        args = CASES["bikes" if name == "file" else name]
        assert summarize(rows, *args) == sample[name]["result"], name
    groups = [Counter({int(k): v for k,v in sample["groups"][s].items()}) for s in ("all", "later")]
    check_counts(rows, 300, *groups, sample["shared"])


def run(folder):
    result = {}
    for name, args in CASES.items():
        rows = [json.loads(t) for t in (folder / (name+".jsonl")).read_text(encoding="utf-8").splitlines()]
        result[name] = summarize(rows, *args)
        if name == "bikes" and result[name]["verdict"] != "INCOMPLETE":
            if len({r["station"] for r in rows if r.get("station")}) != 1:
                result[name]["verdict"] = "INCONCLUSIVE"
            if any(r.get("published") for r in rows) and any(r.get("cohort") for r in rows):
                result["file"] = summarize([dict(r, measured=r.get("published")) for r in rows], *args)
                report = shared_audit(rows, *args)
                result["groups"] = check_shared(rows, args[1], report)
                result["shared"] = report
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path, nargs="?")
    args = parser.parse_args()
    if not __debug__:
        parser.error("Verification needs enabled assertions.")
    if args.folder:
        print(json.dumps(run(args.folder), indent=2, allow_nan=False))
    else:
        published(Path(__file__).parent / "docs" / "feed-reference.json")
        print("Verified the four published clock replays and every fixed budget.")
