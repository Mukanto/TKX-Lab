"""Prepare K07 panels from original, local files. See docs/K07-K08-design.md."""
import argparse
from pathlib import Path

import pandas as pd

from engine import digest


COUNTRIES = "AT BE CH DE DK ES HR HU IT NL PL PT SE SI".split()
WEATHER = ["Visibility", "DryBulbCelsius", "WetBulbCelsius", "DewPointCelsius",
           "RelativeHumidity", "WindSpeed", "StationPressure"]
SUFFIX = "_load_actual_entsoe_transparency"


def demand(path, through="2019"):
    frame = pd.read_csv(path, usecols=["utc_timestamp", *(c + SUFFIX for c in COUNTRIES)])
    starts = pd.to_datetime(frame.pop("utc_timestamp"), utc=True)
    frame.index = starts
    frame = frame.loc["2016":through].rename(columns=lambda s: s.removesuffix(SUFFIX))
    frame.index = frame.index + pd.Timedelta(hours=1)
    return frame[COUNTRIES]


def weather(path):
    frame = pd.read_csv(path, usecols=["date", *WEATHER])
    frame.index = pd.to_datetime(frame.pop("date"), format="%m/%d/%Y %H:%M", utc=True)
    return frame[WEATHER]


def prepare(panel, path, output):
    result = {"OPSD": demand, "WTH": weather}[panel](path)
    first = {"OPSD": "2016-01-01 01:00", "WTH": "2010-01-01 00:00"}[panel]
    expected = pd.date_range(first, periods=35064, freq="h", tz="UTC")
    if not result.index.equals(expected) or result.isna().any().any():
        raise ValueError("Unexpected coverage. Check the K07 input version.")
    output.mkdir(parents=True, exist_ok=True)
    target = output / f"{panel}.csv"
    result.to_csv(target, index_label="date", date_format="%Y-%m-%dT%H:%M:%SZ",
                  lineterminator="\n", mode="x")
    print(panel, digest(path), target, digest(target))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("panel", choices=["OPSD", "WTH"])
    parser.add_argument("path", type=Path)
    parser.add_argument("--output", type=Path, default=Path("reports/k07"))
    args = parser.parse_args()
    prepare(args.panel, args.path, args.output)
