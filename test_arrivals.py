import json
from pathlib import Path
from unittest.mock import patch
import tempfile
from unittest import TestCase

import numpy as np
import pandas as pd

from agws import hourly
from arrivals import (arrival_report, audit_arrivals, daily, evaluate, first_releases,
                      poll_at)
from desktop import command
from fetch_agws import fetch, utc
import tkx


def sample(hours=24*32):
    index = pd.date_range("2025-01-01", periods=hours, tz="UTC", freq="h")
    return pd.DataFrame(dict(time=index.astype(str), source="A", value=np.arange(hours),
                             available_at=(index + pd.Timedelta(minutes=5)).astype(str)))


class ArrivalTests(TestCase):
    def test_revisions_never_replace_first(self):
        frame = sample(2)
        correction = frame.iloc[[0]].copy()
        correction["value"] = -555
        correction["available_at"] = "2025-02-01T00:00:00Z"
        first, later = first_releases(pd.concat([correction, frame, frame]))
        self.assertEqual(first.value.tolist(), [0, 1])
        self.assertEqual(later, 1)

    def test_ambiguous_arrival_rejected(self):
        f = sample(1)
        with self.assertRaises(ValueError):
            first_releases(pd.concat([f, f.assign(value=999)]))

    def test_invalid_timing_or_values(self):
        for key, value in (("time", "2025-01-01 00:00:00"), ("source", " "),
                           ("available_at", "2024-12-31T23:59:59Z"), ("value", "inf")):
            with self.assertRaises(ValueError):
                first_releases(sample(1).assign(**{key: value}))

    def test_half_hour_requires_both_and_waits_for_last(self):
        f = sample(3)
        f["time"] = ["2025-01-01T00:30Z", "2025-01-01T01:00Z", "2025-01-01T02:00Z"]
        f["available_at"] = ["2025-01-01T03:34Z", "2025-01-01T02:03Z", "2025-01-01T03:34Z"]
        out = hourly(first_releases(f)[0])
        self.assertEqual(out.value.tolist(), [.5])
        self.assertEqual(out.time.iloc[0], pd.Timestamp("2025-01-01T01:00Z"))
        self.assertEqual(out.available_at.iloc[0], pd.Timestamp("2025-01-01T03:34Z"))

    def test_poll_boundaries_and_nat(self):
        dates = np.array(["2025-01-01T13:00", "2025-01-01T13:00:00.001", "NaT"], dtype="datetime64[ns]")
        result = poll_at(dates, 60, 1)
        self.assertEqual(result[0], dates[0] + np.timedelta64(1, "s"))
        self.assertEqual(result[1], dates[0] + np.timedelta64(3601, "s"))
        self.assertTrue(np.isnat(result[2]))
        self.assertEqual(poll_at(dates, 15, 1, 60)[0], dates[0]+np.timedelta64(841, "s"))

    def test_no_future_input(self):
        stamps = np.arange(700).astype("datetime64[h]")[:, None]
        values = np.arange(700)[:, None].astype(float)
        expected, ids = daily(values, stamps, 672, stamps[671, 0])
        np.testing.assert_array_equal(ids[:, 0], np.arange(648, 672))
        values[672:] = 1000000
        np.testing.assert_array_equal(daily(values, stamps, 672, stamps[671, 0])[0], expected)
        stamps[671, 0] += np.timedelta64(1, "h")
        self.assertEqual(daily(values, stamps, 672, stamps[671, 0]-np.timedelta64(1, "h"))[1][-1, 0], 647)

    def test_common_targets_for_gaps(self):
        raw = sample().drop(index=740)
        result = evaluate(first_releases(raw)[0], days=3)
        self.assertEqual(result["missing_cells"], 1)
        self.assertEqual(result["targets"], 48)
        self.assertEqual(result["excluded"], [["2025-01-31", "incomplete targets"]])

    def test_single_feed_cost_and_daily_lags(self):
        a = sample()
        frame = pd.concat([a, a.assign(source="B")])
        result = evaluate(first_releases(frame)[0], days=3, cost=0.25)
        policies = result["scenarios"]
        self.assertEqual(policies["poll_60m"]["calls_30d"], 720)
        self.assertEqual(policies["poll_60m"]["cost_30d"], 180)
        self.assertEqual(policies["poll_5m"]["cost_30d"], 2160)
        self.assertEqual(policies["immediate"]["mae"], [24., 24.])
        self.assertEqual(policies["delay_24h"]["mae"], [48., 48.])
        self.assertEqual(policies["recorded"]["mae"], [25., 25.])
        self.assertEqual(policies["poll_15m"]["different_inputs"], 0)

    def test_bad_settings_or_short_history(self):
        first = first_releases(sample())[0]
        for params in (dict(cost=-2), dict(cost=float("nan")), dict(advance=300),
                       dict(transport=-1), dict(days=90)):
            with self.assertRaises(ValueError):
                evaluate(first, **{"days": 3, **params})

    def test_report_and_delivery_sensitivity(self):
        f = sample().assign(source="<script>")
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "example.csv"
            f.to_csv(path, index=False)
            result = audit_arrivals(path, days=3)
        self.assertIsNone(result["scenarios"]["poll_5m"]["cost_30d"])
        self.assertEqual([r["different_inputs"] for r in result["timing_check"]], [0, 0, 3, 0, 0, 0])
        html = arrival_report(result)
        self.assertNotIn("<script>", html)
        self.assertIn("&lt;script&gt;", html)
        self.assertIn("Unpriced", html)

    def test_same_hour_missing_for_entire_history(self):
        raw = sample()
        raw = raw[raw.index % 24 != 0]
        with self.assertRaises(ValueError):
            evaluate(first_releases(raw)[0], days=2)

    def test_cli_creates_both_files_and_protects_modes(self):
        import contextlib
        import io
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "data.csv"
            sample().to_csv(path, index=False)
            args = ["tkx.py", "--arrivals", str(path), "--days", "2", "--output", folder]
            with patch("sys.argv", args), contextlib.redirect_stdout(io.StringIO()):
                tkx.main()
            self.assertTrue((Path(folder) / "Arrivals.html").exists())
            self.assertEqual(json.loads((Path(folder) / "Arrivals.json").read_bytes())["targets"], 48)
            for invalid in (args + ["--sources"], args + ["--synthetic"], ["tkx.py", "--request-cost", "0"]):
                with patch("sys.argv", invalid), contextlib.redirect_stderr(io.StringIO()):
                    with self.assertRaises(SystemExit):
                        tkx.main()

    def test_downloader_records_completion_and_protects_archive(self):
        import contextlib
        import io
        with tempfile.TemporaryDirectory() as folder, patch("fetch_agws.urlopen") as request:
            response = request.return_value.__enter__.return_value
            response.read.return_value = b'[{"dataset":"AGWS"}]'
            response.headers = {}
            t = utc()
            with contextlib.redirect_stdout(io.StringIO()):
                fetch(Path(folder), t, t)
            meta = json.loads(next(Path(folder).glob("*.meta")).read_bytes())
            self.assertGreaterEqual(meta["received"], meta["sent"])
            self.assertEqual(meta["bytes"], len(response.read.return_value))
            with self.assertRaises(FileExistsError):
                fetch(Path(folder), t, t)
            request.assert_called_once()

    def test_launcher(self):
        self.assertEqual(command("arrivals", lambda _: "hourly.csv", lambda: 90),
                         (["--arrivals", "hourly.csv", "--days", "90"], "Arrivals"))
        self.assertIsNone(command("arrivals", lambda _: "", None))
