"""Recompute the historical source study and check the published fold summaries."""
import argparse
import json
import math
from pathlib import Path

from arrivals import audit_arrivals
from engine import digest
from sources import run_sources


REFERENCE = Path(__file__).with_name("docs") / "reference.json"


def summarize(data):
    rows = []
    for fold in data["folds"]:
        direct = fold["direct"]
        row = dict(start=fold["start"],
                   selected=[data["names"][i] for i in fold["selection"]["selected"]],
                   hits=direct["hits"], zero_test=direct["zero_test"],
                   zero_train=fold["selection"]["zero_train"],
                   scores=direct["means"], fleet=direct["fleet_mae_savings"])
        for key in ("peer", "pool"):
            row[key] = {k: fold[key][k] for k in ("incremental", "versus_own", "distinct_sources")}
        rows.append(row)
    return dict(sha256=data["sha256"], days=data["days"], folds=rows,
                passed={key: data[key]["passed"] for key in ("direct", "peer", "pool")})


def access_summary(data):
    return {k: v for k, v in data.items() if k not in ("file", "version")}


def compare(expected, actual, path="study"):
    if type(expected) is type(actual):
        if isinstance(expected, dict) and expected.keys() == actual.keys():
            for k in expected:
                compare(expected[k], actual[k], f"{path}.{k}")
            return
        if isinstance(expected, list) and len(expected) == len(actual):
            for i, (a, b) in enumerate(zip(expected, actual)):
                compare(a, b, f"{path}[{i}]")
            return
        if isinstance(expected, float) and math.isclose(expected, actual, rel_tol=1e-8, abs_tol=1e-8):
            return
        if expected == actual:
            return
    raise ValueError(f"Reproduction mismatch at {path}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("panel", type=Path, nargs="+")
    args = parser.parse_args()
    refs = json.loads(REFERENCE.read_text(encoding="utf-8"))
    access = json.loads(REFERENCE.with_name("access-reference.json").read_text(encoding="utf-8"))
    for path in args.panel:
        checksum = digest(path)
        if checksum == access["hourly"]["sha256"]:
            compare(access["hourly"], access_summary(audit_arrivals(path)), "AGWS")
            print("AGWS hourly replay and delivery sensitivity matched.")
            continue
        name = next((key for key, ref in refs.items() if checksum == ref["sha256"]), None)
        if name is None:
            parser.error(f"Unrecognized input SHA-256 for {path}. Use tkx.py --sources for new data.")
        expected = refs[name]
        data = run_sources(path, expected["days"])
        compare(expected, summarize(data), name)
        switches = data["switching"]
        compare(access["switching"][name], {k: v for k, v in switches.items() if k != "rows"}, name)
        print(f"{name} matched all {len(expected['folds'])} published folds.")


if __name__ == "__main__":
    main()
