"""Time the /reports/daily query against health.db.

    python scripts/benchmark.py               # with idx_appointments_date
    python scripts/benchmark.py --drop-index  # drop the index first
"""
import argparse
import sqlite3
import statistics
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from config import db_path

SQL = (
    'SELECT appointment_date AS "date", COUNT(*) AS "count", SUM(fee) AS "total"'
    " FROM appointments GROUP BY appointment_date ORDER BY appointment_date ASC"
)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--runs", type=int, default=5)
    parser.add_argument("--drop-index", action="store_true")
    args = parser.parse_args()

    conn = sqlite3.connect(db_path())
    if args.drop_index:
        conn.execute("DROP INDEX IF EXISTS idx_appointments_date")
        conn.commit()

    plan = [row[3] for row in conn.execute("EXPLAIN QUERY PLAN " + SQL).fetchall()]
    count = conn.execute("SELECT COUNT(*) FROM appointments").fetchone()[0]
    times = []
    for _ in range(args.runs):
        start = time.perf_counter()
        rows = conn.execute(SQL).fetchall()
        times.append((time.perf_counter() - start) * 1000)
    conn.close()

    print(f"appointments: {count:,}")
    print(f"index used: {'no' if args.drop_index else 'yes (idx_appointments_date)'}")
    print(f"rows returned: {len(rows)}")
    print(f"runs ms: {[round(t, 1) for t in times]}")
    print(f"median ms: {statistics.median(times):.1f}")
    print(f"plan: {plan}")


if __name__ == "__main__":
    main()
