"""Optional bounded Elexon FREQ observation. No network activity on import."""
import argparse
from datetime import datetime, timezone
import json
from pathlib import Path
import time
from urllib.error import HTTPError, URLError
from urllib.request import urlopen

URL = "https://data.elexon.co.uk/bmrs/api/v1/system/frequency"
STEP = 15
COUNT = 48


def timestamp(t):
    return datetime.fromtimestamp(t, timezone.utc).isoformat(timespec="milliseconds").replace("+00:00", "Z")


def request(slot, scheduled):
    record = dict(slot=slot, scheduled=scheduled, sent=None, received=None,
                  status="skipped", bytes=0, measured=None, frequency=None)
    if time.time() >= scheduled + STEP:
        return record
    query = f"?from={timestamp(scheduled-1500)}&to={timestamp(scheduled)}&format=json"
    record["sent"] = time.time()
    try:
        with urlopen(URL + query, timeout=9) as response:
            body = response.read()
            record.update(received=time.time(), status=str(response.status), bytes=len(body))
            items = json.loads(body)["data"]
            newest = max(items, key=lambda row: datetime.fromisoformat(row["measurementTime"]))
            measured = datetime.fromisoformat(newest["measurementTime"])
            if measured.tzinfo is None or measured.timestamp() > scheduled:
                raise ValueError("Unexpected measurement time")
            record.update(measured=measured.timestamp(), frequency=float(newest["frequency"]))
    except HTTPError as exc:
        record.update(status=str(exc.code), received=time.time())
    except (OSError, URLError, KeyError, ValueError, TypeError) as exc:
        record.update(status=type(exc).__name__, received=time.time())
    return record


def collect(path):
    first = (int(time.time()) // STEP + 1) * STEP
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("x", encoding="utf-8", newline="\n") as log:
        for i in range(COUNT):
            scheduled = first + STEP*i
            time.sleep(max(0, scheduled-time.time()))
            row = request(i, scheduled)
            print(json.dumps(row, allow_nan=False), file=log, flush=True)
            if row["status"] in {"429", "401", "403"}:
                break
    print(path)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("path", type=Path)
    collect(parser.parse_args().path)
