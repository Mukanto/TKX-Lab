"""Direct and cross-target value of timely sources. See docs/K04-K05-design.md."""
from pathlib import Path

import numpy as np

from engine import VERSION, digest, read
from evidence import evidence
from transfer import windows

RIDGE = 0.01
LAGS = (48, 72, 168, 336)
BATCH = 32


def relative(slower, faster):
    """Symmetric gain. Two perfect forecasts supply no evidence of improvement."""
    total = slower + faster
    return np.divide(slower - faster, total, out=np.zeros_like(total, dtype=float),
                     where=total > 0)


def direct_losses(x, rows):
    actual = x[rows]
    late = np.abs(actual - x[rows - 48]).mean(axis=0)
    timely = np.abs(actual - x[rows - 24]).mean(axis=0)
    return late, timely


def ranked(scores, k):
    return np.argsort(-scores, kind="stable")[:k].tolist()


def plan(x, rows, k):
    late, timely = direct_losses(x, rows)
    ratios = relative(late, timely)
    sources = ranked(ratios.round(12), k)
    return {
        "selected": sources,
        "raw": ranked(late - timely, k),
        "volume": ranked(np.abs(x[rows]).mean(axis=0), k),
        "training_scores": ratios.tolist(), "daily_mae": timely.tolist(),
        "zero_train": int(np.sum(late + timely == 0)),
    }


def direct_test(x, rows, selection):
    late, timely = direct_losses(x, rows)
    scores = relative(late, timely)
    chosen = selection["selected"]
    best = ranked(scores.round(12), len(chosen))
    means = {key: float(scores[selection[key]].mean()) for key in ("selected", "raw", "volume")}
    savings = late - timely
    return {
        "means": {**means, "random": float(scores.mean()), "oracle": float(scores[best].mean())},
        "fleet_mae_savings": {key: float(savings[selection[key]].sum()/len(scores))
                              for key in ("selected", "raw", "volume")},
        "contrast": means["selected"] - max(means["raw"], means["volume"]),
        "hits": len(set(best).intersection(chosen)),
        "best": best, "test_scores": scores.tolist(), "daily_mae": timely.tolist(), "zero_test": int(np.sum(late+timely == 0)),
    }


def standardize(x):
    """Standardize over the training hours of each channel, retaining constants as zeros."""
    center = x.mean(axis=1, keepdims=True)
    scale = x.std(axis=1, keepdims=True)
    constant = np.ptp(x, axis=1, keepdims=True) == 0
    scale[constant] = 1.
    return center, scale, constant


def transform(x, stats):
    center, scale, constant = stats
    return np.where(constant, 0., (x - center) / scale)


def fit(features, y):
    """Independent ridge regressions, batched by target, with unpenalized means."""
    stats = standardize(features)
    design = transform(features, stats)
    xt = design.swapaxes(1, 2)
    intercept = y.mean(axis=1, keepdims=True)
    gram = xt @ design + np.eye(design.shape[2]) * RIDGE * design.shape[1]
    rhs = xt @ (y-intercept)[..., None]
    coef = np.linalg.solve(gram, rhs)
    return stats, intercept, coef


def predict(features, model):
    stats, intercept, coef = model
    return (transform(features, stats) @ coef)[..., 0] + intercept


def lagged(x, rows, ids, lags):
    return np.stack([x[rows[None, :] - lag, ids[:, None]] for lag in lags], axis=2)


def own_design(x, rows, ids):
    features = lagged(x, rows, ids, LAGS)
    # Only the phase within each cycle matters. Reduce before taking sin and cos.
    calendar = np.stack([fn(2*np.pi*(rows % period)/period)
                         for period in (24, 168) for fn in (np.sin, np.cos)], axis=1)
    return np.concatenate((features, np.broadcast_to(
        calendar, (len(ids), *calendar.shape))), axis=2)


def match(residuals, changes, excluded=None):
    """One training-only match per target. Source IDs are already in column order."""
    u = transform(residuals, standardize(residuals))
    v = transform(changes, standardize(changes))
    corr = (u @ v.T) / u.shape[1]
    scores = np.abs(corr).round(12)
    if excluded is not None:
        scores[excluded] = -np.inf
    indices = np.argmax(scores, axis=1)
    return indices, corr[np.arange(len(indices)), indices]


def fit_links(x, rows, targets, sources, changes=None):
    """Caller supplies a training prefix only. No future measurement enters matching."""
    own = own_design(x, rows, targets)
    y = x[rows[None, :], targets[:, None]]
    model_a = fit(own, y)
    residual = y - predict(own, model_a)
    if changes is None:
        changes = lagged(x, rows, sources, [24, 48])
    blocked = targets[:, None] == sources[None, :]
    if blocked.all(axis=1).any():
        raise ValueError("No source other than the target.")
    indices, corr = match(residual, changes[..., 0] - changes[..., 1], blocked)
    peers = sources[indices]
    combined = np.concatenate((own, lagged(x, rows, peers, [48, 72, 168, 24])), axis=2)
    models = (model_a, fit(combined[..., :-1], y), fit(combined, y))
    return peers, corr, models


def forecasts(x, rows, targets, peers, models):
    """Predict from lagged measurements. Targets are read only later by the scorer."""
    own = own_design(x, rows, targets)
    combined = np.concatenate((own, lagged(x, rows, peers, [48, 72, 168, 24])), axis=2)
    return [predict(f, m) for f, m in zip((own, combined[..., :-1], combined), models)]


def peer_test(x, train, test, selected, *, unrestricted=False):
    sources = np.array(sorted(selected))
    targets = np.setdiff1d(np.arange(x.shape[1]), sources)
    if unrestricted:
        sources = np.arange(x.shape[1])
    history = x[:train[-1]+1]
    changes = lagged(history, train, sources, [24, 48])
    edges = []
    for offset in range(0, len(targets), BATCH):
        ids = targets[offset:offset + BATCH]
        peers, corr, models = fit_links(history, train, ids, sources, changes)
        preds = forecasts(x, test, ids, peers, models)
        actual = x[test[None, :], ids[:, None]]
        a, b, c = [np.abs(pred - actual).mean(axis=1) for pred in preds]
        extra, whole = relative(b, c), relative(a, c)
        for i, target in enumerate(ids):
            edges.append(dict(target=int(target), source=int(peers[i]), train_corr=float(corr[i]),
                              own_mae=float(a[i]), stale_mae=float(b[i]), fresh_mae=float(c[i]),
                              incremental=float(extra[i]), versus_own=float(whole[i])))
    cb = float(np.mean([e["incremental"] for e in edges]))
    ca = float(np.mean([e["versus_own"] for e in edges]))
    return dict(incremental=cb, versus_own=ca, contrast=min(cb, ca), edges=edges,
                distinct_sources=len({e["source"] for e in edges}),
                zero_incremental=sum(e["stale_mae"]+e["fresh_mae"] == 0 for e in edges),
                zero_own=sum(e["own_mae"]+e["fresh_mae"] == 0 for e in edges))


def switching(folds):
    """Compare reranking to a frozen first list. Use stable order for equal sets."""
    initial = sorted(folds[0]["selection"]["selected"])
    previous = set(initial)
    rows = []
    for fold in folds[1:]:
        current = set(fold["selection"]["selected"])
        scores = fold["direct"]["test_scores"]
        fixed = sum(scores[i] for i in initial)
        rolling = sum(scores[i] for i in sorted(current))
        rows.append(dict(start=fold["start"], activated=sorted(current - previous),
                         advantage=(rolling - fixed) / len(initial)))
        previous = current
    activations = sum(len(row["activated"]) for row in rows)
    total = sum(row["advantage"] for row in rows)
    return dict(initial=initial, rows=rows, activations=activations,
                wins=sum(row["advantage"] > 0 for row in rows),
                ties=sum(row["advantage"] == 0 for row in rows),
                losses=sum(row["advantage"] < 0 for row in rows),
                mean=total/len(rows) if rows else None,
                break_even=total*len(initial)/activations if activations else None)


def weeks(x, rows, start, days, choice):
    blocks = []
    for week in range(days // 7):
        left = start + week*168
        subset = rows[(rows >= left) & (rows < left+168)]
        if not len(subset):
            blocks.append(dict(week=week+1, hours=0, slots=[]))
            continue
        late, timely = direct_losses(x, subset)
        scores = relative(late, timely)
        best = ranked(scores.round(12), len(choice["selected"]))
        slots = [dict(source=i, score=float(scores[i]), hit=i in best,
                      stress=bool(timely[i] > 1.25*choice["daily_mae"][i]))
                 for i in choice["selected"]]
        blocks.append(dict(week=week+1, hours=len(subset), slots=slots))
    return blocks


def reliability(folds, prior=()):
    """Label recurrence using selection lists only. Stress is a retrospective diagnostic."""
    history = [set(ids) for ids in prior[-2:]]
    rows, weekly = [], []
    for fold in folds:
        choice, direct = fold["selection"], fold["direct"]
        selected = choice["selected"]
        if len(history) >= 2:
            for block in fold["weeks"]:
                for slot in block["slots"]:
                    i = slot["source"]
                    weekly.append(dict(**slot, recurring=i in history[-1] and i in history[-2]))
            for i in selected:
                scores = [slot["score"] for b in fold["weeks"] for slot in b["slots"] if slot["source"] == i]
                rows.append(dict(weekly_losses=sum(v < 0 for v in scores), weeks=len(scores), start=fold["start"], source=i,
                                 recurring=i in history[-1] and i in history[-2],
                                 stress=direct["daily_mae"][i] > 1.25*choice["daily_mae"][i],
                                 hit=i in direct["best"], score=direct["test_scores"][i]))
        history.append(set(selected))

    def summary(group):
        n = len(group)
        hits = sum(r["hit"] for r in group)
        scores = [r["score"] for r in group]
        return dict(count=n, hits=hits, hit_rate=hits/n if n else None,
                    positive=sum(v > 0 for v in scores), negative=sum(v < 0 for v in scores),
                    mean=sum(scores)/n if n else None, worst=min(scores, default=None))

    groups = {}
    for key, label in ((True, "recurring"), (False, "other")):
        group = [r for r in rows if r["recurring"] == key]
        groups[label] = summary(group)
        groups[label+"_stress"] = summary([r for r in group if r["stress"]])
        groups[label+"_normal"] = summary([r for r in group if not r["stress"]])
    rates = [groups[k]["hit_rate"] for k in ("recurring", "other")]
    advantage = None if None in rates else rates[0] - rates[1]
    sources = {str(i): summary([r for r in rows if r["source"] == i])
               for i in sorted({r["source"] for r in rows})}
    weeks_summary = dict(all=summary(weekly),
                         stress=summary([r for r in weekly if r["stress"]]),
                         normal=summary([r for r in weekly if not r["stress"]]),
                         recurring=summary([r for r in weekly if r["recurring"]]),
                         other=summary([r for r in weekly if not r["recurring"]]))
    good = [r for r in rows if r["score"] > 0 and r["weeks"]]
    return dict(groups=groups, advantage=advantage, sources=sources, rows=rows,
                weeks=weeks_summary, positive_slots=len(good),
                with_reversals=sum(r["weekly_losses"] > 0 for r in good))


def evaluate(stamps, names, x, days=90):
    if len(names) < 2:
        raise ValueError("Cross-target analysis needs at least two channels.")
    k = 1 if len(names) < 10 else 5
    folds = []
    for left, right in windows(stamps, days):
        train = np.arange(left, left + days*24)
        test = np.arange(right, right + days*24)
        frozen = plan(x[:train[-1]+1], train, k)
        folds.append(dict(
            train=str(stamps[left])[:10], train_end=str(stamps[train[-1]])[:10],
            start=str(stamps[right])[:10], end=str(stamps[test[-1]])[:10],
            selection=frozen, direct=direct_test(x, test, frozen),
            weeks=weeks(x, test, right, days, frozen),
            peer=peer_test(x, train, test, frozen["selected"]),
            pool=peer_test(x, train, test, frozen["selected"], unrestricted=True)))
    means = {key: float(np.mean([r["direct"]["means"][key] for r in folds]))
             for key in folds[0]["direct"]["means"]}
    direct = evidence([r["direct"]["contrast"] for r in folds], "direct",
                      [r["direct"]["means"]["selected"] for r in folds])
    peer = evidence([r["peer"]["contrast"] for r in folds], "peer")
    pool = evidence([r["pool"]["contrast"] for r in folds], "peer")
    return dict(version=VERSION, names=names, days=days, budget=k, lag_hours=24, folds=folds,
                direct=direct, peer=peer, means=means, pool=pool, switching=switching(folds),
                reliability=reliability(folds),
                hits=sum(r["direct"]["hits"] for r in folds),
                incremental=float(np.mean([r["peer"]["incremental"] for r in folds])),
                versus_own=float(np.mean([r["peer"]["versus_own"] for r in folds])))


def run_sources(path, days=90):
    result = evaluate(*read(path), days)
    result.update(file=Path(path).name, sha256=digest(path))
    return result
