"""Optional K20 capture. Store timing fields only. No requests on import."""
import argparse
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime
import json
import math
from pathlib import Path
import time
from urllib.error import HTTPError
from urllib.request import urlopen

from observe_access import request as frequency

XRAY = "https://services.swpc.noaa.gov/json/goes/primary/xrays-6-hour.json"
BIKES = "https://gbfs.lyft.com/gbfs/1.1/bos/en/station_status.json"


def usable(value, received):
    return value if type(value) in (float, int) and 0 < value <= received else None


def decode(name, data, row, station):
    if name == "goes":
        times = []
        for item in data:
            if item["energy"] != "0.1-0.8nm":
                continue
            value = item.get("flux")
            if type(value) in (int, float) and math.isfinite(value) and value >= 0:
                tag = datetime.fromisoformat(item["time_tag"])
                if tag.tzinfo is not None and usable(tag.timestamp(), row["received"]):
                    times.append(tag.timestamp())
        row["measured"] = max(times, default=None)
        return None
    stations = data["data"]["stations"]
    reports = {str(s["station_id"]): usable(s.get("last_reported"), row["received"]) for s in stations}
    if len(stations) != len(reports):
        raise ValueError("Duplicate station")
    if station is None:
        row["cohort"] = sorted(str(s["station_id"]) for s in stations if s["is_installed"] and s["is_renting"])
        station = row["cohort"][0]
    row.update(station=station, measured=reports.get(station), reports=reports,
               published=usable(data.get("last_updated"), row["received"]), ttl=data.get("ttl"))
    return station


def collect(folder, start, name):
    station = None
    step = 30 if name == "freq" else 60
    with (folder / (name + ".jsonl")).open("x", encoding="utf-8", newline="\n") as f:
        for i in range(720 // step):
            tick = start + step*i
            time.sleep(max(0, tick-time.time()))
            row = dict(scheduled=tick, sent=None, received=None, status="skipped", measured=None)
            if name == "freq":
                row = frequency(i, tick)
                row.pop("frequency", None)
            elif time.time() < tick + step:
                row["sent"] = time.time()
                try:
                    with urlopen(XRAY if name == "goes" else BIKES, timeout=12) as response:
                        payload = response.read()
                        row.update(received=time.time(), status=str(response.status))
                        station = decode(name, json.loads(payload), row, station)
                except HTTPError as exc:
                    row.update(received=time.time(), status=str(exc.code))
                except (ValueError, OSError, KeyError, TypeError, IndexError) as exc:
                    row.update(error=type(exc).__name__, measured=None)
                    if row["received"] is None:
                        row["status"] = "failed"
            print(json.dumps(row, allow_nan=False), file=f, flush=True)
            if row["status"] in {"401", "403", "429"} or (row.get("ttl") or 0) > step:
                break


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    args = parser.parse_args()
    args.folder.mkdir(parents=True, exist_ok=False)
    start = (int(time.time()) // 30 + 1) * 30
    with ThreadPoolExecutor(max_workers=3) as pool:
        jobs = [pool.submit(collect, args.folder, start, name) for name in ("goes", "bikes", "freq")]
        for job in jobs:
            job.result()
