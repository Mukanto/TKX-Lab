"""Convert archived Elexon releases to an offline hourly arrival log."""
import argparse
import hashlib
import json
from pathlib import Path
from statistics import median

import pandas as pd

from arrivals import first_releases, minutes


TYPES = {"Solar", "Wind Onshore", "Wind Offshore"}


def hourly(events):
    """Require both half hours. Never use the second value before its publication."""
    if not events.time.dt.floor("30min").equals(events.time):
        raise ValueError("Expected aligned half-hour ends.")
    grouped = events.groupby([events.time.dt.ceil("h").rename("end"), "source"])
    out = grouped.agg(value=("value", "mean"), count=("time", "size"),
                      available_at=("available_at", "max"))
    return out[out["count"] == 2].drop(columns="count").reset_index().rename(columns={"end": "time"})


def prepare(folder):
    rows, receipts = [], []
    for file in sorted(folder.glob("*.json")):
        body = file.read_bytes()
        meta = json.loads(file.with_suffix(".meta").read_text(encoding="utf-8"))
        if hashlib.sha256(body).hexdigest() != meta["sha256"]:
            raise ValueError(f"Changed download {file.name}")
        receipts.append(meta)
        rows.extend(json.loads(body))
    if len(receipts) != 14:
        raise ValueError("Expected all 14 historical responses.")
    data = pd.DataFrame(rows)
    if set(data.psrType) != TYPES or set(data.dataset) != {"AGWS"}:
        raise ValueError("Unexpected generation types or dataset.")
    start = pd.to_datetime(data.startTime, utc=True, format="ISO8601")
    data["time"] = (start + pd.Timedelta(minutes=30)).astype(str)
    selected = data[start.dt.year == 2025].rename(
        columns={"quantity": "value", "psrType": "source", "publishTime": "available_at"})
    events, later = first_releases(selected)
    log = hourly(events)
    delay = events.available_at - events.time
    summary = dict(requests=len(receipts), response_bytes=sum(m["bytes"] for m in receipts),
                   median_request_seconds=median(m["seconds"] for m in receipts),
                   downloaded_rows=len(rows), in_year=len(selected), first=len(events),
                   later=later, missing_half_hours=365*48*3-len(events),
                   missing_hours=365*24*3-len(log), minutes=minutes(delay),
                   over_24h=int((delay > pd.Timedelta(hours=24)).sum()),
                   max_delay_end=events.loc[delay.idxmax(), "time"].isoformat())
    return log, summary


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("folder", type=Path)
    p.add_argument("--output", type=Path, default=Path("reports/agws"))
    args = p.parse_args()
    log, stats = prepare(args.folder)
    args.output.mkdir(exist_ok=True, parents=True)
    log.to_csv(args.output / "hourly.csv", mode="x", index=False, lineterminator="\n")
    with (args.output / "coverage.json").open("x", encoding="utf-8") as f:
        json.dump(stats, f, indent=2, allow_nan=False)
    print(json.dumps(stats, indent=2))
