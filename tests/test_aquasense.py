"""Backend tests. Run from the project folder:  python -m unittest -v"""

import os
import sys
import tempfile
import unittest
from datetime import date, datetime, timedelta

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from aquasense.core import AquaSense
from aquasense.database import SQLiteDatabase
from aquasense.demo import DemoDataGenerator
from aquasense.models import ValidationError
from aquasense.reports import ChartBuilder


class AquaSenseTests(unittest.TestCase):
    def setUp(self):
        self.core = AquaSense(SQLiteDatabase(":memory:"))
        self.tmp = tempfile.TemporaryDirectory()

    def tearDown(self):
        self.core.close()
        self.tmp.cleanup()

    # ------------------------------------------------ module 1: quality
    def test_safe_reading_creates_no_alert(self):
        reading, alerts = self.core.quality.record_reading(7.2, 300, 1.0, 24)
        self.assertIsNotNone(reading.reading_id)
        self.assertEqual(alerts, [])

    def test_unsafe_reading_creates_alerts(self):
        _, alerts = self.core.quality.record_reading(9.4, 800, 1.0, 24)
        self.assertEqual(len(alerts), 2)           # pH and TDS
        self.assertEqual(self.core.alerts.active_count(), 2)

    def test_validation_rejects_bad_input(self):
        for args in [("abc", 300, 1, 24), (15, 300, 1, 24), (7, -5, 1, 24),
                     (7, 300, "", 24), (7, 300, 1, 500), ("nan", 300, 1, 24)]:
            with self.assertRaises(ValidationError, msg=str(args)):
                self.core.quality.record_reading(*args)
        self.assertEqual(len(self.core.quality.history()), 0)

    def test_future_time_rejected(self):
        future = datetime.now() + timedelta(days=2)
        with self.assertRaises(ValidationError):
            self.core.quality.record_reading(7, 300, 1, 24, when=future)

    def test_search_by_date_and_delete(self):
        for d in (1, 2, 3):
            when = datetime(2026, 11, d, 8, 0)
            self.core.quality.record_reading(7.0, 300, 1, 24, when=when)
        found = self.core.quality.history(date(2026, 11, 2), date(2026, 11, 2))
        self.assertEqual(len(found), 1)
        self.core.quality.delete(found[0].reading_id)
        self.assertEqual(len(self.core.quality.history()), 2)

    # ------------------------------------------- module 2: consumption
    def test_consumption_totals_and_average(self):
        for i, q in enumerate((400, 500, 600)):
            self.core.consumption.record(date.today() - timedelta(days=3 - i), q)
        self.assertEqual(self.core.consumption.total(), 1500)
        self.assertEqual(self.core.consumption.average(), 500)

    def test_duplicate_day_rejected(self):
        self.core.consumption.record("2026-11-01", 400)
        with self.assertRaises(ValidationError):
            self.core.consumption.record("2026-11-01", 410)

    def test_bad_quantity_rejected(self):
        for q in ("", "x", 0, -10, 10 ** 7):
            with self.assertRaises(ValidationError, msg=str(q)):
                self.core.consumption.record("2026-11-01", q)

    def test_spike_alert(self):
        base = date.today() - timedelta(days=6)
        for i in range(5):
            _, alert = self.core.consumption.record(base + timedelta(days=i), 400)
            self.assertIsNone(alert)
        _, alert = self.core.consumption.record(base + timedelta(days=5), 700)
        self.assertIsNotNone(alert)
        self.assertEqual(alert.alert_type, "CONSUMPTION")

    def test_normal_day_no_spike(self):
        base = date.today() - timedelta(days=6)
        for i in range(6):
            _, alert = self.core.consumption.record(base + timedelta(days=i), 400 + i * 5)
            self.assertIsNone(alert)

    def test_month_comparison(self):
        first = date.today().replace(day=1)
        last_month = (first - timedelta(days=1)).replace(day=10)
        self.core.consumption.record(last_month, 400)
        self.core.consumption.record(first, 500)
        result = self.core.consumption.month_comparison()
        self.assertEqual(result["last_daily_avg"], 400)
        self.assertEqual(result["this_daily_avg"], 500)
        self.assertAlmostEqual(result["change_percent"], 25.0)

    # --------------------------------------------- module 3: analytics
    def test_quality_stats(self):
        self.core.quality.record_reading(7.0, 300, 1, 24)
        self.core.quality.record_reading(9.0, 300, 1, 24)
        stats = self.core.analytics.quality_stats()
        ph = stats[stats["Parameter"] == "pH"].iloc[0]
        self.assertEqual(ph["Average"], 8.0)
        self.assertEqual(ph["Minimum"], 7.0)
        self.assertEqual(ph["Maximum"], 9.0)
        self.assertEqual(ph["Out of limits"], 1)

    def test_period_stats_and_compare_days(self):
        for i, q in enumerate((100, 200, 300)):
            self.core.consumption.record(date(2026, 10, 1) + timedelta(days=i), q)
        monthly = self.core.analytics.period_stats(freq="M")
        self.assertEqual(monthly.iloc[0]["Total (L)"], 600)
        self.assertEqual(len(self.core.analytics.period_stats(freq="W")), 1)
        cmp = self.core.analytics.compare_days(date(2026, 10, 1), date(2026, 10, 3))
        self.assertEqual(cmp["difference"], 200)
        self.assertEqual(cmp["percent"], 200)
        with self.assertRaises(ValidationError):
            self.core.analytics.compare_days(date(2026, 10, 1), date(2026, 9, 1))

    def test_empty_database_is_safe(self):
        self.assertTrue(self.core.analytics.quality_stats().empty)
        self.assertEqual(self.core.analytics.consumption_summary()["days"], 0)
        self.assertTrue(self.core.analytics.period_stats().empty)

    # ------------------------------------------------ module 4: alerts
    def test_acknowledge_alert(self):
        self.core.quality.record_reading(9.4, 300, 1, 24)
        alert = self.core.alerts.history()[0]
        self.core.alerts.acknowledge(alert.alert_id)
        self.assertEqual(self.core.alerts.active_count(), 0)
        self.assertEqual(len(self.core.alerts.history(status="ACKNOWLEDGED")), 1)

    def test_listener_is_notified(self):
        seen = []
        self.core.alerts.subscribe(seen.append)
        self.core.quality.record_reading(5.0, 300, 1, 24)
        self.assertEqual(len(seen), 1)

    # ------------------------------------------------ module 6: reports
    def test_csv_and_pdf_and_charts(self):
        DemoDataGenerator(self.core).generate(days=14)
        out = self.tmp.name
        for name, fn in (("r.csv", self.core.csv.export_readings),
                         ("c.csv", self.core.csv.export_consumption),
                         ("a.csv", self.core.csv.export_alerts)):
            path = fn(os.path.join(out, name))
            with open(path, encoding="utf-8") as fh:
                self.assertGreater(len(fh.readlines()), 1, name)
        start, end = date.today() - timedelta(days=13), date.today()
        pdf = self.core.pdf.generate(start, end, os.path.join(out, "report.pdf"))
        with open(pdf, "rb") as fh:
            self.assertEqual(fh.read(4), b"%PDF")
        df = self.core.analytics.consumption_df()
        ChartBuilder.consumption_chart(df).savefig(os.path.join(out, "c.png"))
        ChartBuilder.quality_chart(self.core.analytics.readings_df(), "ph")
        ChartBuilder.period_chart(self.core.analytics.period_stats(freq="W"))
        self.assertTrue(os.path.getsize(os.path.join(out, "c.png")) > 1000)

    def test_empty_pdf_and_charts(self):
        pdf = self.core.pdf.generate(date.today(), date.today(),
                                     os.path.join(self.tmp.name, "empty.pdf"))
        self.assertTrue(os.path.getsize(pdf) > 500)
        ChartBuilder.consumption_chart(self.core.analytics.consumption_df())
        ChartBuilder.quality_overview(self.core.analytics.readings_df())

    def test_demo_data(self):
        result = DemoDataGenerator(self.core).generate(days=30)
        self.assertEqual(result["consumption_days"], 30)
        self.assertGreater(result["readings"], 50)
        self.assertEqual(DemoDataGenerator(self.core).generate(days=30)["consumption_days"], 0)


if __name__ == "__main__":
    unittest.main()
