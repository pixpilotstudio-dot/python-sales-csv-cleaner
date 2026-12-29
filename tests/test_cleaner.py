import csv
import subprocess
import sys
import tempfile
import unittest
from decimal import Decimal
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import sales_csv_cleaner as cleaner


class CleanerTests(unittest.TestCase):
    def test_dates(self):
        for value in ("12/03/2026", "2026/12/03", "Dec 03, 2026", "2026-12-03"):
            self.assertEqual(cleaner.parse_date(value), "2026-12-03")
        self.assertIsNone(cleaner.parse_date("bad-date"))
        self.assertIsNone(cleaner.parse_date("02/30/2026"))

    def test_money_and_quantity(self):
        self.assertEqual(cleaner.parse_money(" $1,250.50 "), Decimal("1250.50"))
        self.assertEqual(cleaner.parse_money("1.005"), Decimal("1.01"))
        for value in ("NaN", "Infinity", "-1", "1,2", ""):
            self.assertIsNone(cleaner.parse_money(value))
        self.assertIsNone(cleaner.parse_int("-1"))
        self.assertIsNone(cleaner.parse_int("1.5"))

    def test_sample(self):
        rows, anomalies = cleaner.clean_sales_csv(ROOT / "raw_sales.csv")
        self.assertEqual(len(rows), 5)
        self.assertEqual(sum(int(row["quantity"]) for row in rows), 11)
        self.assertEqual(sum(Decimal(row["line_total"]) for row in rows), Decimal("1413.48"))
        self.assertEqual(len(anomalies), 3)
        self.assertIn("Duplicate order_id", anomalies[0])
        self.assertIn("bad-date", anomalies[1])
        self.assertIn("Invalid quantity '-1'", anomalies[2])

    def test_invalid_first_row_does_not_reserve_id(self):
        with tempfile.TemporaryDirectory() as directory:
            source = Path(directory) / "input.csv"
            source.write_text(
                "order_id,date,product,category,quantity,unit_price\n"
                "a,bad-date,mouse,devices,1,5\n"
                "A,2026-12-01,mouse,devices,1,5\n",
                encoding="utf-8",
            )
            rows, anomalies = cleaner.clean_sales_csv(source)
            self.assertEqual([row["order_id"] for row in rows], ["A"])
            self.assertEqual(len(anomalies), 1)

    def test_missing_headers(self):
        with tempfile.TemporaryDirectory() as directory:
            source = Path(directory) / "input.csv"
            source.write_text("order_id,date\na,2026-12-01\n", encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "Missing required columns"):
                cleaner.clean_sales_csv(source)

    def test_cli_outputs(self):
        with tempfile.TemporaryDirectory() as directory:
            clean = Path(directory) / "clean.csv"
            report = Path(directory) / "report.md"
            subprocess.run(
                [sys.executable, str(ROOT / "sales_csv_cleaner.py"), str(ROOT / "raw_sales.csv"),
                 "--out-csv", str(clean), "--out-report", str(report)],
                check=True, capture_output=True, text=True,
            )
            with clean.open(encoding="utf-8", newline="") as handle:
                self.assertEqual(len(list(csv.DictReader(handle))), 5)
            self.assertIn("$1,413.48", report.read_text(encoding="utf-8"))

    def test_cli_rejects_overwriting_input(self):
        with tempfile.TemporaryDirectory() as directory:
            source = Path(directory) / "input.csv"
            source.write_text("unchanged", encoding="utf-8")
            result = subprocess.run(
                [sys.executable, str(ROOT / "sales_csv_cleaner.py"), str(source),
                 "--out-csv", str(source), "--out-report", str(Path(directory) / "report.md")],
                capture_output=True, text=True,
            )
            self.assertNotEqual(result.returncode, 0)
            self.assertEqual(source.read_text(encoding="utf-8"), "unchanged")


if __name__ == "__main__":
    unittest.main()
