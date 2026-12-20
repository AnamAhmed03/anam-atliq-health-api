import os
import sys
from pathlib import Path

import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from config import DATA, PEOPLE, RECORDS, REPORTS, SPEC, THINGS  # noqa: E402


@pytest.fixture
def frames():
    return {k: pd.read_csv(DATA / t["csv"]) for k, t in (("people", PEOPLE), ("things", THINGS), ("records", RECORDS))}


@pytest.fixture
def client(tmp_path, monkeypatch):
    """A fresh database for every test, so tests never affect each other."""
    monkeypatch.setenv("DB_PATH", str(tmp_path / "test.db"))
    from load_data import build
    build()
    from fastapi.testclient import TestClient
    from main import app
    return TestClient(app)
