"""Recompute the historical source study and check the published fold summaries."""
import argparse
import json
import math
from pathlib import Path

from arrivals import audit_arrivals
from access import forecast_study
from reliability_check import extend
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


def forecast_summary(data):
    fields = ("train_frontier", "test_frontier", "selected", "test_best", "regret",
              "monthly_wins", "stable", "penalty")
    summary = {k: data[k] for k in fields}
    for role in ("selection", "evaluation"):
        block = data[role]
        summary[role] = {k: block[k] for k in ("sha256", "names", "overall")}
    later = data["evaluation"]
    summary["extra_delay"] = later["extra_delay"]
    summary["without_early_months"] = later["without_early_months"]
    summary["months"] = [[m["month"], m["observed"], m["scheduled"],
                          *[p["error"] for p in m["plans"].values()]] for m in later["months"]]
    return summary


def reliability_summary(data):
    d = data["reliability"]
    return {k: d[k] for k in ("advantage", "groups", "weeks", "with_reversals", "positive_slots")}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("panel", type=Path, nargs="*")
    parser.add_argument("--forecast", type=Path, nargs=2, metavar=("PRIOR", "LATER"))
    parser.add_argument("--opsd", type=Path, help="Raw OPSD file for the 2020 reliability check")
    args = parser.parse_args()
    if not (args.panel or args.forecast or args.opsd):
        parser.error("Choose at least one input.")
    new = json.loads(REFERENCE.with_name("policy-reference.json").read_text(encoding="utf-8"))
    if args.forecast:
        compare(new["forecast"], forecast_summary(forecast_study(*args.forecast, daily_sources=["Solar"])))
        print("K12 forecast and cost comparisons matched.")
    if args.opsd:
        extension = extend(args.opsd)
        compare(new["extension_sha256"], extension["sha256"])
        compare(new["OPSD2020"], reliability_summary(extension))
        print("K13 and K14 matched for OPSD 2020.")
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
        compare(new[name], reliability_summary(data), name)
        switches = data["switching"]
        compare(access["switching"][name], {k: v for k, v in switches.items() if k != "rows"}, name)
        print(f"{name} matched all {len(expected['folds'])} published folds.")


if __name__ == "__main__":
    main()
