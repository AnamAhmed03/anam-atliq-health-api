"""Database connection. Done for you."""
import sqlite3

from config import db_path


def connect() -> sqlite3.Connection:
    conn = sqlite3.connect(db_path())
    conn.row_factory = sqlite3.Row          # rows behave like dicts: row["order_id"]
    conn.execute("PRAGMA foreign_keys = ON")
    return conn
