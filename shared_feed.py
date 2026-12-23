"""Compare a shared feed's clock with item clocks under the same lost reply."""
import argparse
from bisect import bisect_left
from hashlib import sha256
from itertools import combinations
import json
import math
from pathlib import Path

from poll_guard import advance, audit, prepare, should_poll

# Exhaustive search is for short diagnostic windows. Longer logs still get
# paired replays and a lower bound from individually indispensable requests.
EXACT_SLOTS = 16


def compile_trace(rows, expected, limit):
    clocks = [dict(row, measured=row.get("published")) if isinstance(row, dict) else row
              for row in rows]
    step, ends, offers = prepare(clocks, expected)
    cohorts = [row["cohort"] for row in rows if "cohort" in row]
    if len(cohorts) != 1 or not isinstance(cohorts[0], list) or not cohorts[0]:
        raise ValueError("Supply one nonempty cohort array.")
    ids = cohorts[0]
    if any(not isinstance(k, str) or not k for k in ids) or len(set(ids)) != len(ids):
        raise ValueError("Cohort IDs must be unique nonempty strings.")
    width = len(ids)
    if not math.isfinite(limit) or limit < 0:
        raise ValueError("Supply a nonnegative finite age limit.")
    if not any(offer is not None for offer in offers):
        raise ValueError("No valid file timestamps. Supply published in seconds.")
    masks = []
    seen = set()
    for i, row in enumerate(rows):
        reports = row.get("reports", {})
        if not isinstance(reports, dict):
            raise ValueError(f"Bad reports object in slot {i+1}.")
        received = row["received"]
        if reports and (received is None or str(row["status"]) != "200"):
            raise ValueError(f"Reports without a successful receipt in slot {i+1}.")
        due = len(ends) if received is None else bisect_left(ends, received, lo=i)
        # Low bits are early deadlines. Each deadline contains one bit per item.
        packed = bytearray((width * len(ends) + 7) // 8)
        for j, key in enumerate(ids):
            t = reports.get(key)
            if t is None:
                continue
            if type(t) not in (int, float) or not 0 <= t <= received:
                raise ValueError(f"Invalid item timestamp in slot {i+1}.")
            seen.add(key)
            for d in range(due, len(ends)):
                if ends[d] - t > limit:
                    break
                bit = width*d+j
                packed[bit//8] |= 1 << (bit % 8)
        masks.append(int.from_bytes(packed, "little"))
    if not seen:
        raise ValueError("No reports matched the cohort.")
    return clocks, step, ends, offers, ids, masks


def coverage(masks, slots):
    one = two = 0
    for i in slots:
        two |= one & masks[i]
        one |= masks[i]
    return one, two


def witness(bits, width):
    if not bits:
        return None
    index = (bits & -bits).bit_length()-1
    d, item = divmod(index, width)
    return dict(deadline=d+1, item=item+1)


def indispensable(masks, width):
    # With one or two eligible replies, every one of them is required.
    one = two = three = 0
    for m in masks:
        three |= two & m
        two |= one & m
        one |= m
    result = []
    for i, m in enumerate(masks):
        critical = m & ~three
        if not critical:
            continue
        unique = m & ~two
        choices = unique or critical
        cell = choices & -choices
        erase = next((j+1 for j, other in enumerate(masks) if j != i and other & cell), None)
        result.append(dict(slot=i+1, cells=critical.bit_count(), unique=unique.bit_count(), lost_reply=erase,
                           **witness(cell, width)))
    return result


def fixed_score(masks, slots, dense, width):
    one, two = coverage(masks, slots)
    missing = dense[0] & ~one
    # Only cells with one retained reply and an alternative dense reply
    # can turn into new regressions on top of intact misses.
    exposed = dense[1] & one & ~two
    extra, loss = 0, None
    for i in slots:
        count = (exposed & masks[i]).bit_count()
        if count > extra:
            extra, loss = count, i
    # A fixed plan may omit slot one entirely. Its lost-path cost must
    # exclude that first deadline even when the erased slot comes later.
    worst = missing
    if loss is not None:
        trial = (missing | (exposed & masks[loss])) & ~((1 << width)-1)
        if trial.bit_count() > missing.bit_count():
            worst = trial
        else:
            loss = None
    return dict(calls=[i+1 for i in slots], intact=missing.bit_count(),
                worst=worst.bit_count(), lost_reply=loss+1 if loss is not None else None,
                example=witness(worst, width))


def frontier(masks, dense, width, startup=False):
    if len(masks) > EXACT_SLOTS:
        return None
    best = None
    result = []
    for size in range(len(masks)+1):
        if best is None or best["worst"]:
            for slots in combinations(range(len(masks)), size):
                if startup and slots[:2] != (0, 1):
                    continue
                trial = fixed_score(masks, slots, dense, width)
                # Enumeration already breaks ties by size, then lexicographic order.
                if best is None or (trial["worst"], trial["intact"]) < (best["worst"], best["intact"]):
                    best = trial
                if not best["worst"]:
                    break
        result.append(best)
    return result


def file_policy(ends, offers, limit, step, lost):
    state = (None, ())
    slots, fresh = [], []
    for i, end in enumerate(ends):
        call = should_poll(state[0], end, limit, step)
        if call:
            slots.append(i)
        state = advance(state, i, offers[i] if call and i != lost else None)
        fresh.append(state[0] is not None and end-state[0] <= limit)
    return slots, fresh


def item_history(masks, path, width):
    """One character per deadline, in the original cohort order."""
    lost = path["lost_reply"]
    full, _ = coverage(masks, (i for i in range(len(masks)) if i+1 != lost))
    chosen, _ = coverage(masks, (i-1 for i in path["calls"] if i != lost))
    cells = len(masks)*width
    baseline = full.to_bytes((cells+7)//8, "little")
    cached = chosen.to_bytes((cells+7)//8, "little")
    histories = []
    for j in range(width):
        states = []
        for i in range(j, cells, width):
            bit = 1 << (i % 8)
            if i < width and lost is not None:
                states.append("-")
            elif cached[i//8] & bit:
                states.append("F")
            elif baseline[i//8] & bit:
                states.append("A")
            else:
                states.append("S")
        histories.append("".join(states))
    return histories


def paired(ends, offers, limit, step, masks, width, lost):
    """The same missing response must be absent from both caches."""
    slots, fresh = file_policy(ends, offers, limit, step, lost)
    dense, _ = coverage(masks, (i for i in range(len(ends)) if i != lost))
    chosen, _ = coverage(masks, (i for i in slots if i != lost))
    block = (1 << width)-1
    first = 1 if lost is not None else 0
    missed = (dense & ~chosen) & ~(block if first else 0)
    timeline = []
    for d in range(len(ends)):
        old = width - ((dense >> (d*width)) & block).bit_count()
        stale = width - ((chosen >> (d*width)) & block).bit_count()
        timeline.append(dict(file_fresh=fresh[d], dense_stale=old, stale=stale, added=stale-old))
    impacted = 0
    for d in range(first, len(ends)):
        impacted |= (missed >> (width*d)) & block
    scored = timeline[first:]
    return dict(lost_reply=None if lost is None else lost+1, calls=[i+1 for i in slots],
                dense_stale=sum(x["dense_stale"] for x in scored),
                stale=sum(x["stale"] for x in scored),
                hidden=sum(x["stale"] for x in scored if x["file_fresh"]),
                added=missed.bit_count(), affected_items=impacted.bit_count(), example=witness(missed, width), timeline=timeline)


def shared_audit(rows, expected, limit, budget):
    clocks, step, ends, offers, ids, masks = compile_trace(rows, expected, limit)
    header = audit(clocks, expected, limit, budget)
    width = len(ids)
    dense = coverage(masks, range(expected))
    curve = frontier(masks, dense, width)
    required = indispensable(masks, width)
    intact = paired(ends, offers, limit, step, masks, width, None)
    worst = intact
    for lost in range(expected):
        branch = paired(ends, offers, limit, step, masks, width, lost)
        if branch["added"] > worst["added"]:
            worst = branch
    for path in (intact, worst):
        path["items"] = item_history(masks, path, width)
    minimum = next((k for k, row in enumerate(curve) if not row["worst"]), None) if curve else None
    if minimum is None and len(required) == expected:
        minimum = expected
    # Strict acceptance also checks dense misses on loss paths outside the
    # maximum incremental path. No dropped baseline failures can earn a pass.
    robust_dense = dense[1] | (dense[0] & ((1 << width)-1))
    at_risk = expected*width - robust_dense.bit_count()
    passed = header["guard"]["passed"] and not at_risk and not worst["added"]
    return dict(schema=1, slots=expected, items=width, cells=expected*width, step=step,
                max_age=limit, budget=budget, file_result=header["reason"],
                file_max_calls=header["guard"]["max_calls"], passed=passed,
                intact=intact, worst=worst, dense_at_risk=at_risk,
                required=required, frontier=curve, minimum_fixed=minimum,
                startup_frontier=frontier(masks, dense, width, startup=True),
                necessary_intact=sum(bool(r["unique"]) for r in required))


def main(argv=None):
    from shared_report import render

    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("trace", type=Path)
    p.add_argument("--expect", type=int, required=True)
    p.add_argument("--max-age", type=float, required=True)
    p.add_argument("--max-calls", type=int, required=True)
    p.add_argument("--output", type=Path, default=Path("reports"))
    args = p.parse_args(argv)
    try:
        raw = args.trace.read_bytes()
        rows = [json.loads(s) for s in raw.decode("utf-8-sig").splitlines() if s.strip()]
        result = shared_audit(rows, args.expect, args.max_age, args.max_calls)
        result["sha256"] = sha256(raw).hexdigest()
        outputs = [args.output/("Shared."+ext) for ext in ("json", "html")]
        if any(path.resolve() == args.trace.resolve() for path in outputs):
            p.error("Keep input and outputs separate.")
        args.output.mkdir(exist_ok=True, parents=True)
        outputs[0].write_text(json.dumps(result, indent=2, allow_nan=False), encoding="utf-8")
        outputs[1].write_text(render(result), encoding="utf-8")
    except (ValueError, OSError, OverflowError) as exc:
        p.error(str(exc))
    print("PASS" if result["passed"] else "BLOCK", "| file", result["file_result"],
          "| worst additional stale cells", result["worst"]["added"], "|", outputs[1])
    return 0 if result["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
