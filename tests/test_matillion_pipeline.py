"""Unit tests for the Matillion ELT Orchestration & Transformation pipeline."""

import json
import pathlib
import sqlite3
import tempfile
import unittest
from contextlib import closing

from src.matillion_runner import MatillionRunner


class TestMatillionPipeline(unittest.TestCase):
    def setUp(self) -> None:
        self.project_root = pathlib.Path(__file__).resolve().parent.parent
        self.tmp = tempfile.TemporaryDirectory()
        self.db_path = pathlib.Path(self.tmp.name) / "test_warehouse.db"

    def tearDown(self) -> None:
        self.tmp.cleanup()

    def test_orchestration_and_transformation_pushdown(self) -> None:
        runner = MatillionRunner(project_root=self.project_root, db_path=self.db_path)
        result = runner.run_orchestration()
        self.assertEqual(result["status"], "SUCCESS")

        with closing(sqlite3.connect(self.db_path)) as conn:
            # 8 raw rows -> 1 missing customer_id (ORD-1005), 1 negative qty (ORD-1006), 1 dup (ORD-1002) = 5 valid
            fact_count = conn.execute("SELECT COUNT(*) FROM fact_orders").fetchone()[0]
            self.assertEqual(fact_count, 5)

            row = conn.execute(
                "SELECT customer_name, customer_tier, product_name, total_amount, order_tier "
                "FROM fact_orders WHERE order_id = 'ORD-1001'"
            ).fetchone()
            self.assertEqual(row, ("Alice Johnson", "GOLD", "Wireless Mouse", 51.0, "LOW"))

            platinum_row = conn.execute(
                "SELECT customer_tier, total_amount, order_tier FROM fact_orders WHERE order_id = 'ORD-1003'"
            ).fetchone()
            self.assertEqual(platinum_row, ("PLATINUM", 450.0, "HIGH"))

            monthly_rows = conn.execute("SELECT COUNT(*) FROM fact_orders_monthly").fetchone()[0]
            self.assertEqual(monthly_rows, 4)

        export_file = self.project_root / "output" / "analytics_export.jsonl"
        self.assertTrue(export_file.exists())
        exported = [json.loads(line) for line in export_file.read_text(encoding="utf-8").splitlines() if line]
        self.assertEqual(len(exported), 4)


if __name__ == "__main__":
    unittest.main()
