import unittest
import numpy as np

from evidence import evidence
from sources import (direct_losses, evaluate, fit_links, forecasts, match,
                     peer_test, plan, relative)
from transfer import windows


class SourceChecks(unittest.TestCase):
    def setUp(self):
        self.rng = np.random.default_rng(395)
        self.x = self.rng.normal(size=(24*214, 11))
        self.stamps = np.datetime64("2020-01-01T00") + np.arange(len(self.x))*np.timedelta64(1,"h")
        self.names = [f"S{i}" for i in range(11)]
        left, right = windows(self.stamps, 90)[0]
        self.train = np.arange(left, left + 2160)
        self.test = np.arange(right, right + 2160)

    def test_relative_zero_and_bounds(self):
        np.testing.assert_array_equal(relative(np.array([0.,0,5,6]),np.array([0.,3,5,0])),[0,-1,0,1])

    def test_direct_reference(self):
        late, timely = direct_losses(self.x, self.test)
        for lag, loss in [(48,late),(24,timely)]:
            expected = np.mean([abs(self.x[t]-self.x[t-lag]) for t in self.test], axis=0)
            np.testing.assert_allclose(loss, expected)

    def test_affine_units(self):
        a = evaluate(self.stamps,self.names,self.x)["folds"][0]
        changed = self.x * np.geomspace(1e-3,1e3,11) + np.arange(11)
        b = evaluate(self.stamps,self.names,changed)["folds"][0]
        self.assertEqual(a["selection"]["selected"],b["selection"]["selected"])
        np.testing.assert_allclose(a["direct"]["test_scores"],b["direct"]["test_scores"],atol=1e-11)
        for u,v in zip(a["peer"]["edges"],b["peer"]["edges"]):
            self.assertEqual(u["source"],v["source"])
            self.assertAlmostEqual(u["incremental"],v["incremental"],places=10)
            self.assertAlmostEqual(u["versus_own"],v["versus_own"],places=10)

    def test_predictive_peer(self):
        self.x[24:,2] = 5*self.x[:-24,0] + .01*self.x[24:,2]
        peer = peer_test(self.x[:,:3], self.train, self.test, [0,1])
        self.assertEqual(peer["edges"][0]["source"],0)
        self.assertGreater(peer["contrast"],.95)

    def test_irrelevant_peer(self):
        self.x[:,0] = 9
        r=peer_test(self.x[:,:2],self.train,self.test,[0])
        self.assertAlmostEqual(r["incremental"],0,places=12)
        self.assertAlmostEqual(r["versus_own"],0,places=12)

    def test_unrelated_noise(self):
        r=peer_test(self.x,self.train,self.test,[2,5,7])
        self.assertLess(abs(r["incremental"]), .01)
        self.assertFalse(set([2,5,7]).intersection(e["target"] for e in r["edges"]))

    def test_constant_and_tie(self):
        r=evaluate(self.stamps,self.names,np.ones_like(self.x))
        self.assertEqual(r["folds"][0]["selection"]["selected"],list(range(5)))
        self.assertEqual(r["folds"][0]["direct"]["zero_test"],11)
        self.assertEqual(r["folds"][0]["peer"]["zero_incremental"],6)
        self.assertFalse(r["direct"]["passed"])
        self.assertFalse(r["peer"]["passed"])
        self.assertEqual(match(self.x.T[:1],self.x.T[[3,3]])[0][0],0)

    def test_holdout_cannot_train(self):
        z=self.x.copy()
        z[self.train[-1]+1:] *= 9000
        p=plan(z,self.train,5)
        self.assertEqual(p,plan(self.x,self.train,5))
        ids=np.arange(2)
        src=np.arange(2,7)
        for x in (self.x,z):
            peers,_,models=fit_links(x,self.train,ids,src)
            preds=forecasts(self.x,self.test,ids,peers,models)
            if x is self.x:
                reference=preds
            else:
                np.testing.assert_array_equal(preds,reference)

    def test_issue_time(self):
        ids,src=np.array([0]),np.array([1])
        peers,_,models=fit_links(self.x,self.train,ids,src)
        day=self.test[:24]
        expected=forecasts(self.x,day,ids,peers,models)
        z=self.x.copy()
        z[day[0]:,1]+=90
        z[day[0]-24:,0]+=90
        np.testing.assert_array_equal(expected,forecasts(z,day,ids,peers,models))

    def test_evidence_and_abstention(self):
        self.assertTrue(evidence([.02]*9+[-.01],"direct",[.05]*10)["passed"])
        self.assertFalse(evidence([.02]*10,"direct",[-.05]*10)["passed"])
        self.assertFalse(evidence([.006]*9,"peer")["passed"])
        self.assertFalse(evidence([.004]*10,"peer")["passed"])
        with self.assertRaises(ValueError):
            evidence([np.nan],"peer")
        with self.assertRaises(ValueError):
            evaluate(self.stamps,self.names[:1],self.x[:,:1])
