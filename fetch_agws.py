"""Optional public Elexon AGWS download. Store original responses and local receipt metadata."""
import argparse
from datetime import datetime, timedelta, timezone
import hashlib
import json
from pathlib import Path
import time
from urllib.request import urlopen

URL = "https://data.elexon.co.uk/bmrs/api/v1/datasets/AGWS/stream"


def utc():
    return datetime.now(timezone.utc)


def stamp(dt):
    return dt.isoformat(timespec="seconds").replace("+00:00", "Z")


def fetch(folder, start, end):
    folder.mkdir(exist_ok=True, parents=True)
    path = folder / (start.strftime("%Y%m%dT%H%M%S") + "-" + end.strftime("%Y%m%dT%H%M%S") + ".json")
    if path.exists():
        raise FileExistsError(path)
    url = f"{URL}?publishDateTimeFrom={stamp(start)}&publishDateTimeTo={stamp(end)}"
    sent = utc()
    t = time.monotonic()
    with urlopen(url, timeout=60) as response:
        body = response.read()
        elapsed = time.monotonic() - t
        received = utc()
        server_date = response.headers.get("Date")
    items = json.loads(body)
    if not isinstance(items, list) or not items or any(i.get("dataset") != "AGWS" for i in items):
        raise ValueError("Unexpected AGWS response")
    meta = dict(url=url, sent=sent.isoformat(), received=received.isoformat(),
                server_date=server_date, seconds=elapsed, rows=len(items), bytes=len(body),
                sha256=hashlib.sha256(body).hexdigest())
    with path.open("xb") as f:
        f.write(body)
    with path.with_suffix(".meta").open("x", encoding="utf-8") as f:
        json.dump(meta, f, indent=2)
    print(path.name, len(items), len(body), round(elapsed, 3), flush=True)
    return items


def observe(folder):
    """Bounded sample around the next half hour, with a pre-boundary check."""
    now = utc()
    boundary = now.replace(minute=(now.minute // 30) * 30, second=0, microsecond=0) + timedelta(minutes=30)
    for offset in range(-5, 61, 5):
        time.sleep(max(0, (boundary + timedelta(seconds=offset) - utc()).total_seconds()))
        items = fetch(folder, boundary - timedelta(minutes=35), utc())
        if any(datetime.fromisoformat(r["publishTime"]) >= boundary for r in items):
            print("First local response containing a new publication", utc().isoformat())
            return
    print("No new publication observed in the sampling interval.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--observe", action="store_true", help="Sample the next UTC half-hour boundary for up to one minute")
    mode.add_argument("--holdout", action="store_true", help="January through November 2026 for K12")
    mode.add_argument("--recent", action="store_true", help="One request for the last six hours")
    args = parser.parse_args()
    if args.observe:
        observe(args.folder)
    elif args.recent:
        now = utc()
        fetch(args.folder, now - timedelta(hours=6), now)
    else:
        start = datetime(2025, 1, 1, tzinfo=timezone.utc)
        stop = datetime(2026, 1, 3, tzinfo=timezone.utc)
        if args.holdout:
            start = datetime(2026, 1, 1, tzinfo=timezone.utc)
            stop = datetime(2026, 12, 3, tzinfo=timezone.utc)
        while start < stop:
            end = min(start + timedelta(days=28), stop)
            fetch(args.folder, start, end)
            start = end
            if start < stop:
                time.sleep(1)
