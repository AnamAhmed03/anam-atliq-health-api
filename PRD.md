# PRD — AtliQ Health API (Mission 1)

**Status:** Draft · **Owner:** Learner · **Version:** 0.3 · **Date:** 2026-12-19
**Source:** README.md of the Mission 1 starter kit

---

## 1. Overview

AtliQ Health runs on spreadsheets. Records live in CSV files and every report is assembled by hand. This project replaces that with a small, real software system: a SQL database behind a Python/FastAPI REST API that stores records, enforces data integrity, and produces three reports straight from SQL.

The mission proves one idea: **every AI system is a software system first.** No LLM, no API keys, no UI — just data, validation, endpoints and queries done properly.

## 2. Problem Statement

- Data is fragmented across CSVs with no keys, no referential integrity, and no indexes.
- Reports are manual, error-prone, and impossible to reproduce.
- There is no programmatic way to add, update, search or remove records.

## 3. Goals

1. Move AtliQ Health's data into SQLite with primary keys, foreign keys and indexes.
2. Expose validated CRUD operations through a documented REST API.
3. Deliver three business reports computed in plain SQL.
4. Make the full contract verifiable: all 18 automated tests pass.
5. Ship a repo a recruiter can run in under 5 minutes.

### Non-goals

- No frontend/UI (FastAPI's `/docs` is the interface).
- No required authentication (optional API-key stretch implemented; off unless `API_KEY` is set).
- No cloud deployment, no ORM, no migrations framework.

## 4. Users & Personas

| Persona | Need |
|---|---|
| Business operator | Add, correct, search and remove records without touching files |
| Analyst / manager | Three reliable reports: activity by day, the top 5, what needs attention today |
| Recruiter / reviewer | Clone, run, and verify the API in minutes; see tests pass |

## 5. Domain — AtliQ Health (fixed)

This project is built exclusively for the **health** domain (AtliQ Health). There is no domain switcher: `data/` contains only the health CSVs, and `src/config.py` holds the health table/column/report constants.

| Role | Table | Key | CSV |
|---|---|---|---|
| People | `patients` | `patient_id` | `patients.csv` |
| Things | `doctors` | `doctor_id` | `doctors.csv` |
| Records | `appointments` | `appointment_id` (prefix `APT-`) | `appointments.csv` |

Record fields: date = `appointment_date`, amount = `fee`, statuses = `scheduled`, `completed`, `cancelled`, `no_show`. Reports: Appointments by day · Busiest doctors (rank by count) · No-shows.

Dataset: two small reference tables plus ~1,000 appointments spanning Oct–Dec 2026, each with a date, a fee and a status. `scripts/make_data.py --rows 1000000` can scale the appointments table for performance testing.

## 6. Functional Requirements

### 6.1 Data layer (`src/schema.sql`)

| ID | Requirement |
|---|---|
| FR-D1 | One `CREATE TABLE` per CSV, with correct types (`TEXT`, `INTEGER`, `REAL`). |
| FR-D2 | `PRIMARY KEY` on every id column (people, things, records). |
| FR-D3 | `FOREIGN KEY` from the records table to both the people and things tables, with foreign keys enforced at connection time. |
| FR-D4 | Indexes on the columns used to filter/sort reports (at minimum record date and status). |
| FR-D5 | `load_data.py` builds the DB from the CSVs and runs `schema.sql` first; row counts match the source CSVs. |

### 6.2 Validation (`src/models.py`)

| ID | Requirement |
|---|---|
| FR-V1 | A Pydantic input model for creating a record, typed to the domain's columns. |
| FR-V2 | Amount must be strictly positive; a negative or zero amount is rejected with **422**. |
| FR-V3 | Status must be one of the domain's allowed statuses (`Literal`); anything else is rejected with **422**. |
| FR-V4 | A status-update model accepting only a valid status. |

### 6.3 CRUD API (`src/main.py`)

| ID | Endpoint | Behavior |
|---|---|---|
| FR-A1 | `GET /health` | Returns `{status: "ok", company, <table>: <row count>}`; 503 if data not loaded. *(Provided.)* |
| FR-A2 | `GET /{records}` | Up to `limit` records (default 50), **newest first** by date; optional `status` filter. |
| FR-A3 | `GET /{records}/{id}` | One record as a dict; **404** if missing. |
| FR-A4 | `POST /appointments` | Validate body, generate next id (`APT-11001` style), insert, return **201** with the new record. **400** if the referenced patient or doctor does not exist. |
| FR-A5 | `PATCH /{records}/{id}` | Change status; **200** on success, **404** if missing, **422** if status not allowed. |
| FR-A6 | `DELETE /{records}/{id}` | Delete; **204** on success, **404** if missing (including a second delete). |

### 6.4 Reports (`GET`, plain SQL only)

| ID | Endpoint | Contract |
|---|---|---|
| FR-R1 | `/reports/daily` | Appointments by day, oldest first: `{date, count, total}`, where `total` is the sum of `fee` that day. |
| FR-R2 | `/reports/top?limit=5` | Busiest doctors: `{id, name, count, total}`. Rank by `count` descending (per `src/config.py`); ties broken by doctor id ascending. |
| FR-R3 | `/reports/attention` | No-shows: records with status `no_show`, oldest first by `appointment_date` then `appointment_id`. |

All queries are hand-written SQL — no ORM, no pandas in the request path.

## 7. Non-Functional Requirements

| ID | Requirement |
|---|---|
| NFR-1 | Fresh DB per test run; tests never share or corrupt state. |
| NFR-2 | Referential integrity enforced by the database, not only by app code. |
| NFR-3 | Reports remain responsive at scale; the daily report on 1M rows is measured with and without its index (stretch). |
| NFR-4 | Every endpoint is self-documenting on `/docs` with correct request/response models and status codes. |
| NFR-5 | Clear, actionable error messages and status codes (400/404/422/503) — never a bare 500 for expected failures. |
| NFR-6 | Reproducible setup from a clean clone: venv → install → load data → run server. |

## 8. Acceptance Criteria

The automated suite (`python -m pytest -q`) is the contract: **18 tests total** — 4 data/loader tests that pass out of the box, and 14 API tests that pass as the build progresses.

| Test | Verifies |
|---|---|
| `test_ids_are_unique` | FR-D2 |
| `test_records_point_to_real_people_and_things` | FR-D3 |
| `test_statuses_are_known` | FR-V3 |
| `test_loader_builds_every_table` | FR-D5 |
| `test_health` | FR-A1 |
| `test_list_with_limit_newest_first` | FR-A2 |
| `test_list_filters_by_status` | FR-A2 |
| `test_get_one` | FR-A3 |
| `test_get_missing_is_404` | FR-A3 |
| `test_create` | FR-A4 |
| `test_create_with_unknown_person_is_400` | FR-A4 |
| `test_create_with_negative_amount_is_422` | FR-V2 |
| `test_update_status` | FR-A5 |
| `test_update_with_unknown_status_is_422` | FR-V3 / FR-A5 |
| `test_delete` | FR-A6 |
| `test_report_daily` | FR-R1 |
| `test_report_top` | FR-R2 |
| `test_report_attention` | FR-R3 |

Release is complete when all 18 pass and every endpoint has been exercised manually on `/docs` or in Postman.

## 9. Build Plan / Milestones

1. **Data model** — write `schema.sql` (types, PKs, FKs, indexes); rebuild DB and confirm row counts.
2. **Validation** — write Pydantic models for the domain's records table.
3. **CRUD** — implement list, get, create, patch, delete with correct status codes.
4. **Reports** — implement daily, top, attention in SQL.
5. **Verify** — green test suite, manual pass over `/docs`, Postman collection saved to the repo.
6. **Ship** — README a recruiter can run in 5 minutes, screenshot of `/docs` and test results.

## 10. Stretch Goals (optional, implemented)

- API-key login (`X-API-Key`, active only when `API_KEY` is set).
- Pagination on the list endpoint (`limit` + `offset`).
- Benchmark the daily report on 1,000,000 rows with and without the index; documented in README ("Performance at 1M rows").

## 11. Deliverables

- Working FastAPI app over a SQLite database for AtliQ Health.
- `schema.sql`, `models.py`, and all `main.py` endpoints implemented.
- 18/18 tests passing.
- Postman collection committed to the repo.
- Recruiter-ready README with run steps, `/docs` screenshot, and test output.

## 12. Success Metrics

- All 18 tests pass on a clean clone.
- A reviewer can start the server and hit `/health` in under 5 minutes.
- All three reports return results matching the source data.
- The learner can explain, out loud: the request lifecycle, the table/key design, and how indexing makes the daily report fast at 1M rows.

## 13. Open Questions

- Confirm `health` (AtliQ Health) is reused for Missions 2–4 so the project tells one consistent story.
- Is the stretch API key required for this submission, or optional?
