# AtliQ Health API

A small business API for a healthcare provider, built with **Python, FastAPI and SQLite**. It replaces spreadsheet-based appointment tracking with a validated REST API, a relational database with real constraints, and three SQL reports the business uses.

**Domain:** AtliQ Health — patients, doctors and appointments 
---

## What it does

- Stores `patients`, `doctors` and `appointments` in SQLite with primary keys, foreign keys, `CHECK` constraints and indexes.
- Exposes validated CRUD endpoints for appointments, documented interactively at `/docs`.
- Serves three reports straight from SQL: **appointments by day**, **busiest doctors**, and **no-shows**.
- Passes **18 automated tests** covering the data layer and the full API contract.
- Optional stretch features: **API-key auth** (off unless `API_KEY` is set) and **pagination** (`limit` + `offset`).

## API docs

Interactive Swagger UI at `/docs`:

![AtliQ Health API Swagger UI](docs/screenshots/swagger-docs.png)

## Tech stack

Python 3.11+ · FastAPI · Pydantic v2 · SQLite (stdlib `sqlite3`) · pandas (CSV loading at setup only) · pytest · httpx

## Data model

| Table | Columns | Constraints |
|---|---|---|
| `patients` | `patient_id` (TEXT), `name` (TEXT), `plan` (TEXT), `city` (TEXT) | PK `patient_id`; `name NOT NULL` |
| `doctors` | `doctor_id` (TEXT), `name` (TEXT), `specialty` (TEXT), `fee` (REAL) | PK `doctor_id`; `name NOT NULL` |
| `appointments` | `appointment_id` (TEXT), `patient_id` (TEXT), `doctor_id` (TEXT), `appointment_date` (TEXT, ISO), `fee` (REAL), `status` (TEXT) | PK `appointment_id`; FKs → `patients`, `doctors`; `fee > 0`; status in `scheduled`, `completed`, `cancelled`, `no_show` |

Indexes on `appointments`: `(appointment_date)`, `(status, appointment_date)`, `(doctor_id)`.

Foreign keys are enforced on every connection (`PRAGMA foreign_keys = ON`). The loader builds the database from `data/*.csv` (120 patients, 12 doctors, 1,000 appointments).

## API endpoints

| Method | Path | What it does | Success | Errors |
|---|---|---|---|---|
| GET | `/health` | Service status, company and appointment count | 200 | 503 if DB not loaded |
| GET | `/appointments` | List records, newest first. Query: `status` (optional), `limit` (default 50), `offset` (default 0) | 200 | 422 invalid `offset` |
| GET | `/appointments/{appointment_id}` | Fetch one record | 200 | 404 |
| POST | `/appointments` | Create a validated appointment and generate the next `APT-` id | 201 | 400 unknown patient/doctor; 422 invalid body |
| PATCH | `/appointments/{appointment_id}` | Update `status` | 200 | 404 missing; 422 invalid status |
| DELETE | `/appointments/{appointment_id}` | Delete a record | 204 | 404 missing |
| GET | `/reports/daily` | Appointments per day, oldest first: `{date, count, total}` | 200 | — |
| GET | `/reports/top?limit=5` | Busiest doctors: `{id, name, count, total}`, ranked by `count` desc, ties by id asc | 200 | — |
| GET | `/reports/attention` | `no_show` appointments, ordered by date then id | 200 | — |

Request validation (`src/models.py`): `fee` must be strictly positive; `status` must be one of the four allowed values. Swagger UI at `/docs` shows every endpoint, schema and status code.

### Optional API key

By default the API is open. Set `API_KEY` in the environment to require an `X-API-Key` header on CRUD and report endpoints:

```bash
API_KEY=secret uvicorn main:app --app-dir src   # PowerShell: $env:API_KEY="secret"; uvicorn main:app --app-dir src
curl -H "X-API-Key: secret" http://127.0.0.1:8000/appointments?limit=3
```

Missing or wrong key returns `401`. `/health` and `/docs` stay open; in Swagger UI use **Authorize** to send the key. With `API_KEY` unset, all 18 tests pass unchanged.

### Pagination

`GET /appointments?limit=5&offset=5` returns the next 5 records in the stable order `appointment_date DESC, appointment_id DESC`; pages do not overlap.

## Reports (SQL)

**Daily** — appointments by day, oldest first:

```sql
SELECT appointment_date AS "date", COUNT(*) AS "count", SUM(fee) AS "total"
FROM appointments
GROUP BY appointment_date
ORDER BY appointment_date ASC;
```

**Top doctors** — rank by `REPORTS["top"]["rank_by"]` from `src/config.py` (`count` for health):

```sql
SELECT d.doctor_id AS id, d.name AS name, COUNT(*) AS "count", SUM(a.fee) AS "total"
FROM appointments a
JOIN doctors d ON d.doctor_id = a.doctor_id
GROUP BY d.doctor_id, d.name
ORDER BY "count" DESC, d.doctor_id ASC
LIMIT ?;
```

**Attention (no-shows)** — statuses come from `REPORTS["attention"]["statuses"]`:

```sql
SELECT * FROM appointments
WHERE status IN ('no_show')
ORDER BY appointment_date ASC, appointment_id ASC;
```

## Project structure

```text
atliq-health-api/
├── data/                 # patients.csv, doctors.csv, appointments.csv
├── src/
│   ├── config.py         # paths and health constants
│   ├── db.py             # SQLite connection (foreign keys ON)
│   ├── schema.sql        # tables, keys, checks, indexes
│   ├── models.py         # Pydantic request/response models
│   ├── load_data.py      # builds health.db from CSVs
│   └── main.py           # FastAPI app: health, CRUD, reports
├── tests/                # 18 tests: data checks + API contract
├── docs/
│   ├── notes.md          # revision notes + proof answers
│   └── screenshots/swagger-docs.png
├── scripts/
│   ├── make_data.py      # optional synthetic data generator
│   └── benchmark.py      # times the daily report at 1M rows
├── requirements.txt
├── pytest.ini
├── PRD.md                # product requirements
├── tasks.md              # phased build checklist
└── LICENSE.md
```

## Run in 5 minutes

Prerequisites: Python 3.11+.

```bash
python -m venv .venv
source .venv/bin/activate            # Windows PowerShell: .venv\Scripts\Activate.ps1
pip install -r requirements.txt
python src/load_data.py
uvicorn main:app --reload --app-dir src
```

Then open **http://127.0.0.1:8000/docs** to explore and try every endpoint.

Quick checks:

```bash
curl http://127.0.0.1:8000/health
curl "http://127.0.0.1:8000/appointments?limit=3"
curl "http://127.0.0.1:8000/appointments?status=no_show&limit=3"
curl "http://127.0.0.1:8000/reports/top?limit=5"
```

Create an appointment:

```bash
curl -X POST http://127.0.0.1:8000/appointments \
  -H "Content-Type: application/json" \
  -d '{"patient_id":"P1061","doctor_id":"D108","appointment_date":"2026-12-11","fee":800,"status":"scheduled"}'
```

## Tests

```bash
python -m pytest -q
```

```text
..................                                                       [100%]
18 passed
```

The suite includes 4 data/loader checks and 14 API tests covering listing/filtering, get, create (including unknown patient/doctor and negative fee), status updates, delete, and all three reports. Each test runs against a fresh temporary database.

## Design notes

- IDs are human-readable (`APT-10001` … `APT-11000`); `POST /appointments` computes the next numeric suffix.
- CRUD queries are parameterized; reports are hand-written SQL (no ORM, no pandas in the request path).
- `schema.sql` enforces integrity at the database level; the API also validates input with Pydantic and checks referenced patient/doctor existence before inserting.
- Report ranking and attention statuses are defined in `src/config.py`.
- Proof answers (request lifecycle, schema/keys/indexes, 1M-row performance) and stretch-feature revision notes live in [`docs/notes.md`](docs/notes.md).

## Performance at 1M rows

Benchmarked on Windows, Python 3.11, SQLite (stdlib `sqlite3`), local disk.

| Step | Result |
|---|---|
| Generate 1,000,000 appointments (`make_data.py --rows 1000000`) | 9.4 s · CSV 45.86 MB · 1,000,001 lines |
| Rebuild DB (`load_data.py`) | 13.7 s · `health.db` 136.49 MB |
| `/reports/daily` **with** `idx_appointments_date` (5 runs) | **median 232.6 ms** · runs 256.8, 232.6, 248.0, 226.0, 228.9 ms |
| `/reports/daily` **without** that index (`DROP INDEX`, 5 runs) | **median 650.1 ms** · runs 697.2, 619.6, 625.0, 650.1, 709.1 ms |

| Setup | EXPLAIN QUERY PLAN |
|---|---|
| With index | `SCAN appointments USING INDEX idx_appointments_date` |
| Without index | `SCAN appointments` + `USE TEMP B-TREE FOR GROUP BY` |

The index stores rows already ordered by `appointment_date`, so SQLite aggregates day by day in one pass with no temporary sort structure — about **2.8× faster** than a full table scan plus temp B-tree. The query measured is the daily report SQL shown above; the 1M-row CSV and DB are not committed, and the dataset was restored to 1,000 rows afterwards.

Reproduce (back up `data/appointments.csv` first):

```bash
python scripts/make_data.py --rows 1000000
python src/load_data.py
python scripts/benchmark.py               # with index
python scripts/benchmark.py --drop-index  # without index (rebuild DB afterwards)
```

## Attribution

Built on the **Codebasics AI Engineer Mission Map — Mission 1** starter kit (https://github.com/codebasics/ai-engineer-mission-map). Starter code and datasets © 2026 Codebasics (LearnerX EdTech Pvt Ltd), used for personal learning and portfolio work under `LICENSE.md`. All AtliQ names are fictional and all data is synthetic.
