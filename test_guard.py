"""Independent literal replays and exhaustive small fixed-schedule checks."""
from contextlib import redirect_stderr, redirect_stdout
from io import StringIO
from itertools import combinations
import json
from pathlib import Path
from random import Random
from tempfile import TemporaryDirectory
from unittest import TestCase

from poll_guard import audit, main, should_poll
from verify_guard import verify


def trace(ages):
    return [dict(scheduled=1000+15*i, sent=1000+15*i, received=1001+15*i,
                 status="200", measured=1015+15*i-age) for i, age in enumerate(ages)]


def brute(rows, limit, required):
    """Enumerate every smaller subset before accepting a fixed cover."""
    step = rows[1]["scheduled"]-rows[0]["scheduled"]
    choices = []
    for row in rows:
        t = row["scheduled"]+step
        choices.append({j for j, candidate in enumerate(rows, 1)
                        if candidate["measured"] is not None and candidate["received"] <= t
                        and t-candidate["measured"] <= limit})
    for count in range(len(rows)+1):
        for subset in combinations(range(1, len(rows)+1), count):
            if all(len(options.intersection(subset)) >= (required if i else 1)
                   for i, options in enumerate(choices)):
                return count
    return None


class GuardTests(TestCase):
    def test_exhaustive_subsets_and_literal_retries(self):
        rng = Random(1951)
        for _ in range(200):
            n = rng.randint(2, 9)
            rows = trace([rng.randint(15, 80) for _ in range(n)])
            for row in rows:
                row["received"] += rng.choice([0, 0, 0, 14, 15, 40])
                if rng.randrange(10) == 0:
                    row.update(status="timeout", received=None, measured=None)
            limit = rng.randint(20, 140)
            d = verify(rows, limit, n//2)
            for key, required in [("minimum_intact", 1), ("minimum_fixed", 2)]:
                subset = d[key]["calls"]
                self.assertEqual(len(subset) if subset else None, brute(rows, limit, required))
                if subset:
                    for i, row in enumerate(rows):
                        t = row["scheduled"]+15
                        self.assertGreaterEqual(sum(rows[j-1]["received"] <= t and
                                                    t-rows[j-1]["measured"] <= limit for j in subset),
                                                required if i else 1)
            for row in rows:
                if row["measured"] is not None:
                    self.assertLessEqual(sum(row["received"] <= 1000+15*j <= row["measured"]+limit
                                             for j in d["minimum_intact"].get("pivots", [])), 1)

    def test_k19(self):
        log = Path(__file__).parent / "examples" / "frequency.jsonl"
        rows = [json.loads(line) for line in log.read_text(encoding="utf-8").splitlines()]
        self.assertEqual(len(rows), 48)
        d = verify(rows, 180, 28)
        self.assertEqual(d["reason"], "PASS")
        self.assertEqual(d["guard"]["calls"], [1, 2, 10, 18, 26, 34, 42])
        self.assertEqual(d["guard"]["max_calls"], 8)
        self.assertEqual(d["guard"]["worst_age"], 180)
        self.assertEqual(d["expiry"]["worst_age"], 195)
        self.assertEqual(d["minimum_intact"]["pivots"], [1, 3, 11, 19, 27, 35, 43])
        self.assertTrue(d["certified_minimum"])
        self.assertEqual(len(d["minimum_fixed"]["calls"]), 13)
        self.assertFalse(any(p["passed"] for p in d["fixed"]))
        for row in rows:
            self.assertLessEqual(sum(row["received"] <= 1000+15*j <= row["measured"]+180
                                     for j in d["minimum_intact"]["pivots"]), 1)
        self.assertEqual(verify(rows, 165, 28)["reason"], "TRACE_LIMIT")

    def test_k11(self):
        ages = [60,75,90,105,120,135,150,45,60,75,90,105,120,135,150,165]
        ages += [60,75,90,105,120,135,150,45] * 4
        d = verify(trace(ages), 180, 28)
        self.assertTrue(d["certified_minimum"])
        self.assertEqual(d["guard"]["max_calls"], 7)
        self.assertEqual(d["expiry"]["worst_age"], 195)
        self.assertEqual(len(d["minimum_fixed"]["calls"]), 12)
        self.assertFalse(any(p["passed"] for p in d["fixed"]))

    def test_pending_replies_and_late_old_measurement(self):
        rows = trace([15, 20, 25, 30, 35, 40, 45, 50])
        rows[1]["received"] = rows[4]["scheduled"]
        rows[2]["received"] = rows[3]["scheduled"]
        rows[3].update(status="503", measured=None)
        verify(rows, 40, 6)

    def test_first_loss_and_lost_retry(self):
        rows = trace([15]*8)
        d = verify(rows, 60, 3)
        self.assertFalse(d["first_deadline_protected"])
        self.assertEqual(d["guard"]["calls"], [1,4,7])
        self.assertEqual(d["guard"]["max_calls"], 4)
        self.assertTrue(d["guard"]["age_ok"])
        self.assertFalse(d["guard"]["passed"])
        self.assertTrue(d["expiry"]["failing_deadlines"])
        self.assertTrue(verify(rows, 60, 4)["guard"]["passed"])

    def test_missing_warm_cache_or_timeout(self):
        rows = trace([15]*3)
        rows[0].update(status="timeout", received=None, measured=None)
        d = verify(rows, 90, 3)
        self.assertIsNone(d["adaptive_floor"])
        self.assertEqual(d["minimum_fixed"]["impossible_at"], 1)
        self.assertEqual(d["guard"]["failing_deadlines"], [1,2])

    def test_diagnosis(self):
        for limit, reason in [(15, "TRACE_LIMIT"), (30, "BUDGET_FLOOR"), (45, "RULE_COST"), (60, "PASS")]:
            self.assertEqual(verify(trace([15]*8), limit, 4)["reason"], reason)
        irregular = trace([15, 15, 15, 45, 70])
        self.assertEqual(verify(irregular, 60, 5)["reason"], "RULE_AGE")

    def test_shadow_input(self):
        for bad in (None, float("nan"), 1045, -1):
            self.assertTrue(should_poll(bad, 1000, 180, 15))
        self.assertFalse(should_poll(835, 1000, 180, 15))
        self.assertTrue(should_poll(834, 1000, 180, 15))
        with self.assertRaises(ValueError):
            should_poll(880, 1000, float("nan"), 15)

    def test_invalid_inputs(self):
        for change in [dict(scheduled=999), dict(sent=None), dict(sent=1040), dict(received=1),
                       dict(status="500"), dict(measured=1100), dict(measured=True),
                       dict(received=float("inf")), dict(received=None)]:
            rows = trace([15]*4)
            rows[1].update(change)
            with self.assertRaises(ValueError):
                audit(rows, 4, 45, 3)
        for args in [(7,60,3), (4,-1,3), (4,30,-1), (4,float("nan"),1), (4,45,5)]:
            with self.assertRaises(ValueError):
                audit(trace([15]*4), *args)

    def test_cli_pass_block_invalid_and_no_payload(self):
        with TemporaryDirectory() as folder, redirect_stdout(StringIO()), redirect_stderr(StringIO()):
            log = Path(folder) / "data.jsonl"
            log.write_text("".join(json.dumps(dict(r, extra="private_field"))+"\n"
                                   for r in trace([15]*8)), encoding="utf-8")
            args = [str(log), "--output", folder, "--max-age", "60", "--max-calls", "4", "--expect", "8"]
            self.assertEqual(main(args), 0)
            args[6] = "3"
            self.assertEqual(main(args), 1)
            for name in ("Guard.html", "Guard.json"):
                self.assertNotIn("private_field", (Path(folder)/name).read_text(encoding="utf-8"))
            with self.assertRaises(SystemExit) as e:
                main(args[:-1]+["9"])
            self.assertEqual(e.exception.code, 2)
