"""Replay a polling change against a freshness contract. No network or dependencies."""
import argparse
from bisect import bisect_left
from hashlib import sha256
from heapq import heappush, heappop
import json
import math
from pathlib import Path


def should_poll(newest, deadline, max_age, reserve):
    """Use only a measurement already in the cache at decision time."""
    if not all(math.isfinite(x) and x >= 0 for x in (deadline, max_age, reserve)):
        raise ValueError("Use finite nonnegative time limits.")
    return newest is None or not 0 <= newest <= deadline or deadline - newest > max_age - reserve


def prepare(rows, expected):
    """Index arrivals by the first deadline at which the client can use them."""
    if type(expected) is not int or expected < 2 or len(rows) != expected:
        raise ValueError(f"Expected {expected} slots (at least two), found {len(rows)}.")
    ticks = []
    for slot, row in enumerate(rows, 1):
        if not isinstance(row, dict) or not {"scheduled", "sent", "received", "measured", "status"} <= row.keys():
            raise ValueError(f"Slot {slot} lacks request fields.")
        for key in ("scheduled", "sent", "received", "measured"):
            value = row[key]
            if value is None and key in ("received", "measured"):
                continue
            if type(value) not in (int, float) or not 0 <= value < 1e11:
                raise ValueError(f"Invalid {key} at slot {slot}. Record every send.")
        ticks.append(row["scheduled"])
    step = ticks[1] - ticks[0]
    if step <= 0 or any(b - a != step for a, b in zip(ticks, ticks[1:])):
        raise ValueError("Expected regular, increasing request times in seconds.")
    deadlines = ticks[1:] + [ticks[-1] + step]
    offers = []
    for i, (row, end) in enumerate(zip(rows, deadlines)):
        sent, received, measured = (row[k] for k in ("sent", "received", "measured"))
        if not ticks[i] <= sent < end or (received is not None and received < sent):
            raise ValueError(f"Invalid send or receive time at slot {i+1}.")
        if measured is None:
            offers.append(None)
        elif received is None or measured > received or str(row["status"]) != "200":
            raise ValueError(f"Invalid measurement at slot {i+1}.")
        else:
            offers.append((bisect_left(deadlines, received, lo=i), measured))
    return step, deadlines, offers


def advance(state, i, offer):
    newest, pending = state
    if offer is not None:
        pending += (offer,)
    future = []
    for due, measurement in pending:
        if due > i:
            future.append((due, measurement))
        elif newest is None or measurement > newest:
            newest = measurement
    return newest, tuple(future)


def summarize(ages, calls, max_age, budget):
    # Each age is the worst over all scored paths at this deadline.
    failures = [i+1 for i, (a, _) in enumerate(ages) if a is None or a > max_age]
    i = max(range(len(ages)), key=lambda j: (ages[j][0] is None, ages[j][0]))
    peak, lost = ages[i]
    count, cost_loss = calls
    return dict(age_ok=not failures, budget_ok=count <= budget, passed=not failures and count <= budget,
                worst_age=peak, deadline=i+1, lost_reply=lost, failing_deadlines=failures,
                max_calls=count, cost_loss=cost_loss)


def adaptive(deadlines, offers, max_age, budget, reserve):
    """Branch on each new loss from the intact path. Merge equal post-loss states."""
    intact = (None, ())
    calls = []
    normal = []
    branches = {}
    ages = []
    for i, (end, offer) in enumerate(zip(deadlines, offers)):
        after = {}

        def keep(state, count, lost):
            # Equal cache and in-flight replies imply identical future actions.
            if state not in after or count > after[state][0]:
                after[state] = count, lost

        for state, (count, lost) in branches.items():
            send = should_poll(state[0], end, max_age, reserve)
            keep(advance(state, i, offer if send else None), count + send, lost)
        send = should_poll(intact[0], end, max_age, reserve)
        if send:
            calls.append(i+1)
            if offer is not None:
                keep(advance(intact, i, None), len(calls), i+1)
        intact = advance(intact, i, offer if send else None)
        branches = after
        normal.append(None if intact[0] is None else end - intact[0])
        worst = intact[0]
        witness = None
        if i:  # The intact path alone is required on the first deadline.
            for (newest, _), (_, lost) in branches.items():
                if worst is not None and (newest is None or newest < worst):
                    worst, witness = newest, lost
        ages.append((None if worst is None else end - worst, witness))
    expensive = max(branches.values(), default=(0, None), key=lambda item: item[0])
    if expensive[0] <= len(calls):
        expensive = (len(calls), None)
    return dict(summarize(ages, expensive, max_age, budget), calls=calls, intact_age=normal,
                worst_by_deadline=ages, reserve=reserve)


def arrivals(offers):
    buckets = [[] for _ in offers]
    for i, offer in enumerate(offers):
        if offer is not None and offer[0] < len(offers):
            buckets[offer[0]].append((offer[1], i+1))
    return buckets


def periodic(deadlines, buckets, max_age, budget, stride, phase):
    """The two newest retained replies suffice for any one loss in a fixed plan."""
    latest = []
    ages = []
    count = 0
    for i, end in enumerate(deadlines):
        count += i == 0 or i % stride == phase
        latest.extend((m, slot) for m, slot in buckets[i] if slot == 1 or (slot-1) % stride == phase)
        latest = sorted(latest, reverse=True)[:2]
        if not latest:
            ages.append((None, None))
        elif not i:
            ages.append((end - latest[0][0], None))
        else:
            ages.append((end - latest[1][0] if len(latest) == 2 else None, latest[0][1]))
    return dict(summarize(ages, (count, None), max_age, budget), stride=stride, phase=phase)


def minimum_fixed(deadlines, buckets, max_age, robust=True):
    """Greedy interval cover. Single-cover pivots have disjoint candidate sets."""
    pivots = []
    available = []
    selected = []
    active = []
    for i, end in enumerate(deadlines):
        for m, slot in buckets[i]:
            heappush(available, (-m, slot))
        active = [m for m in active if end - m <= max_age]
        while len(active) < (2 if robust and i else 1):
            if not available or end + available[0][0] > max_age:
                return dict(calls=None, impossible_at=i+1)
            neg_m, slot = heappop(available)
            active.append(-neg_m)
            selected.append(slot)
            pivots.append(i+1)
    return dict(calls=sorted(selected), pivots=pivots, impossible_at=None)


def audit(rows, expected, max_age, budget):
    if not math.isfinite(max_age) or max_age < 0 or type(budget) is not int or not 0 <= budget <= expected:
        raise ValueError("Use a finite nonnegative age and a call budget between zero and the slot count.")
    step, deadlines, offers = prepare(rows, expected)
    buckets = arrivals(offers)
    single = minimum_fixed(deadlines, buckets, max_age, robust=False)
    floor = len(single["calls"]) + 1 if single["calls"] else None
    guard = adaptive(deadlines, offers, max_age, budget, step)
    fixed = [periodic(deadlines, buckets, max_age, budget, s, p)
             for s in (1, 2, 4, 8) for p in range(s)]
    if not fixed[0]["age_ok"]:
        reason = "TRACE_LIMIT"
    elif budget < floor:
        reason = "BUDGET_FLOOR"
    elif not guard["age_ok"]:
        reason = "RULE_AGE"
    elif not guard["budget_ok"]:
        reason = "RULE_COST"
    else:
        reason = "PASS"
    return dict(schema=1, reason=reason, slots=expected, step=step, max_age=max_age, budget=budget,
                first_deadline_protected=False,
                guard=guard, minimum_intact=single, adaptive_floor=floor,
                certified_minimum=guard['age_ok'] and guard['max_calls'] == floor,
                expiry=adaptive(deadlines, offers, max_age, budget, 0),
                fixed=fixed,
                minimum_fixed=minimum_fixed(deadlines, buckets, max_age))


def main(argv=None):
    from guard_report import render

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("trace", type=Path, help="Dense JSONL request log for one feed")
    parser.add_argument("--expect", required=True, type=int, help="Required number of scheduled sends")
    parser.add_argument("--max-age", required=True, type=float, help="Maximum acceptable measurement age in seconds")
    parser.add_argument("--max-calls", required=True, type=int, help="Call budget including any unsuccessful attempts")
    parser.add_argument("--output", type=Path, default=Path("reports"))
    args = parser.parse_args(argv)
    try:
        raw = args.trace.read_bytes()
        rows = [json.loads(s) for s in raw.decode("utf-8-sig").splitlines() if s.strip()]
        result = audit(rows, args.expect, args.max_age, args.max_calls)
        result["sha256"] = sha256(raw).hexdigest()
        paths = [args.output / ("Guard." + ext) for ext in ("json", "html")]
        if any(p.resolve() == args.trace.resolve() for p in paths):
            parser.error("Keep input and output separate.")
        args.output.mkdir(exist_ok=True, parents=True)
        _, ends, offers = prepare(rows, args.expect)
        relative = [None if r is None else (r[0], r[1] - ends[0]) for r in offers]
        page = render(result, [end - ends[0] for end in ends], relative)
        paths[0].write_text(json.dumps(result, indent=2, allow_nan=False), encoding="utf-8")
        paths[1].write_text(page, encoding="utf-8")
    except (ValueError, OSError, OverflowError) as error:
        parser.error(str(error))
    g = result["guard"]
    verdict = "PASS" if g["passed"] else "BLOCK"
    peak = "empty cache" if g["worst_age"] is None else f"{g['worst_age']:g}s"
    print(f"{verdict} on this trace | worst age {peak} | up to {g['max_calls']} calls | {paths[1]}")
    if not g["age_ok"]:
        print(f"Inspect deadline {g['deadline']}, lost reply {g['lost_reply'] or 'none'}.")
    if result["minimum_fixed"]["impossible_at"] is not None:
        print("Even full polling cannot meet this age contract.")
    elif result["adaptive_floor"] > args.max_calls:
        print("The call budget is below the minimum required by this trace.")
    if result["certified_minimum"]:
        print("No policy in this replay model can meet the age contract with fewer worst-case calls.")
    return 0 if g["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
