# Revision Notes & Proof Answers

Personal notes for the optional extras added to AtliQ Health API (API key, pagination, 1M-row benchmark) plus the three T6.8 proof answers.

---

## 1. Stretch phase overview

Phase 7 is optional extra credit after the core app works:

| Task | What it adds |
|---|---|
| T7.1 | Optional API-key auth (`X-API-Key`) |
| T7.2 | Pagination (`limit` + `offset`) on `GET /appointments` |
| T7.3–T7.6 | Generate 1,000,000 appointments and time `/reports/daily` with vs without `idx_appointments_date` |
| T7.7–T7.8 | Restore the original 1,000-row data and document the benchmark in `README.md` |

All are implemented in this repo; see `README.md` ("Optional API key", "Pagination", "Performance at 1M rows").

---

## 2. API key — "password for the API"

Think of it as a simple lock on the door.

### Two modes (not active at the same time)

- **Open mode** (`API_KEY` not set — default): no lock. Anyone can call the API. Used for local development, tests, and a recruiter running the project on their laptop. This is why the 18 tests pass without sending any key.
- **Locked mode** (`API_KEY` set): every request to CRUD and report endpoints must send a matching `X-API-Key` header. Used when the API is deployed publicly or shared with people you don't fully trust.

### Why a secret if the API is open by default?

The secret only exists when you turn it on. Locally you're "inside the house", so no key needed. When you put the API on a public URL, anyone who finds it could otherwise `POST`/`DELETE` your data. Setting `API_KEY` makes them present the shared secret first.

### Try it

```powershell
# Locked mode
$env:API_KEY = "secret"
uvicorn main:app --app-dir src
```

```bash
# No header -> 401 Unauthorized
curl http://127.0.0.1:8000/appointments

# Wrong key -> 401 Unauthorized
curl -H "X-API-Key: nope" http://127.0.0.1:8000/appointments

# Correct key -> 200 OK
curl -H "X-API-Key: secret" http://127.0.0.1:8000/appointments
```

### How it works (`src/main.py`)

1. `api_key_header = APIKeyHeader(name="X-API-Key", auto_error=False)` tells FastAPI to look for that header.
2. `require_api_key()` runs before each protected endpoint:
   - reads `API_KEY` from the environment with `os.getenv("API_KEY")`;
   - if not set -> allow the request (open mode);
   - if set and the header doesn't match -> raise `HTTPException(401, "Invalid or missing API key")`.
3. Protected endpoints declare `dependencies=[Depends(require_api_key)]`; `/health` and `/docs` don't, so they stay open.
4. In Swagger UI (`/docs`) an **Authorize** button appears — paste the key and Swagger sends the header on "Try it out".

### Limits to remember

- It is a shared password in an env var, not real user login (no accounts, tokens, or expiry).
- Over plain HTTP the header can be sniffed; real deployments use HTTPS.

---

## 3. Pagination — reading a list one page at a time

Like reading a book page by page instead of printing the whole thing.

- `limit` = page size (how many rows to return).
- `offset` = how many rows to skip first (default `0`).

```bash
curl "http://127.0.0.1:8000/appointments?limit=5&offset=0"
# page 1 -> APT-11000, APT-10999, APT-10998, APT-10997, APT-10996

curl "http://127.0.0.1:8000/appointments?limit=5&offset=5"
# page 2 -> APT-10995, APT-10994, APT-10993, APT-10992, APT-10991
```

### How it works (`src/main.py`)

```sql
SELECT * FROM appointments
ORDER BY appointment_date DESC, appointment_id DESC
LIMIT ? OFFSET ?;
```

- The fixed ordering (`appointment_date DESC, appointment_id DESC`) means page 2 starts exactly where page 1 stopped: no duplicates, no skipped rows.
- `offset` is validated with `Query(0, ge=0)`, so `offset=-1` returns `422`.
- Default `offset=0`, so existing calls and tests are unchanged.

### Why it's useful

- Without it, `limit=50` only shows the newest 50 rows; there's no clean way to reach older ones.
- With it, a frontend table or mobile app can walk through all 1,000 (or 1,000,000) rows 50 at a time while every response stays small and fast.

---

## 4. 1M-row benchmark — why the index matters

Query measured (same SQL as `/reports/daily`):

```sql
SELECT appointment_date AS "date", COUNT(*) AS "count", SUM(fee) AS "total"
FROM appointments
GROUP BY appointment_date
ORDER BY appointment_date ASC;
```

Environment: Windows, Python 3.11, SQLite (stdlib `sqlite3`), local disk.

| Step | Result |
|---|---|
| Generate 1,000,000 rows (`make_data.py --rows 1000000`) | 9.4 s · CSV 45.86 MB · 1,000,001 lines |
| Rebuild DB (`load_data.py`) | 13.7 s · `health.db` 136.49 MB |
| Daily report **with** `idx_appointments_date` (5 runs) | **median 232.6 ms** |
| Daily report **without** that index (`DROP INDEX`, 5 runs) | **median 650.1 ms** |

| Setup | `EXPLAIN QUERY PLAN` |
|---|---|
| With index | `SCAN appointments USING INDEX idx_appointments_date` |
| Without index | `SCAN appointments` + `USE TEMP B-TREE FOR GROUP BY` |

**Why faster:** the index stores rows already ordered by `appointment_date`, so SQLite aggregates day by day in one pass and never builds a temporary sort structure. Without it, SQLite scans the whole table and builds a temp B-tree — about **2.8x slower** at 1M rows.

The 1M CSV and DB are not committed; the original 1,000-row CSV was restored and the DB rebuilt (18 tests pass). Re-run with `scripts/benchmark.py` (see README for commands).

---

## 5. Quick interview one-liners

- **API key:** optional shared-secret header (`X-API-Key`) checked only when `API_KEY` is set; 401 on missing/wrong; off by default so local dev and tests stay frictionless.
- **Pagination:** `limit` + `offset` with a deterministic sort (`date DESC, id DESC`) so pages never overlap.
- **Indexing:** a B-tree index on the `GROUP BY` / `ORDER BY` column turns a full scan + temp sort into a single ordered pass (~2.8x faster at 1M rows).

---

## 6. Proof questions (T6.8)

Short answers for the three "explain it out loud" questions.

### (1) Request lifecycle: client to SQLite and back

1. A client (`curl` or Swagger UI) sends an HTTP request to the FastAPI app served by `uvicorn`.
2. FastAPI matches the method + path to a route in `src/main.py`.
3. Dependencies run first: `require_api_key` checks `X-API-Key` only if `API_KEY` is set (otherwise 401).
4. Pydantic validates the query params and JSON body (`src/models.py`); bad input returns `422` before any SQL runs (e.g., `fee <= 0`, unknown status, negative `offset`).
5. The endpoint function runs. `connect()` opens `health.db` via `sqlite3`, enables `PRAGMA foreign_keys = ON`, and returns rows as dict-like objects.
6. Parameterized SQL executes (values passed as `?` placeholders). SQLite enforces PK/FK/CHECK constraints, uses indexes, and writes commit explicitly (`conn.commit()`). For `POST /appointments` the handler first checks that the patient and doctor exist (400 if not) and computes the next `APT-` id.
7. On errors the endpoint raises `HTTPException` (`400` bad reference, `404` missing id, `503` DB not loaded). Otherwise the row(s) are converted to dicts and validated/serialized by the `response_model` (`AppointmentOut`).
8. FastAPI returns JSON with the right status code (`200`, `201` on create, `204` on delete).

### (2) Why these tables, keys, foreign keys and indexes

- **Tables** mirror the business: `patients` and `doctors` are reference data, `appointments` is the event that links one of each. Names/plans/specialties are stored once instead of repeated on every appointment (normalized).
- **Primary keys** are readable TEXT ids (`P1061`, `D108`, `APT-10001`): stable, easy to trace in API responses and logs, and `APT-` makes record type obvious. `POST` computes the next numeric suffix for new appointments.
- **Foreign keys** `appointments.patient_id -> patients.patient_id` and `appointments.doctor_id -> doctors.doctor_id` stop orphan appointments; `PRAGMA foreign_keys = ON` makes SQLite enforce them on every connection. The API also checks existence first to return a clear `400`.
- **CHECK constraints** keep bad data out at the lowest level: `fee > 0` and `status IN ('scheduled','completed','cancelled','no_show')`, backing up Pydantic validation.
- **Indexes** match the real queries:
  - `(appointment_date)` -> daily report `GROUP BY`/`ORDER BY` date and date ordering.
  - `(status, appointment_date)` -> `GET /appointments?status=...` filtering plus newest-first ordering, and the no-show report.
  - `(doctor_id)` -> joining/grouping appointments by doctor for the busiest-doctors report.

### (3) Making `/reports/daily` fast at 1M rows

- Keep an index on `appointment_date`. It stores entries already sorted by date, so SQLite aggregates day by day in one ordered pass and never builds a temporary sort structure.
- Measured on 1,000,000 rows: **232.6 ms with `idx_appointments_date`** (`SCAN appointments USING INDEX idx_appointments_date`) vs **650.1 ms without it** (`SCAN appointments` + `USE TEMP B-TREE FOR GROUP BY`) — about **2.8x faster**. Method and commands are in README ("Performance at 1M rows") and `scripts/benchmark.py`.
- For status-filtered queries, the composite index `(status, appointment_date)` lets SQLite jump to one status and read those rows in date order.
- Other levers if it still weren't enough: a covering index that also includes `fee` to avoid table lookups, or a pre-aggregated daily summary table updated on writes when reads vastly outnumber writes.
- Always check the plan with `EXPLAIN QUERY PLAN` and avoid wrapping the date column in functions so the index stays usable.
