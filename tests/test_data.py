"""Checks on the dataset and the loader. These pass out of the box."""
import sqlite3

from config import PEOPLE, RECORDS, THINGS


def test_ids_are_unique(frames):
    for name, t in (("people", PEOPLE), ("things", THINGS), ("records", RECORDS)):
        assert frames[name][t["key"]].is_unique


def test_records_point_to_real_people_and_things(frames):
    r = frames["records"]
    assert r[RECORDS["person"]].isin(frames["people"][PEOPLE["key"]]).all()
    assert r[RECORDS["thing"]].isin(frames["things"][THINGS["key"]]).all()


def test_statuses_are_known(frames):
    assert frames["records"][RECORDS["status"]].isin(RECORDS["statuses"]).all()


def test_loader_builds_every_table(tmp_path, monkeypatch, frames):
    monkeypatch.setenv("DB_PATH", str(tmp_path / "t.db"))
    from load_data import build
    conn = sqlite3.connect(build())
    for name, t in (("people", PEOPLE), ("things", THINGS), ("records", RECORDS)):
        assert conn.execute(f'SELECT COUNT(*) FROM {t["table"]}').fetchone()[0] == len(frames[name])
