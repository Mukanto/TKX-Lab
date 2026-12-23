import json
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase

import numpy as np

from abstention import analyze, counts, envelope, replay, select
from desktop import command
from engine import read
from weekly import assess, eligibility, evaluate, screen
from weekly_data import read_archive
from weekly_report import weekly_report


def decision(i, hit, accepted=False, recurring=False, score=.2):
    return dict(start=str(i), week=1, hit=hit, accepted=accepted,
                recurring=recurring or accepted, score=score)


class WeeklyTests(TestCase):
    def setUp(self):
        self.x = np.random.default_rng(721).normal(size=(24*600, 10))
        self.stamps = np.datetime64("2000-01-01T00") + np.arange(len(self.x)).astype("timedelta64[h]")

    def test_missing_propagates_to_both_lags(self):
        v = self.x[:200].copy()
        v[80, 0] = np.nan
        valid = eligibility(v)
        self.assertEqual(set(range(200))-set(valid), set(range(48)) | {80,104,128})

    def test_freeze(self):
        x = self.x.copy()
        a = evaluate(self.stamps, self.x[0].tolist(), x)
        current = a["folds"][2]
        start = np.searchsorted(self.stamps, np.datetime64(current["start"]))
        x[start-96:] *= -50
        b = evaluate(self.stamps, self.x[0].tolist(), x)
        self.assertEqual(current["labels"], b["folds"][2]["labels"])
        self.assertEqual(current["selected"], b["folds"][2]["selected"])

    def test_half_requires_540_hours_even_if_total_is_sufficient(self):
        values = self.x.copy()
        values[48:700] = np.nan
        _, tags, n = screen(values, 48, [range(10), range(10)], 5)
        self.assertGreater(n, 1080)
        self.assertTrue(all("first half sparse" in t["reasons"] and not t["accepted"] for t in tags))

    def test_sparse_training_breaks_history(self):
        a = evaluate(self.stamps, list(range(10)), self.x)
        self.assertEqual(len(a["folds"]), 5)
        start = np.searchsorted(self.stamps, np.datetime64(a["folds"][2]["start"]))
        self.x[start-94*24:start-4*24] = np.nan
        b = evaluate(self.stamps, list(range(10)), self.x)
        self.assertEqual([f["status"] for f in b["folds"][2:]],
                         ["sparse training", "history needed", "history needed"])
        self.assertIsNone(b["summary"]["coverage"])
        self.assertIsNone(b["policies"]["rank"]["example"]["loss"])

    def test_constants_cannot_pass(self):
        result = evaluate(self.stamps, list(range(10)), np.ones_like(self.x))
        self.assertFalse(result["summary"]["qualified"])
        self.assertEqual(result["summary"]["groups"]["accepted"]["count"], 0)
        self.assertEqual(result["summary"]["recurrence"], "inconclusive")

    def test_guard_thresholds_exact(self):
        rows = [decision(i, i < 2, accepted=True) for i in range(4)]
        rows += [decision(i, i < 7) for i in range(16)]
        s = assess(rows)
        self.assertTrue(s["qualified"])
        self.assertEqual(s["coverage"], .2)
        self.assertEqual(s["recurrence"], "supported")
        rows[-1]["hit"] = True
        self.assertFalse(assess(rows)["qualified"])
        rows[0]["score"] = 0
        self.assertFalse(assess(rows)["checks"]["no_more_harm"])

    def test_leave_one_out_and_insufficient_support(self):
        rows = [decision(i, False, recurring=True) for i in range(3)]
        rows.extend(decision(i, True) for i in range(3))
        self.assertEqual(assess(rows)["leave_one_out"], [-1, -1])
        self.assertEqual(assess(rows)["recurrence"], "contradicted")
        self.assertEqual(assess(rows[:-1])["recurrence"], "inconclusive")

    def test_weekly_csv_only_accepts_missing_not_infinity(self):
        with TemporaryDirectory() as folder:
            path = Path(folder)/"panel.csv"
            path.write_text("date,A,B\n2020-01-01T00:00:00Z,,3\n", encoding="utf8")
            with self.assertRaises(ValueError):
                read(path)
            self.assertTrue(np.isnan(read(path, allow_missing=True)[2][0,0]))
            path.write_text("date,A,B\n2020-01-01T00:00:00Z,,inf\n", encoding="utf8")
            with self.assertRaises(ValueError):
                read(path, allow_missing=True)
            with self.assertRaises(ValueError):
                read_archive(path)

    def test_render_escapes_metadata(self):
        report = weekly_report([{"title": "</script><img src=x>"}])
        self.assertNotIn("<img src=x>", report)
        self.assertEqual(command("weekly", lambda _: "my file.csv", None),
                         (["--weekly", "my file.csv"], "Weekly"))
        self.assertIsNone(command("weekly", lambda _: "", None))

    def test_reference_claims(self):
        refs = json.loads((Path(__file__).parent/"docs/weekly-reference.json").read_bytes())
        self.assertCountEqual([x["summary"]["recurrence"] for x in refs.values()],
                              ["supported", "contradicted", "inconclusive"])
        self.assertEqual(sum(x["summary"]["qualified"] for x in refs.values()), 1)


class AbstentionTests(TestCase):
    def test_two_objectives_are_distinct(self):
        rows = [decision(0, False) for _ in range(5)]
        self.assertEqual(select(counts(rows, "rank"), .25), "withhold")
        self.assertEqual(select(counts(rows, "benefit"), .25), "all")

    def test_tie_prefers_fewer_advisories(self):
        stats = counts([decision(1, True),decision(2, False)], "rank")
        self.assertEqual(select(stats, .5), "withhold")
        self.assertEqual(select(stats, .51), "all")
        self.assertEqual([r["policy"] for r in envelope(stats)], ["withhold","all"])
        with self.assertRaises(ValueError):
            select(stats, -1)

    def test_history_never_reads_current_outcomes(self):
        good = counts([decision(0, True)]*6, "rank")
        bad = counts([decision(1, False)]*6, "rank")
        blocks = [dict(start=i, weeks=6, counts=good) for i in range(4)]
        blocks[-1]["counts"] = bad
        r = replay(blocks, .25)
        self.assertEqual(r["decisions"], [dict(start=3, policy="all")])
        self.assertEqual(r["loss"], 1.)
        blocks[1]["weeks"] = 5
        self.assertEqual(replay(blocks, .25)["count"], 0)
        self.assertEqual(analyze([], [])["rank"]["ranges"], [])
