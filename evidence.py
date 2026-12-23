"""Predeclared engineering checks. No population inference or data access."""
import numpy as np

FLOORS = {"direct": 0.01, "peer": 0.005}


def evidence(contrast, claim, selected=None):
    """Check one contrast per test block, with equal weight across blocks."""
    margin = np.asarray(contrast, dtype=float)
    if margin.ndim != 1 or not len(margin) or not np.isfinite(margin).all():
        raise ValueError("Expected a finite vector of fold contrasts.")
    if claim not in FLOORS:
        raise ValueError("Unknown claim.")
    if claim == "direct":
        chosen = np.asarray(selected, dtype=float)
        if chosen.shape != margin.shape or not np.isfinite(chosen).all():
            raise ValueError("Direct claims need a finite selected score in every fold.")
    checks = {
        "enough_folds": len(margin) >= 10,
        "consistent": int(np.sum(margin > 0)) * 10 >= 9 * len(margin),
        "size": float(margin.mean()) >= FLOORS[claim],
    }
    if claim == "direct":
        checks["positive_value"] = float(chosen.mean()) > 0
    return dict(mean=float(margin.mean()), positive=int(np.sum(margin > 0)),
                count=len(margin), floor=FLOORS[claim], checks=checks, passed=all(checks.values()))
