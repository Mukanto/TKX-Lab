from unittest import TestCase
from desktop import command


class Commands(TestCase):
    def test_demo(self):
        self.assertEqual(command("demo",None,None),([],"Audit"))

    def test_csv(self):
        paths=iter(["a b.csv","c.csv"])
        self.assertEqual(command("delays",lambda _:next(paths),lambda:7),
                         (["--data","a b.csv","--delay","c.csv","--days","7"],"Custom"))

    def test_pair(self):
        paths=iter(["x.csv","y.csv"])
        self.assertEqual(command("ledger",lambda _:next(paths),None),
                         (["--forecasts","x.csv","--outcomes","y.csv"],"Decision"))

    def test_cancel(self):
        for mode in ("data","ledger","delays"):
            self.assertIsNone(command(mode,lambda _:"",None))

    def test_sources(self):
        self.assertEqual(command("sources_demo", None, None), (["--sources"], "Sources"))
        self.assertEqual(command("sources", lambda _: "a.csv", lambda: 90),
                         (["--data", "a.csv", "--sources", "--days", "90"], "Sources"))
        self.assertIsNone(command("sources", lambda _: "a.csv", lambda: None))
