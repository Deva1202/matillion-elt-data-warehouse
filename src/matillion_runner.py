"""Matillion ELT Simulator & Runner: executes Orchestration + Transformation jobs using Pushdown SQL."""

import csv
import json
import pathlib
import sqlite3
from contextlib import closing
from typing import Any, Dict, List


class MatillionRunner:
    """Executes Matillion Orchestration and Transformation JSON definitions against a warehouse."""

    def __init__(self, project_root: pathlib.Path, db_path: pathlib.Path) -> None:
        self.project_root = project_root
        self.db_path = db_path
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self.trace: List[Dict[str, Any]] = []

    def _load_json(self, rel_path: str) -> Dict[str, Any]:
        return json.loads((self.project_root / rel_path).read_text(encoding="utf-8"))

    def _s3_load_csv(self, conn: sqlite3.Connection, csv_path: pathlib.Path, table: str) -> int:
        with csv_path.open(encoding="utf-8") as fh:
            rows = list(csv.DictReader(fh))
        if not rows:
            return 0
        cols = list(rows[0].keys())
        placeholders = ", ".join(["?"] * len(cols))
        conn.execute(f"DROP TABLE IF EXISTS {table}")
        col_defs = ", ".join([f"{c} TEXT" for c in cols])
        conn.execute(f"CREATE TABLE {table} ({col_defs})")
        conn.executemany(
            f"INSERT INTO {table} ({', '.join(cols)}) VALUES ({placeholders})",
            [[r[c] for c in cols] for r in rows],
        )
        conn.commit()
        return len(rows)

    def _run_transformation(self, conn: sqlite3.Connection, trans_job_name: str) -> Dict[str, int]:
        trans_def = self._load_json(f"matillion_jobs/{trans_job_name}.json")
        pushdown_sql = (self.project_root / "sql" / "02_transformation_pushdown.sql").read_text(encoding="utf-8")
        conn.executescript(pushdown_sql)
        fact_count = conn.execute("SELECT COUNT(*) FROM fact_orders").fetchone()[0]
        monthly_count = conn.execute("SELECT COUNT(*) FROM fact_orders_monthly").fetchone()[0]
        self.trace.append(
            {
                "job": trans_def["job_name"],
                "type": "TRANSFORMATION",
                "components_executed": [c["id"] for c in trans_def["components"]],
                "fact_orders_rows": fact_count,
                "fact_orders_monthly_rows": monthly_count,
            }
        )
        return {"fact_orders": fact_count, "fact_orders_monthly": monthly_count}

    def _s3_unload_jsonl(self, conn: sqlite3.Connection, table: str, out_path: pathlib.Path) -> int:
        out_path.parent.mkdir(parents=True, exist_ok=True)
        conn.row_factory = sqlite3.Row
        rows = [dict(r) for r in conn.execute(f"SELECT * FROM {table}").fetchall()]
        with out_path.open("w", encoding="utf-8") as fh:
            for row in rows:
                fh.write(json.dumps(row) + "\n")
        return len(rows)

    def run_orchestration(self, orch_rel_path: str = "matillion_jobs/orch_orders_elt.json") -> Dict[str, Any]:
        orch = self._load_json(orch_rel_path)
        variables = orch.get("variables", {})
        comp_map = {c["id"]: c for c in orch["components"]}

        with closing(sqlite3.connect(self.db_path)) as conn:
            current_id = "start_1"
            while current_id:
                comp = comp_map[current_id]
                ctype = comp["type"]

                if ctype == "Start":
                    self.trace.append({"component": current_id, "type": ctype, "status": "SUCCESS"})
                    current_id = comp.get("next_success")
                elif ctype == "S3 Load":
                    src = self.project_root / variables["s3_raw_path"] / comp["source_file"]
                    loaded = self._s3_load_csv(conn, src, comp["target_table"])
                    self.trace.append(
                        {"component": current_id, "type": ctype, "table": comp["target_table"], "rows_loaded": loaded}
                    )
                    current_id = comp.get("next_success")
                elif ctype == "Run Transformation":
                    counts = self._run_transformation(conn, comp["transformation_job"])
                    self.trace.append({"component": current_id, "type": ctype, "output_counts": counts})
                    current_id = comp.get("next_success")
                elif ctype == "S3 Unload":
                    out_file = self.project_root / comp["target_file"]
                    exported = self._s3_unload_jsonl(conn, comp["source_table"], out_file)
                    self.trace.append(
                        {"component": current_id, "type": ctype, "target_file": str(out_file), "rows_exported": exported}
                    )
                    current_id = comp.get("next_success")
                elif ctype == "End Success":
                    self.trace.append({"component": current_id, "type": ctype, "status": "COMPLETED"})
                    break
                else:
                    raise RuntimeError(f"Unsupported component type: {ctype}")

        return {"job_name": orch["job_name"], "status": "SUCCESS", "trace": self.trace}


def main() -> None:
    root = pathlib.Path(__file__).resolve().parent.parent
    runner = MatillionRunner(project_root=root, db_path=root / "output" / "warehouse.db")
    result = runner.run_orchestration()
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
