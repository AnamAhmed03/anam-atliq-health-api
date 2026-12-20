"""Load the CSVs for your industry into SQLite. Done for you.

    python src/load_data.py

If src/schema.sql has CREATE TABLE statements, they run first and the CSV rows are
added to your tables. Otherwise pandas creates plain tables.
"""
import re
import sqlite3
from pathlib import Path

import pandas as pd

from config import DATA, PEOPLE, RECORDS, THINGS, db_path

SCHEMA = Path(__file__).with_name("schema.sql")


def build(path: Path | None = None) -> Path:
    path = Path(path or db_path())
    if path.exists():
        path.unlink()
    conn = sqlite3.connect(path)
    sql = SCHEMA.read_text(encoding="utf-8") if SCHEMA.exists() else ""
    has_schema = bool(re.search(r"^\s*CREATE\s+TABLE", sql, flags=re.I | re.M))
    if has_schema:
        conn.executescript(sql)
    for t in (PEOPLE, THINGS, RECORDS):          # parents first, so foreign keys hold
        df = pd.read_csv(DATA / t["csv"])
        df.to_sql(t["table"], conn, if_exists="append", index=False)
    conn.commit()
    conn.close()
    return path


if __name__ == "__main__":
    p = build()
    conn = sqlite3.connect(p)
    for t in (PEOPLE, THINGS, RECORDS):
        n = conn.execute(f'SELECT COUNT(*) FROM {t["table"]}').fetchone()[0]
        print(f'{t["table"]:<16} {n:>6,} rows')
    print(f"Database ready: {p.name}")
