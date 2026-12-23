"""K02 decision logic with no data or filesystem access."""
import numpy as np

SEED = 20261223


def decide(gains, random, volume):
    gains = np.asarray(gains, dtype=float)
    if gains.ndim != 1 or not len(gains) or not np.isfinite(gains).all():
        raise ValueError("Expected finite gains for each period.")
    n = len(gains)
    draws = np.random.default_rng(SEED).integers(0, n, (10000, n))
    comparisons = {}
    for field, ref in (("random", random), ("by_volume", volume)):
        ref = np.asarray(ref, dtype=float)
        if ref.shape != gains.shape or not np.isfinite(ref).all():
            raise ValueError("A matched baseline is required for each period.")
        diff = gains - ref
        ci = np.percentile(diff[draws].mean(axis=1), [2.5, 97.5]).tolist() if n > 1 else None
        comparisons[field] = dict(mean=float(ref.mean()), delta=float(diff.mean()), ci=ci)
    positive = int((gains > 0).sum())
    supported = n > 1 and positive/n >= .7 and all(x["ci"][0] > 0 for x in comparisons.values())
    return dict(n=n, positive=positive, mean=float(gains.mean()), comparisons=comparisons,
                supported=bool(supported))
