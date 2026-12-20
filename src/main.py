"""AtliQ Health API. Run it with:

    uvicorn main:app --reload --app-dir src

then open http://127.0.0.1:8000/docs
"""
import os
import sqlite3

from fastapi import Depends, FastAPI, HTTPException, Query, Response, Security
from fastapi.security import APIKeyHeader

from config import PEOPLE, RECORDS, REPORTS, SPEC, THINGS
from db import connect
from models import AppointmentIn, AppointmentOut, StatusUpdate

T, KEY = RECORDS["table"], RECORDS["key"]
DATE, AMOUNT, STATUS = RECORDS["date"], RECORDS["amount"], RECORDS["status"]

app = FastAPI(title=f'{SPEC["company"]} API', version="0.1.0")

api_key_header = APIKeyHeader(name="X-API-Key", auto_error=False)


def require_api_key(key: str | None = Security(api_key_header)):
    expected = os.getenv("API_KEY")
    if expected and key != expected:
        raise HTTPException(401, "Invalid or missing API key")


@app.get("/health")
def health():
    """Done for you."""
    try:
        with connect() as conn:
            n = conn.execute(f"SELECT COUNT(*) FROM {T}").fetchone()[0]
    except sqlite3.OperationalError:
        raise HTTPException(503, "No data yet. Run: python src/load_data.py")
    return {"status": "ok", "company": SPEC["company"], T: n}


# ---------- CRUD ----------

@app.get(f"/{T}", response_model=list[AppointmentOut], dependencies=[Depends(require_api_key)])
def list_records(status: str | None = None, limit: int = 50, offset: int = Query(0, ge=0)):
    sql = f"SELECT * FROM {T}"
    params = []
    if status is not None:
        sql += f" WHERE {STATUS} = ?"
        params.append(status)
    sql += f" ORDER BY {DATE} DESC, {KEY} DESC LIMIT ? OFFSET ?"
    params.extend([limit, offset])
    with connect() as conn:
        rows = conn.execute(sql, params).fetchall()
    return [dict(row) for row in rows]


@app.get(f"/{T}/{{record_id}}", response_model=AppointmentOut, dependencies=[Depends(require_api_key)])
def get_record(record_id: str):
    with connect() as conn:
        row = conn.execute(f"SELECT * FROM {T} WHERE {KEY} = ?", (record_id,)).fetchone()
    if row is None:
        raise HTTPException(404, f"{KEY} not found: {record_id}")
    return dict(row)


@app.post(f"/{T}", status_code=201, response_model=AppointmentOut, dependencies=[Depends(require_api_key)])
def create_record(body: AppointmentIn):
    with connect() as conn:
        patient = conn.execute(
            f"SELECT 1 FROM {PEOPLE['table']} WHERE {PEOPLE['key']} = ?", (body.patient_id,)
        ).fetchone()
        if patient is None:
            raise HTTPException(400, f"{PEOPLE['key']} does not exist: {body.patient_id}")
        doctor = conn.execute(
            f"SELECT 1 FROM {THINGS['table']} WHERE {THINGS['key']} = ?", (body.doctor_id,)
        ).fetchone()
        if doctor is None:
            raise HTTPException(400, f"{THINGS['key']} does not exist: {body.doctor_id}")

        prefix = RECORDS["id_prefix"]
        row = conn.execute(
            f"SELECT MAX(CAST(SUBSTR({KEY}, {len(prefix) + 1}) AS INTEGER)) FROM {T}"
        ).fetchone()
        next_number = (row[0] or 10000) + 1
        new_id = f"{prefix}{next_number}"

        conn.execute(
            f"INSERT INTO {T} ({KEY}, {RECORDS['person']}, {RECORDS['thing']}, {DATE}, {AMOUNT}, {STATUS})"
            " VALUES (?, ?, ?, ?, ?, ?)",
            (
                new_id,
                body.patient_id,
                body.doctor_id,
                body.appointment_date.isoformat(),
                body.fee,
                body.status,
            ),
        )
        conn.commit()
        created = conn.execute(f"SELECT * FROM {T} WHERE {KEY} = ?", (new_id,)).fetchone()
    return dict(created)


@app.patch(f"/{T}/{{record_id}}", response_model=AppointmentOut, dependencies=[Depends(require_api_key)])
def update_status(record_id: str, body: StatusUpdate):
    with connect() as conn:
        row = conn.execute(f"SELECT * FROM {T} WHERE {KEY} = ?", (record_id,)).fetchone()
        if row is None:
            raise HTTPException(404, f"{KEY} not found: {record_id}")
        conn.execute(
            f"UPDATE {T} SET {STATUS} = ? WHERE {KEY} = ?", (body.status, record_id)
        )
        conn.commit()
        updated = conn.execute(f"SELECT * FROM {T} WHERE {KEY} = ?", (record_id,)).fetchone()
    return dict(updated)


@app.delete(f"/{T}/{{record_id}}", status_code=204, dependencies=[Depends(require_api_key)])
def delete_record(record_id: str):
    with connect() as conn:
        row = conn.execute(f"SELECT 1 FROM {T} WHERE {KEY} = ?", (record_id,)).fetchone()
        if row is None:
            raise HTTPException(404, f"{KEY} not found: {record_id}")
        conn.execute(f"DELETE FROM {T} WHERE {KEY} = ?", (record_id,))
        conn.commit()
    return Response(status_code=204)


# ---------- Reports ----------

@app.get("/reports/daily", dependencies=[Depends(require_api_key)])
def report_daily():
    with connect() as conn:
        rows = conn.execute(
            f'SELECT {DATE} AS "date", COUNT(*) AS "count", SUM({AMOUNT}) AS "total"'
            f" FROM {T} GROUP BY {DATE} ORDER BY {DATE} ASC"
        ).fetchall()
    return [dict(row) for row in rows]


@app.get("/reports/top", dependencies=[Depends(require_api_key)])
def report_top(limit: int = 5):
    rank_by = REPORTS["top"]["rank_by"]
    if rank_by not in {"count", "total"}:
        raise HTTPException(500, f"Unsupported rank_by: {rank_by}")
    thing_key = THINGS["key"]
    with connect() as conn:
        rows = conn.execute(
            f"SELECT d.{thing_key} AS id, d.name AS name, COUNT(*) AS \"count\","
            f" SUM(a.{AMOUNT}) AS \"total\""
            f" FROM {T} a JOIN {THINGS['table']} d ON d.{thing_key} = a.{RECORDS['thing']}"
            f" GROUP BY d.{thing_key}, d.name"
            f' ORDER BY "{rank_by}" DESC, d.{thing_key} ASC LIMIT ?',
            (limit,),
        ).fetchall()
    return [dict(row) for row in rows]


@app.get("/reports/attention", dependencies=[Depends(require_api_key)])
def report_attention():
    statuses = REPORTS["attention"]["statuses"]
    if not statuses:
        return []
    placeholders = ", ".join("?" for _ in statuses)
    with connect() as conn:
        rows = conn.execute(
            f"SELECT * FROM {T} WHERE {STATUS} IN ({placeholders})"
            f" ORDER BY {DATE} ASC, {KEY} ASC",
            statuses,
        ).fetchall()
    return [dict(row) for row in rows]
