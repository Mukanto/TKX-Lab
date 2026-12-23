from unittest import TestCase
from pencere import command


class Commands(TestCase):
    def test_demo(self):
        self.assertEqual(command("demo",None,None),([],"Denetim"))

    def test_csv(self):
        paths=iter(["a b.csv","c.csv"])
        self.assertEqual(command("delays",lambda _:next(paths),lambda:7),
                         (["--veri","a b.csv","--gecikme","c.csv","--gun","7"],"Ozel"))

    def test_pair(self):
        paths=iter(["x.csv","y.csv"])
        self.assertEqual(command("ledger",lambda _:next(paths),None),
                         (["--tahmin","x.csv","--gercek","y.csv"],"Karar"))

    def test_cancel(self):
        for mode in ("data","ledger","delays"):
            self.assertIsNone(command(mode,lambda _:"",None))
