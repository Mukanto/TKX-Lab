"""K02. Select a fixed budget of channels and measure their future benefit."""
from __future__ import annotations

import numpy as np

from engine import HISTORY, VERSION, digest, read, repair, schedule, sign
from decision import SEED, decide

LAGS = (12, 24, 48)
GAP = 4


def windows(stamps, days):
    """Return pairs of UTC midnight row indices; test periods never overlap."""
    if days < 1:
        raise ValueError("Windows must span at least one day.")
    end = int(schedule(stamps, 1)[0]) + 24
    size = days * 24
    first_allowed = HISTORY + GAP * 24 + 2 * size
    if first_allowed > end:
        raise ValueError(f"Need at least {28 + GAP + 2 * days} complete days.")
    return [(stop - 2 * size - GAP * 24, stop - size)
            for stop in reversed(range(end, first_allowed - 1, -size))]


def errors(values, start, days, lag):
    """Equivalent to engine.replay for complete data and constant lag below a week."""
    if lag not in (0, *LAGS) or start < HISTORY or start + days * 24 > len(values):
        raise ValueError("Unsupported window or latency.")
    rows = start + np.arange(days * 24)
    obs = values[rows]
    # At issue S-1, only rows <= S-1-lag are known. Same-hour fallback.
    src = rows - 24 * (1 + ((rows - start) % 24 + lag) // 24)
    daily = np.abs(values[src] - obs).mean(axis=0)
    weekly = np.abs(values[rows - 168] - obs).mean(axis=0)
    return daily - weekly


def top(x, count):
    return np.argsort(-x, kind="stable")[:count].tolist()


def freeze(volume, past, delayed, budget):
    """Only pre-cutoff arrays may enter this function."""
    if not 1 <= budget <= len(past):
        raise ValueError("Budget outside the channel count.")
    return dict(chosen=top(delayed - past, budget), volume=top(volume, budget),
                original=repair(past, delayed))


def score(plan, future, delayed):
    benefit = delayed - future
    n = len(benefit)
    k = len(plan["chosen"])
    hindsight = top(benefit, k)
    def gain(ids):
        return float(benefit[ids].sum() / n)
    past = plan["original"]
    base = float(future.mean())
    live = float(delayed.mean())
    fixed = live - gain(past["ids"])
    eligible = (past["state"] == "flip" and sign(base) == sign(past["base"])
                and sign(live) == sign(past["live"]))
    return dict(chosen=plan["chosen"], volume=plan["volume"], oracle=hindsight,
                gain=gain(plan["chosen"]), random=float(k * benefit.mean() / n),
                by_volume=gain(plan["volume"]), ceiling=gain(hindsight),
                hits=len(set(plan["chosen"]).intersection(hindsight)),
                old_set=past["ids"], restored=(sign(fixed) == sign(base)) if eligible else None,
                future_base=base, future_delayed=live, future_repaired=fixed)


def summarize(rows):
    k = len(rows[0]["chosen"])
    gains = np.array([r["gain"] for r in rows])
    decision = decide(gains, [r["random"] for r in rows], [r["by_volume"] for r in rows])
    return dict(**decision,
                avg_ceiling=float(np.mean([r["ceiling"] for r in rows])),
                hits=sum(r["hits"] for r in rows), slots=k*len(rows),
                old_sets=sum(bool(r["old_set"]) for r in rows),
                eligible=sum(r["restored"] is not None for r in rows),
                restored=sum(r["restored"] is True for r in rows))


def evaluate(stamps, names, values, days=90):
    periods = windows(stamps, days)
    budgets = [1, 5] if len(names) >= 5 else [1]
    def date(i):
        return str(stamps[i])[:10]
    result = dict(version=VERSION, names=names, days=days, gap=GAP, seed=SEED,
                  channels=len(names), tests=len(periods), results={})
    for lag in LAGS:
        groups = {k: [] for k in budgets}
        restricted = []
        for left, right in periods:
            volume = np.abs(values[left:left + 24*days]).mean(axis=0)
            past = errors(values, left, days, 0)
            late = errors(values, left, days, lag)
            frozen = {k: freeze(volume, past, late, k) for k in budgets}
            dates = dict(train=date(left), train_end=date(left+days*24-1), start=date(right),
                         end=date(right+days*24-1))
            ranked = top(volume, len(volume))
            pool = ranked[1:]
            if pool:
                available = np.sort(pool)
                chosen = int(available[np.argmax((late-past)[available])])
            baseline = errors(values, right, days, 0)
            delayed = errors(values, right, days, lag)
            for k in budgets:
                row = score(frozen[k], baseline, delayed)
                row.update(dates)
                groups[k].append(row)
            if pool:
                benefit = (delayed - baseline) / len(names)
                best = int(available[np.argmax(benefit[available])])
                restricted.append(dict(**dates, excluded=ranked[0],
                    chosen=[chosen], volume=[pool[0]], oracle=[best],
                    gain=float(benefit[chosen]), random=float(benefit[pool].mean()),
                    by_volume=float(benefit[pool[0]]), ceiling=float(benefit[best]),
                    hits=int(chosen == best), old_set=[], restored=None))
        for k, rows in groups.items():
            result["results"][f"{lag}-{k}"] = dict(summary=summarize(rows), rows=rows)
        if restricted:
            result["results"][f"{lag}-ex"] = dict(summary=summarize(restricted), rows=restricted)
    return result


def run_transfer(path, days=90):
    stamps, names, v = read(path)
    result = evaluate(stamps, names, v, days)
    result["file"] = path.name
    result["sha256"] = digest(path)
    return result
