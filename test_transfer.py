import unittest
import numpy as np

from transfer import errors, evaluate, freeze, score, windows
from transfer_report import report
from decision import decide
from engine import replay
from desktop import command


class Transfer(unittest.TestCase):
    def setUp(self):
        self.x = np.random.default_rng(17).normal(size=(24*154, 8))
        self.t = np.datetime64("2023-01-01T00") + np.arange(len(self.x))*np.timedelta64(1,"h")
        self.names = [f"meter{i}" for i in range(8)]

    def test_same_as_full_replay(self):
        for lag in (0, 12, 24, 48):
            r = replay(self.x, 24*np.arange(28, 56), lag)
            np.testing.assert_allclose(errors(self.x, 28*24, 28, lag),
                                       r.losses[1]-r.losses[2], atol=1e-12)

    def test_no_time_overlap(self):
        ranges = windows(self.t, 30)
        self.assertEqual(len(ranges), 3)
        self.assertEqual(ranges[-1][1]+30*24,len(self.x))
        for left, right in ranges:
            self.assertEqual(right-left, 34*24)
            self.assertGreaterEqual(left, 28*24)
        self.assertEqual(ranges[0][1]+30*24,ranges[1][1])

    def test_incomplete_day(self):
        self.assertEqual(windows(self.t[:-1],30)[-1][1]+30*24,len(self.x)-24)

    def test_reject_short(self):
        for days in (90,0,-1):
            with self.assertRaises(ValueError):
                windows(self.t, days)

    def test_future_cannot_select(self):
        a=evaluate(self.t,self.names,self.x,30)
        edge=windows(self.t,30)[0][0]+30*24
        self.x[edge:]=np.random.default_rng(1).normal(500.,200.,self.x[edge:].shape)
        b=evaluate(self.t,self.names,self.x,30)
        for key in a["results"]:
            before=a["results"][key]["rows"][0]
            after=b["results"][key]["rows"][0]
            for field in ("chosen","volume","old_set","excluded"):
                self.assertEqual(before.get(field),after.get(field))

    def test_actual_mixed_replay(self):
        t=windows(self.t,30)[0][1]
        starts=np.arange(t,t+30*24,24)
        ids=[1,3,6]
        delay=np.full_like(self.x,12)
        delay[:,ids]=0
        live=replay(self.x, starts, 12).losses
        mixed=replay(self.x, starts, delay).losses
        diff=errors(self.x,t,30,12)-errors(self.x,t,30,0)
        self.assertAlmostEqual((live[1]-mixed[1]).mean(),diff[ids].sum()/8)
        np.testing.assert_array_equal(live[2],mixed[2])

    def test_old_set_requires_same_reversal(self):
        past=np.array([-2.,-1.])
        late=np.array([3.,-1.])
        plan=freeze(np.array([9.,1.]),past,late,1)
        self.assertTrue(score(plan,past,late)["restored"])
        self.assertIsNone(score(plan,late,past)["restored"])
        self.assertIsNone(score(plan,past,past)["restored"])
        self.assertFalse(score(plan,past,np.array([2.,4.]))["restored"])

    def test_exclusion_preserves_denominator(self):
        a=evaluate(self.t,self.names,self.x,30)
        row=a['results']['12-ex']['rows'][0]
        self.assertNotIn(row['excluded'],row['chosen']+row['volume']+row['oracle'])
        t=windows(self.t,30)[0][1]
        benefit=errors(self.x,t,30,12)-errors(self.x,t,30,0)
        self.assertAlmostEqual(row['gain'],benefit[row['chosen'][0]]/8)
        self.assertAlmostEqual(row['random'],np.delete(benefit,row['excluded']).mean()/8)

    def test_one_channel_and_escaping(self):
        r=evaluate(self.t,["<script>"],self.x[:,:1],30)
        self.assertEqual(len(r["results"]),3)
        self.assertNotIn("<script>",report(dict(r,file="<script>",sha256="abc")))

    def test_launcher(self):
        self.assertEqual(command("forward",lambda _:"x.csv",lambda:31),
                         (["--data","x.csv","--transfer","--days","31"],"Transfer"))
        self.assertEqual(command("forward_demo",None,None),(["--transfer"],"Transfer"))


class Criterion(unittest.TestCase):
    def test_edges(self):
        self.assertTrue(decide([1]*7+[0]*3,[-1]*10,[-2]*10)['supported'])
        self.assertFalse(decide([1]*6+[0]*4,[-1]*10,[-2]*10)['supported'])
        self.assertFalse(decide([1]*10,[0]*10,[1]*10)['supported'])
        self.assertFalse(decide([1]*10,[1]*10,[0]*10)['supported'])
        self.assertFalse(decide([1],[0],[0])['supported'])

    def test_matching(self):
        for inp in ([],[1],[1,float("nan")]):
            with self.assertRaises(ValueError):
                decide([1,2], inp, [0,1])
