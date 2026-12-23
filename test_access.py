from unittest import TestCase

import numpy as np
import pandas as pd

from access import (choose, compare_cost, frontier, latest_values, replay_log,
                    validate_log, scenario_errors)
from access_report import report
from desktop import command
from reliability_check import common
from sources import plan, reliability, weeks


def sample():
    return [dict(scheduled=1000+15*i, sent=1000+15*i, received=1001+15*i,
                 measured=1000+15*i, status="200", bytes=123) for i in range(48)]


class ReceiptTests(TestCase):
    def test_observed_schedule(self):
        result = replay_log(sample())
        self.assertEqual(result["train"]["15s"]["error"], 15)
        self.assertEqual(result["train"]["30s"]["error"], 22.5)
        self.assertEqual(result["test"]["120s"]["calls"], 3)
        self.assertEqual(result["test"]["120s"]["error"], 67.5)
        self.assertEqual(result["test"]["30s"]["bytes"], 12*123)
        self.assertEqual(result["selected"], "30s")
        self.assertEqual(result["regret"], 0)
        self.assertIn("Penalty per request", report(result))

    def test_test_data_cannot_change_training_choice(self):
        rows = sample()
        a = replay_log(rows, 1)
        for row in rows[24:]:
            row["measured"] = rows[24]["scheduled"]
        b = replay_log(rows, 1)
        self.assertEqual(a["train"], b["train"])
        self.assertEqual(a["selected"], b["selected"])
        self.assertNotEqual(a["test_best"], b["test_best"])

    def test_k11_recorded_age_summary(self):
        # Age at each 15s deadline. All 48 replies arrived within their own slot.
        # Relative ages suffice to reproduce K11 and K15 without publishing client logs.
        ages = [60,75,90,105,120,135,150,45,60,75,90,105,120,135,150,165]
        ages += [60,75,90,105,120,135,150,45] * 4
        rows = sample()
        for r, age in zip(rows, ages):
            r["measured"] = r["scheduled"] + 15 - age
        result = replay_log(rows)
        self.assertEqual(result["distinct"], 7)
        self.assertEqual(result["selected"], "120s")
        self.assertEqual(result["test_best"], "120s")
        self.assertEqual(result["test"]["15s"]["error"], 97.5)
        self.assertEqual(result["test"]["120s"]["error"], 112.5)
        variants = result["phase_test"]["plans"]["120s"]
        self.assertEqual(sum(v["error"]+30*v["rate"] < 127.5 for v in variants), 2)

    def test_phase_uses_all_offsets_on_common_decisions(self):
        data = sample()
        for i, r in enumerate(data):
            r["measured"] = data[(i//8)*8]["scheduled"]
        result = replay_log(data)
        phase = result["phase_test"]
        self.assertEqual(phase["decisions"], 16)
        variants = phase["plans"]["120s"]
        self.assertEqual(len(variants), 8)
        self.assertEqual(variants[0]["error"], 67.5)
        self.assertEqual(variants[-1]["error"], 172.5)
        self.assertIsNone(replay_log(data[:16])["phase_test"])

    def test_out_of_order_and_late(self):
        rows = sample()
        rows[0]["received"] = 1031
        r = replay_log(rows)
        self.assertEqual(r["excluded"], 2)
        self.assertEqual(r["train"]["15s"]["worst"], 15)
        rows[0]["received"] = 1015
        self.assertEqual(replay_log(rows)["excluded"], 0)

    def test_failure_costs_a_call(self):
        rows = sample()
        rows[4].update(status="503", measured=None, bytes=0)
        r = replay_log(rows)
        self.assertEqual(r["train"]["15s"]["calls"], 24)
        self.assertEqual(r["train"]["15s"]["worst"], 30)

    def test_invalid_logs(self):
        for update in (dict(scheduled=1001), dict(received=500), dict(measured=5000),
                       dict(bytes=-1), dict(received=float("nan")), dict(status="404")):
            rows = sample()
            rows[2].update(**update)
            with self.assertRaises(ValueError):
                validate_log(rows)
        with self.assertRaises(ValueError):
            validate_log(rows[:-1])

    def test_launcher(self):
        self.assertEqual(command("receipts", lambda _: "file.jsonl", None),
                         (["--receipts", "file.jsonl"], "Receipts"))
        self.assertEqual(command("agws", lambda _: "x.csv", None)[1], "Access")
        self.assertIsNone(command("agws", lambda _: "", None))


class PlannerTests(TestCase):
    def test_envelope_and_ties(self):
        data = {"a": dict(error=1, rate=1), "b": dict(error=2, rate=.5),
                "c": dict(error=5, rate=.25), "d": dict(error=8, rate=.75)}
        self.assertEqual(choose(data, 2), "b")
        self.assertEqual(choose(data, 12), "c")
        self.assertEqual([row["plan"] for row in frontier(data)], ["a", "b", "c"])
        self.assertEqual([row["minimum"] for row in frontier(data)], [0, 2, 12])
        for value in (-1, np.inf, np.nan):
            with self.assertRaises(ValueError):
                choose(data, value)
        test = dict(data, a=dict(error=10, rate=1))
        self.assertEqual(compare_cost(data, test, 0)["regret"], 8)

    def test_last_observation_by_time_instead_of_arrival_order(self):
        t = np.arange(51).astype("datetime64[h]")
        a = t.copy()
        a[9] = t[19]
        forecast = latest_values(t, a, np.arange(51), t[[19, 20]], t[[20, 21]], False)
        np.testing.assert_array_equal(forecast, [19, 20])
        forecast = latest_values(t, a, np.arange(51), t[[47, 48]], t[[48, 49]], True)
        np.testing.assert_array_equal(forecast, [24, 25])

    def test_no_future_or_stale_reading(self):
        t = np.arange(12).astype("datetime64[h]")
        cutoffs = np.array([3, 999], dtype="datetime64[h]")
        out = latest_values(t, t+np.timedelta64(4, "h"), np.arange(12), cutoffs,
                            cutoffs+np.timedelta64(1, "h"), False)
        self.assertTrue(np.isnan(out).all())

    def test_grid_respects_query_start_and_extra_visibility_lag(self):
        t = pd.date_range("2025-01-01", periods=72, freq="h", tz="UTC")
        events = pd.DataFrame(dict(time=t, available_at=t + pd.Timedelta(minutes=59),
                                   value=np.arange(len(t)), source="X"))
        target = t[49:51]
        base = scenario_errors(events, target, ["X"], [], 0)
        stress = scenario_errors(events, target, ["X"], [], 300)
        # At 00:00 the request started at 23:59, just in time for the 23:00 reading.
        np.testing.assert_array_equal(base["1h"].ravel(), [2,2])
        np.testing.assert_array_equal(base["2h"].ravel(), [2,3])
        np.testing.assert_array_equal(stress["1h"].ravel(), [3,3])

    def test_coverage_mask_propagates_to_lags(self):
        values = np.ones((2300, 3))
        values[100, 2] = np.nan
        rows = common(values, 48)
        self.assertEqual(len(rows), 2160-3)
        self.assertFalse(set(rows) & {100,124,148})

    def test_tags_ignore_later_scores(self):
        fold = dict(start="day", selection=dict(selected=[1], daily_mae=[1, 1]),
                    direct=dict(best=[0], daily_mae=[1, 1.25], test_scores=[.1, .2]),
                    weeks=[dict(slots=[dict(source=1, score=-.1, hit=False, stress=True)])])
        result = reliability([fold], [[1],[1]])
        self.assertEqual(result["with_reversals"], 1)
        self.assertEqual(result["groups"]["recurring_stress"]["count"], 0)
        self.assertIsNone(result["groups"]["other"]["hit_rate"])
        fold["direct"]["best"] = [1]
        self.assertEqual(reliability([fold], [[1],[1]])["groups"]["recurring"]["hits"], 1)
        self.assertEqual(reliability([fold], [[0],[1]])["groups"]["recurring"]["count"], 0)

    def test_partial_week_omitted(self):
        values = np.arange(1000).reshape(-1, 1)
        chosen = plan(values, np.arange(50, 500), 1)
        groups = weeks(values, np.arange(500, 860), 500, 15, chosen)
        self.assertEqual([g["hours"] for g in groups], [168,168])
        self.assertTrue(groups[0]["slots"][0]["hit"])
