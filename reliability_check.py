"""K13. Extend OPSD without changing the source set or filling missing readings."""
import argparse
import json
from pathlib import Path

import numpy as np
import pandas as pd

from engine import digest
from external import COUNTRIES, demand
from sources import direct_test, plan, reliability, weeks
from transfer import windows


def common(values, start):
    rows = start + np.arange(90*24)
    if start < 48 or rows[-1] >= len(values):
        raise ValueError("Missing time range.")
    allowed = np.isfinite(values).all(axis=1)
    filtered = rows[allowed[rows] & allowed[rows-24] & allowed[rows-48]]
    if not len(filtered):
        raise ValueError("No complete hours.")
    return filtered


def extend(path):
    panel = demand(path, "2020")
    if not panel.index.equals(pd.date_range(panel.index[0], panel.index[-1], freq="h")):
        raise ValueError("Expected a complete time axis.")
    x = panel.to_numpy()
    start = panel.index.get_loc(pd.Timestamp("2020-01-01", tz="UTC"))
    stamps = panel.index.to_numpy(dtype="datetime64[s]")
    earlier = windows(stamps[:start], 90)
    prior = [plan(x[:left+2160], np.arange(left, left+2160), 5)["selected"]
             for left, _ in earlier[-2:]]
    folds = []
    for i in range(3):
        test_start = start + i*2160
        train_start = test_start - 94*24
        train = common(x[:train_start+2160], train_start)
        test = common(x, test_start)
        chosen = plan(x[:train_start+2160], train, 5)
        folds.append(dict(start=str(stamps[test_start])[:10], train_hours=len(train),
                          test_hours=len(test), selection=chosen, direct=direct_test(x, test, chosen),
                          weeks=weeks(x, test, test_start, 90, chosen)))
    return dict(sha256=digest(path), names=COUNTRIES, prior=prior, folds=folds,
                reliability=reliability(folds, prior))


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("path", type=Path)
    p.add_argument("--output", type=Path, default=Path("reports/OPSD2020.json"))
    args = p.parse_args()
    data = extend(args.path)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with args.output.open("x", encoding="utf-8") as f:
        json.dump(data, f, indent=2, allow_nan=False)
    print(args.output)
