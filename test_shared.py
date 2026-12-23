from contextlib import redirect_stderr, redirect_stdout
from io import StringIO
import json
from pathlib import Path
from random import Random
from tempfile import TemporaryDirectory
from unittest import TestCase

from observe_feeds import decode
from shared_feed import shared_audit, main
from verify_feeds import burst, check_shared, summarize


def sample(n):
    rows = []
    for i in range(n):
        t = 1000+10*i
        rows.append(dict(scheduled=t, sent=t, received=t+1, status="200",
                         published=t, reports={"a": t, "b": t}))
    rows[0]["cohort"] = ["a", "b"]
    return rows


def fresh(rows, limit, slots, lost):
    cells = set()
    for i, row in enumerate(rows):
        at = row["scheduled"]+10
        for j in slots:
            if j == lost or j > i+1:
                continue
            for key, value in rows[j-1]["reports"].items():
                if value is not None and rows[j-1]["received"] <= at and value >= at-limit:
                    cells.add((i+1, key))
    return cells


class SharedTests(TestCase):
    def test_equal_file_and_items(self):
        d = shared_audit(sample(8), 8, 40, 4)
        self.assertTrue(d["passed"])
        self.assertEqual(d["worst"]["added"], 0)
        self.assertEqual(d["dense_at_risk"], 0)
        self.assertEqual(d["necessary_intact"], 1)
        self.assertEqual(d["minimum_fixed"], 4)
        self.assertEqual(d["required"][0]["lost_reply"], None)

    def test_no_automatic_pass_for_stale_data(self):
        rows = sample(5)
        for row in rows:
            row["reports"]["a"] = None
        d = shared_audit(rows, 5, 50, 5)
        self.assertEqual(d["file_result"], "PASS")
        self.assertEqual(d["dense_at_risk"], 5)
        self.assertEqual(d["worst"]["added"], 0)
        self.assertFalse(d["passed"])

    def test_reference_schedules_and_witnesses(self):
        rng = Random(2019)
        for _ in range(85):
            n = rng.randint(2, 8)
            rows = sample(n)
            for row in rows:
                for key in row["reports"]:
                    row["reports"][key] -= rng.randrange(60)
                row["received"] += rng.choice([0, 0, 9, 11, 24])
            limit = rng.randrange(15, 90)
            d = shared_audit(rows, n, limit, n)
            check_shared(rows, limit, d)
            full = set(range(1, n+1))
            dense = [fresh(rows, limit, full, loss) for loss in range(n+1)]
            for point in d["frontier"]:
                keep = point["calls"]
                costs = [sum(i > int(bool(l)) for i, _ in
                             dense[l]-fresh(rows, limit, keep, l)) for l in range(n+1)]
                self.assertEqual(max(costs), point["worst"])
                self.assertEqual(point["worst"], costs[point["lost_reply"] or 0])
            force = {w["slot"]: w for w in d["required"]}
            for j in full:
                affected = set()
                for loss in range(n+1):
                    affected |= dense[loss] - fresh(rows, limit, full-{j}, loss)
                self.assertEqual(j in force, bool(affected))
                if affected:
                    w = force[j]
                    self.assertEqual(w["cells"], len(affected))
                    loss = w["lost_reply"] or 0
                    cell = w["deadline"], rows[0]["cohort"][w["item"]-1]
                    self.assertIn(cell, dense[loss] - fresh(rows, limit, full-{j}, loss))
            for name in ("intact", "worst"):
                p = d[name]
                loss = p["lost_reply"] or 0
                actual = fresh(rows, limit, p["calls"], loss)
                self.assertEqual(sum(s.count("A") for s in p["items"]), p["added"])
                self.assertEqual(sum(s.count("S") for s in p["items"]), p["dense_stale"])
                self.assertEqual(p["added"], len(dense[loss]-actual))
                self.assertEqual(p["affected_items"], len({k for _, k in dense[loss]-actual}))
                self.assertEqual(p["stale"], 2*(n-int(bool(loss))) -
                                 sum(i > int(bool(loss)) for i, _ in actual))

    def test_realistic_example_and_cli(self):
        path = Path(__file__).parent / "examples" / "shared.jsonl"
        with TemporaryDirectory() as folder, redirect_stdout(StringIO()), redirect_stderr(StringIO()):
            args = [str(path), "--expect", "12", "--max-age", "120", "--max-calls", "7", "--output", folder]
            self.assertEqual(main(args), 1)
            html = (Path(folder)/"Shared.html").read_text(encoding="utf-8")
            self.assertNotIn("north", html)
            d = json.loads((Path(folder)/"Shared.json").read_text(encoding="utf-8"))
            self.assertEqual(d["file_result"], "PASS")
            self.assertEqual(d["worst"]["added"], 10)
            self.assertEqual(d["frontier"][7]["worst"], 7)
            self.assertEqual(d["necessary_intact"], 12)
            self.assertEqual(d["minimum_fixed"], 12)
            args[2] = "13"
            with self.assertRaises(SystemExit) as ctx:
                main(args)
            self.assertEqual(ctx.exception.code, 2)

    def test_large_trace_skips_exhaustive_search(self):
        d = shared_audit(sample(24), 24, 40, 24)
        self.assertIsNone(d["frontier"])
        self.assertIsNone(d["minimum_fixed"])
        self.assertEqual(d["worst"]["added"], 0)

    def test_invalid(self):
        for change in (dict(cohort=[]), dict(cohort=["a","a"]), dict(cohort=["absent"]),
                       dict(reports={"a":True}), dict(reports={"a":1002}), dict(reports=[]),
                       dict(status=503, published=None), dict(sent=None)):
            rows = sample(3)
            rows[0].update(change)
            with self.assertRaises(ValueError):
                shared_audit(rows, 3, 30, 2)

    def test_pinned_station_and_clocks(self):
        a = dict(station_id="b", is_installed=1, is_renting=1, last_reported=150)
        b = dict(a, station_id="a", last_reported=30)
        row = dict(received=200)
        key = decode("bikes", dict(data=dict(stations=[a,b]),last_updated=180), row, None)
        self.assertEqual((key, row["measured"], row["published"]), ("a", 30, 180))
        decode("bikes", dict(data=dict(stations=[a]),last_updated=201), row, key)
        self.assertIsNone(row["measured"])
        self.assertIsNone(row["published"])
        x = dict(energy="0.1-0.8nm", flux=1, time_tag="1970-01-01T00:02:00Z")
        decode("goes", [x, dict(x, flux=-1, time_tag="1970-01-01T00:03:00Z"),
                        dict(x, time_tag="1970-01-01T00:03:30Z")], row, None)
        self.assertEqual(row["measured"], 120)

    def test_sparse_and_burst(self):
        rows = [dict(row, measured=row["published"]) for row in sample(12)]
        self.assertEqual(summarize(rows, 13, 40, 7)["verdict"], "INCOMPLETE")
        self.assertEqual(burst(rows, 40)[0], dict(lost=[4,5], calls=6, misses=[5]))
        for row in rows:
            row["measured"] = 1000
        self.assertEqual(summarize(rows, 12, 40, 7)["verdict"], "INCONCLUSIVE")
