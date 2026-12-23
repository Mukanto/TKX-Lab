"""Small-trace reference check using literal response scans, separate from the fast replay."""
from pathlib import Path
import json
import argparse

from poll_guard import audit


def literal(rows, limit, plan, lost):
    """Rescan all previously requested replies at each scheduled time and deadline."""
    step = rows[1]["scheduled"]-rows[0]["scheduled"]
    sent = []
    ages = []

    def age(at, deadline):
        known = [rows[j-1]["measured"] for j in sent if j != lost and
                 rows[j-1]["measured"] is not None and rows[j-1]["received"] <= at]
        return deadline-max(known) if known else None

    for i, row in enumerate(rows):
        start = row["scheduled"]
        end = start+step
        before = age(start, end)
        if "stride" in plan:
            call = i == 0 or i % plan["stride"] == plan["phase"]
        else:
            call = before is None or before > limit-plan["reserve"]
        if call:
            sent.append(i+1)
        ages.append(age(end, end))
    return sent, ages


def verify(rows, limit, budget):
    d = audit(rows, len(rows), limit, budget)
    for p in [d["guard"], d["expiry"], *d["fixed"]]:
        paths = [literal(rows, limit, p, j) for j in range(len(rows)+1)]
        count = max(len(c) for c, _ in paths)
        assert count == p["max_calls"] == len(paths[p["cost_loss"] or 0][0])
        assert (count <= budget) == p["budget_ok"]
        worst = [paths[0][1][0]]
        for ages in list(zip(*(a for c, a in paths)))[1:]:
            worst.append(None if None in ages else max(ages))
        failures = [i+1 for i, a in enumerate(worst) if a is None or a > limit]
        assert p["failing_deadlines"] == failures
        assert p["passed"] == (not failures and count <= budget)
        assert p["worst_age"] == (max(worst) if None not in worst else None)
        assert p["worst_age"] == paths[p["lost_reply"] or 0][1][p["deadline"]-1]
        if "calls" in p:
            assert (p["calls"], p["intact_age"]) == paths[0]
            for k, (age, loss) in enumerate(p["worst_by_deadline"]):
                assert age == worst[k] == paths[loss or 0][1][k]
        if p["age_ok"]:
            assert count >= d["adaptive_floor"]
    assert d["fixed"][0]["age_ok"] == (d["minimum_fixed"]["calls"] is not None)
    return d


def sensitivity(rows):
    """Exploratory age sweep. Always retain the frozen 28-call budget."""
    for limit in (120, 150, 165, 180, 195, 210, 240):
        d = verify(rows, limit, 28)
        g, fixed = d["guard"], d["minimum_fixed"]["calls"]
        print(limit, g["max_calls"], g["worst_age"], g["passed"], len(fixed) if fixed else "-",
              d["certified_minimum"], sum(p["passed"] for p in d["fixed"]))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("log", type=Path, nargs="?", default=Path("examples/frequency.jsonl"))
    args = parser.parse_args()
    if not __debug__:
        parser.error("Verification requires enabled assertions.")
    rows = [json.loads(line) for line in args.log.read_text(encoding="utf-8-sig").splitlines()]
    if len(rows) != 48:
        parser.error("Expected exactly 48 slots for the K19 replication.")
    print("age_limit max_calls peak_age pass min_fixed certified passing_periodic")
    sensitivity(rows)
