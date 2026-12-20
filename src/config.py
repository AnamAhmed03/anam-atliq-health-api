"""Shared settings for the AtliQ Health API."""
import os
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"

COMPANY = "AtliQ Health"

SPEC = {
    "company": COMPANY,
    "industry": "Healthcare",
    "people": {"table": "patients", "key": "patient_id", "csv": "patients.csv"},
    "things": {"table": "doctors", "key": "doctor_id", "csv": "doctors.csv"},
    "records": {
        "table": "appointments",
        "key": "appointment_id",
        "csv": "appointments.csv",
        "id_prefix": "APT-",
        "person": "patient_id",
        "thing": "doctor_id",
        "date": "appointment_date",
        "amount": "fee",
        "status": "status",
        "statuses": ["scheduled", "completed", "cancelled", "no_show"],
        "status_weights": [0.08, 0.72, 0.1, 0.1],
    },
    "reports": {
        "daily": "Appointments by day",
        "top": {"title": "Busiest doctors", "rank_by": "count"},
        "attention": {"title": "No-shows", "statuses": ["no_show"]},
    },
}

PEOPLE, THINGS, RECORDS, REPORTS = (
    SPEC["people"],
    SPEC["things"],
    SPEC["records"],
    SPEC["reports"],
)


def db_path() -> Path:
    """The SQLite file. Tests point DB_PATH at a temporary file."""
    return Path(os.getenv("DB_PATH", str(ROOT / "health.db")))
