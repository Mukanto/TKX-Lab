import itertools
import json
import tempfile
import unittest
from pathlib import Path
import numpy as np
from engine import HISTORY, batch, events, read, repair, replay, run, schedule, sign
from ledger import audit
from tkx import ROOT, evidence_html


class ReplayTests(unittest.TestCase):
    def setUp(self):
        self.data = np.arange((HISTORY+48)*3, dtype=float).reshape(-1,3)
        self.origins = np.array([HISTORY])

    def test_timing(self):
        p,y,late,_ = batch(self.data,self.origins,0)
        np.testing.assert_array_equal(p[0][0,0],self.data[HISTORY-1])
        np.testing.assert_array_equal(p[1][0],self.data[HISTORY-24:HISTORY])
        np.testing.assert_array_equal(p[2][0],self.data[HISTORY-168:HISTORY-144])
        np.testing.assert_array_equal(p[3][0],(self.data[168:192]+self.data[336:360])/2)
        self.assertEqual(late,0)
        np.testing.assert_array_equal(y[0],self.data[HISTORY:][:24])

    def test_future_and_unavailable_invariance(self):
        changed=self.data.copy()
        changed[HISTORY-12:] += 1000
        old=batch(self.data,self.origins,12)[0]
        new=batch(changed,self.origins,12)[0]
        np.testing.assert_array_equal(old,new)
        np.testing.assert_array_equal(old[0][0,0],self.data[HISTORY-13])

    def test_mixed_release_and_equality(self):
        lag=np.zeros_like(self.data)
        lag[HISTORY-1,0]=0.1
        lag[HISTORY-2,0]=1
        lag[HISTORY-24,1]=24
        p,_,count,_=batch(self.data,self.origins,lag)
        self.assertEqual(count,2)
        self.assertEqual(p[0][0,0,0],self.data[HISTORY-2,0])
        self.assertEqual(p[1][0,0,1],self.data[HISTORY-48,1])
        self.assertEqual(p[1][0,0,2],self.data[HISTORY-24,2])

    def test_zero_and_axes(self):
        expected=replay(self.data,self.origins,0)
        observed=replay(self.data,self.origins,np.zeros_like(self.data))
        np.testing.assert_array_equal(expected.losses,observed.losses)
        np.testing.assert_allclose(expected.losses.mean(axis=1),observed.daily.mean(axis=1))
        np.testing.assert_allclose(expected.losses.mean(axis=1),observed.leads.mean(axis=1))

    def test_independence(self):
        values=np.random.default_rng(13).normal(size=self.data.shape)
        lag=np.full_like(values,24)
        lag[:,1]=0
        mixed=replay(values,self.origins,lag).losses
        for i in range(3):
            np.testing.assert_allclose(mixed[:,i],replay(values,self.origins,lag[0,i]).losses[:,i])

    def test_bad_lag(self):
        for lag in [-1, np.nan, np.inf, HISTORY, np.ones((4,2))]:
            with self.assertRaises(ValueError):
                replay(self.data,self.origins,lag)

    def test_scenarios_and_csv(self):
        with tempfile.TemporaryDirectory() as tmp:
            t=Path(tmp)/'test.csv'
            g=Path(tmp)/'lag.csv'
            stamps=np.datetime64('2024-01-01T00') + np.arange(len(self.data))*np.timedelta64(1,'h')
            for f,x in [(t,self.data),(g,np.zeros_like(self.data))]:
                f.write_text('date,a,b,c\n'+''.join(str(dt)+','+','.join(map(str,row))+'\n' for dt,row in zip(stamps,x)),encoding='utf-8')
            result=run(t,2,g)
            self.assertEqual(result['scenarios']['0'],result['scenarios']['file'])
            self.assertEqual(result['cases'],144)
            self.assertEqual(schedule(stamps,2).tolist(),[HISTORY,HISTORY+24])

    def test_bad_csv(self):
        with tempfile.TemporaryDirectory() as tmp:
            t=Path(tmp)/'test.csv'
            for bad in ['date,a,a\n2024-01-01,1,2','date,a\n2024-01-01,nan',
                        'date,a\n2024-01-01,1\n2024-01-01T02,1',
                        'date,a\n2024-01-01T00:00:00.1,1','date,a\n2024-01-01,1\n2024-01-01,2']:
                t.write_text(bad,encoding='utf-8')
                with self.assertRaises(ValueError):
                    read(t)

    def test_analog_never_future(self):
        stamps=np.datetime64('2024-06-01T00:00')+np.arange(19)*np.timedelta64(1,'h')
        data=np.repeat([1.,2.,3.],[7,5,7])[:,None]
        found=events(stamps,data)
        self.assertEqual(len(found),2)
        self.assertIsNone(found[0]['previous'])
        self.assertEqual(found[1]['previous'],found[0]['start'])
        self.assertTrue(found[1]['open'])


class RepairTests(unittest.TestCase):
    def test_exhaustive(self):
        random=np.random.default_rng(77)
        for n in range(1,9):
            for _ in range(40):
                base,live=random.integers(-8,9,size=(2,n)).astype(float)
                d=repair(base,live)
                if sign(base.mean())*sign(live.mean()) != -1:
                    self.assertFalse(d['ids'])
                    continue
                for k in range(n+1):
                    possible=False
                    for subset in itertools.combinations(range(n),k):
                        x=live.copy()
                        x[list(subset)]=base[list(subset)]
                        if sign(x.mean())==sign(base.mean()):
                            possible=True
                            break
                    if possible:
                        break
                self.assertEqual(len(d["ids"]),k)
                mix=live.copy()
                mix[d['ids']]=base[d['ids']]
                self.assertAlmostEqual(d['fixed'],mix.mean())
                self.assertEqual(sign(mix.mean()),sign(base.mean()))

    def test_strict_ties(self):
        self.assertEqual(repair(np.array([-1.,-1.]),np.array([1.,1.]))["ids"],[0,1])
        self.assertEqual(repair(np.ones(3),np.zeros(3))['state'],'tie')


class LedgerTests(unittest.TestCase):
    def setUp(self):
        self.pred=(ROOT/'examples/forecasts.csv').read_text(encoding='utf-8')
        self.truth=(ROOT/'examples/outcomes.csv').read_text(encoding='utf-8')

    def calc(self,p=None,t=None):
        with tempfile.TemporaryDirectory() as tmp:
            a,b=Path(tmp)/'p.csv',Path(tmp)/'t.csv'
            a.write_text(p or self.pred,encoding='utf-8')
            b.write_text(t or self.truth,encoding='utf-8')
            return audit(a,b)

    def test_revisions(self):
        hist=self.calc()['history']
        self.assertEqual([h['preferred'] for h in hist],[None,None,'A','B'])
        self.assertEqual(hist[-1]['events'][0]['previous'],20)
        self.assertEqual(hist[-1]['mae'],[8.5,0.5])
        self.assertEqual(self.calc(t=self.truth.rsplit('\n',2)[0])['history'],hist[:-1])

    def test_missing(self):
        self.assertEqual(self.calc(t=self.truth.splitlines()[0])['history'][-1]['status'],'PENDING')

    def test_leakage_and_unknown(self):
        for token,expected in [('10:30Z','VIOLATION'),('','UNVERIFIED')]:
            d=self.calc(p=self.pred.replace('2026-06-01T09:50Z',('2026-06-01T'+token) if token else ''))
            self.assertEqual(d['history'][-1]['status'],expected)
            self.assertIsNone(d['history'][-1]['preferred'])

    def test_malformed(self):
        for p,t in [(self.pred,self.truth.replace('11:15Z','10:15Z')),
                    (self.pred,self.truth+self.truth.splitlines()[-1]),
                    (self.pred.replace('Z',''),self.truth),
                    ('\n'.join(self.pred.splitlines()[:-1]),self.truth)]:
            with self.assertRaises(ValueError):
                self.calc(p,t)

    def test_html_escaping(self):
        self.assertNotIn('<script>',evidence_html(self.calc(p=self.pred.replace(',A,',',<script>,'))))


if __name__ == "__main__":
    unittest.main()
