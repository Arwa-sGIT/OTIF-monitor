import json, sys, unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from analysis import load, rate_table

ROOT = Path(__file__).resolve().parents[1]

class TestDataCo(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.df, cls.rows, cls.cols = load()
        cls.active = cls.df[~cls.df["is_canceled"]]
        cls.m = json.loads((ROOT/"reports"/"metrics.json").read_text())

    def test_shape(self):
        self.assertEqual((self.rows, self.cols), (180519, 53))
        self.assertEqual(self.df["order_id"].nunique(), 65752)

    def test_late_rate_reconciles(self):
        rate = round(100*self.active["is_late"].mean(), 2)
        self.assertEqual(rate, self.m["headline"]["late_rate_active_pct"])
        self.assertAlmostEqual(rate, 57.29, places=2)

    def test_status_matches_day_arithmetic(self):
        # Delivery Status late flag must agree with actual > scheduled
        mismatch = (self.active["is_late"] != self.active["late_by_days"]).sum()
        self.assertEqual(int(mismatch), self.m["dataset"]["status_vs_days_mismatches_active"])

    def test_first_class_always_late(self):
        fc = self.active[self.active["shipping_mode"]=="First Class"]
        self.assertTrue((fc["actual_days"]==2).all())
        self.assertTrue((fc["scheduled_days"]==1).all())
        self.assertEqual(fc["is_late"].mean(), 1.0)

    def test_mode_table_sums(self):
        t = rate_table(self.active, "shipping_mode")
        self.assertEqual(t["lines"].sum(), len(self.active))
        self.assertEqual(t["late"].sum(), int(self.active["is_late"].sum()))

    def test_realignment_improves(self):
        p = self.m["promise_realignment"]
        self.assertLess(p["late_rate_after_median_promise_pct"],
                        self.m["headline"]["late_rate_active_pct"])

if __name__ == "__main__":
    unittest.main()
