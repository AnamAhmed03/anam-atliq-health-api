# Tasks — AtliQ Health API (Mission 1)

**Source:** `PRD.md` (v0.2) · **Domain:** `health` (AtliQ Health) · **Date:** 2026-12-19
**Legend:** `[ ]` todo · `[x]` done. Every task is atomic, has one dependency set, and one verification gate.

## Dependency Map

```text
Phase 0 — Setup
   ├──▶ Phase 1 — Data layer (schema.sql) ──┬──▶ Phase 3 — CRUD API ──┐
   │                                         └──▶ Phase 4 — Reports ───┤
   └──▶ Phase 2 — Validation (models.py) ────▶ Phase 3                 │
                                                                        ▼
                                         Phase 5 — Verification ─▶ Phase 6 — Ship ─▶ Phase 7 — Stretch (optional)
```

- **Critical path:** T0.2 → T0.4 → T1.x → T4.x → T5.1 → T6.x
- **Parallelizable:** Phase 2 can run alongside Phase 1. Phase 4 can start once Phase 1 is done, alongside Phase 3.
- **Checkpoints (expected `pytest` result):**

| After | Passed | Failed |
|---|---|---|
| Phase 0 | 5 | 13 |
| Phase 1 + 2 | 5 | 13 (`tests/test_data.py` = 4 passed) |
| Phase 3 | 15 | 3 (reports) |
| Phase 4 | 18 | 0 |

---

## Phase 0 — Environment & Baseline

> Refactor note: the project is now health-only. `.env`, `.env.example` and the `DOMAIN` selector were removed; `data/` was flattened to contain only the health CSVs; constants now live in `src/config.py` (no `domain.yaml`, no `pyyaml`). T0.1–T0.2 are kept as build history.

- [x] **T0.1 Set repo default domain to health**
  - **Depends:** —
  - **PRD:** Section 5
  - **Do:** In `.env.example`, change `DOMAIN=retail` to `DOMAIN=health`.
  - **Done when:** `.env.example` contains `DOMAIN=health`.

- [x] **T0.2 Create local `.env`**
  - **Depends:** T0.1
  - **PRD:** NFR-6
  - **Do:** Copy `.env.example` to `.env`; confirm `DOMAIN=health`.
  - **Done when:** `.venv\Scripts\python.exe -c "import sys; sys.path.insert(0,'src'); from config import SPEC; print(SPEC['company'])"` prints `AtliQ Health`.

- [x] **T0.3 Create virtual environment**
  - **Depends:** —
  - **PRD:** NFR-6
  - **Do:** Run `python -m venv .venv`. To activate: `.\.venv\Scripts\Activate.ps1` (if blocked, `Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass`).
  - **Done when:** `.venv\Scripts\python.exe --version` prints Python 3.11+.

- [x] **T0.4 Install dependencies**
  - **Depends:** T0.3
  - **PRD:** NFR-6
  - **Do:** Run `.venv\Scripts\python.exe -m pip install -r requirements.txt`.
  - **Done when:** Install completes without errors; `import fastapi, pydantic, pandas, yaml, dotenv, httpx, pytest` succeeds.

- [x] **T0.5 Record baseline test run**
  - **Depends:** T0.2, T0.4
  - **PRD:** Section 8
  - **Do:** Run `.venv\Scripts\python.exe -m pytest -q`.
  - **Done when:** Output shows **5 passed, 13 failed** (only `test_health` and the 4 data tests pass; rest are 501 stubs).

---

## Phase 1 — Data Layer (`src/schema.sql`)

> Each task here edits `src/schema.sql`. To verify, rebuild the DB: delete `health.db` and run `.venv\Scripts\python.exe src\load_data.py` (same command as T1.9).

- [x] **T1.1 Create `patients` table**
  - **Depends:** T0.5
  - **PRD:** FR-D1, FR-D2
  - **Do:** Add `CREATE TABLE patients` to `src/schema.sql`: `patient_id TEXT PRIMARY KEY`, `name TEXT NOT NULL`, `plan TEXT`, `city TEXT`.
  - **Done when:** `PRAGMA table_info(patients)` lists the 4 columns; `patient_id` is the PK.

- [x] **T1.2 Create `doctors` table**
  - **Depends:** T1.1
  - **PRD:** FR-D1, FR-D2
  - **Do:** Add `CREATE TABLE doctors`: `doctor_id TEXT PRIMARY KEY`, `name TEXT NOT NULL`, `specialty TEXT`, `fee REAL`.
  - **Done when:** `PRAGMA table_info(doctors)` lists the 4 columns; `doctor_id` is the PK.

- [x] **T1.3 Create `appointments` table (columns + PK)**
  - **Depends:** T1.1, T1.2
  - **PRD:** FR-D1, FR-D2
  - **Do:** Add `CREATE TABLE appointments`: `appointment_id TEXT PRIMARY KEY`, `patient_id TEXT NOT NULL`, `doctor_id TEXT NOT NULL`, `appointment_date TEXT NOT NULL`, `fee REAL NOT NULL`, `status TEXT NOT NULL`.
  - **Done when:** `PRAGMA table_info(appointments)` lists all 6 columns; `appointment_id` is the PK.

- [x] **T1.4 Add foreign keys to `appointments`**
  - **Depends:** T1.3
  - **PRD:** FR-D3, NFR-2
  - **Do:** Add `FOREIGN KEY (patient_id) REFERENCES patients(patient_id)` and `FOREIGN KEY (doctor_id) REFERENCES doctors(doctor_id)` inside the `appointments` table definition.
  - **Done when:** `PRAGMA foreign_key_list(appointments)` shows 2 FKs; with `PRAGMA foreign_keys=ON`, inserting an appointment with `P000`/`D000` fails with `IntegrityError`.

- [x] **T1.5 Add `CHECK` constraints to `appointments`**
  - **Depends:** T1.4
  - **PRD:** FR-V2, FR-V3, NFR-2
  - **Do:** Add `CHECK (fee > 0)` and `CHECK (status IN ('scheduled','completed','cancelled','no_show'))` to `appointments`.
  - **Done when:** Direct SQL insert of `fee = 0` or `status = 'banana'` fails; CSV data still loads cleanly.

- [x] **T1.6 Add date index**
  - **Depends:** T1.5
  - **PRD:** FR-D4, NFR-3
  - **Do:** Add `CREATE INDEX idx_appointments_date ON appointments(appointment_date);`.
  - **Done when:** `PRAGMA index_list(appointments)` includes `idx_appointments_date`.

- [x] **T1.7 Add status + date composite index**
  - **Depends:** T1.5
  - **PRD:** FR-D4, NFR-3
  - **Do:** Add `CREATE INDEX idx_appointments_status_date ON appointments(status, appointment_date);`.
  - **Done when:** `PRAGMA index_list(appointments)` includes `idx_appointments_status_date`.

- [x] **T1.8 Add doctor index**
  - **Depends:** T1.5
  - **PRD:** FR-D4, FR-R2
  - **Do:** Add `CREATE INDEX idx_appointments_doctor ON appointments(doctor_id);`.
  - **Done when:** `PRAGMA index_list(appointments)` includes `idx_appointments_doctor`.

- [x] **T1.9 Rebuild database with schema**
  - **Depends:** T1.6, T1.7, T1.8
  - **PRD:** FR-D5
  - **Do:** Delete `health.db` if present; run `.venv\Scripts\python.exe src\load_data.py`.
  - **Done when:** Output shows `patients 120`, `doctors 12`, `appointments 1,000` and `Database ready: health.db`.

- [x] **T1.10 Verify schema objects and data tests**
  - **Depends:** T1.9
  - **PRD:** FR-D1..D5, Section 8
  - **Do:** Inspect `health.db` with SQLite (`PRAGMA table_info`, `foreign_key_list`, `index_list`) and run `.venv\Scripts\python.exe -m pytest tests\test_data.py -q`.
  - **Done when:** All 3 tables have correct columns, 2 FKs, 3 indexes; **4 data tests pass**; no schema/loader errors.

---

## Phase 2 — Validation (`src/models.py`) *(can run parallel to Phase 1)*

- [x] **T2.1 Define `Status` type**
  - **Depends:** T0.5
  - **PRD:** FR-V3
  - **Do:** In `src/models.py`, define `Status = Literal["scheduled", "completed", "cancelled", "no_show"]`.
  - **Done when:** Importing `Status` succeeds; static/type-check not required.

- [x] **T2.2 Define `AppointmentIn` model**
  - **Depends:** T2.1
  - **PRD:** FR-V1, FR-V2, FR-V3
  - **Do:** Define `class AppointmentIn(BaseModel)` with `patient_id: str`, `doctor_id: str`, `appointment_date: date`, `fee: float = Field(gt=0)`, `status: Status = "scheduled"`.
  - **Done when:** Valid payload passes; `fee: -5` and `fee: 0` raise `ValidationError`.

- [x] **T2.3 Define `StatusUpdate` model**
  - **Depends:** T2.1
  - **PRD:** FR-V4
  - **Do:** Define `class StatusUpdate(BaseModel)` with `status: Status`.
  - **Done when:** `{"status": "no_show"}` passes; `{"status": "banana"}` raises `ValidationError`.

- [x] **T2.4 Sanity-check models standalone**
  - **Depends:** T2.2, T2.3
  - **PRD:** FR-V2, FR-V3, FR-V4
  - **Do:** Run a Python one-liner/REPL constructing `AppointmentIn` and `StatusUpdate` with valid and invalid values.
  - **Done when:** Valid payload passes; negative fee, zero fee, and unknown status each raise `ValidationError`.

---

## Phase 3 — CRUD API (`src/main.py`)

- [x] **T3.1 Implement `GET /appointments` list**
  - **Depends:** T1.9, T2.2
  - **PRD:** FR-A2
  - **Do:** Query `appointments` with optional `WHERE status = ?`; `ORDER BY appointment_date DESC, appointment_id DESC`; `LIMIT ?` using the `limit` param. Return `list[dict]`. Use parameterized SQL.
  - **Done when:** `test_list_with_limit_newest_first` and `test_list_filters_by_status` pass.

- [x] **T3.2 Implement `GET /appointments/{record_id}`**
  - **Depends:** T3.1
  - **PRD:** FR-A3
  - **Do:** `SELECT` by `appointment_id`; return dict or raise `HTTPException(404, ...)`.
  - **Done when:** `test_get_one` and `test_get_missing_is_404` pass.

- [x] **T3.3 Implement `POST /appointments`**
  - **Depends:** T3.2, T2.2
  - **PRD:** FR-A4, FR-V1, FR-V2, FR-V3
  - **Do:**
    - Change body type to `AppointmentIn` so FastAPI returns 422 on validation errors.
    - Before insert, check `patient_id` exists in `patients` and `doctor_id` exists in `doctors`; if either is missing → `HTTPException(400, ...)`.
    - Generate next id from `RECORDS["id_prefix"]` (`APT-`): take `MAX` numeric suffix of existing `appointment_id`s (parse after prefix), add 1 → `APT-11001` style; handle empty table.
    - Insert with date serialized to ISO string (`appointment_date.isoformat()`); commit; return the inserted row as dict with **201**.
  - **Done when:** `test_create`, `test_create_with_unknown_person_is_400`, `test_create_with_negative_amount_is_422` pass.

- [x] **T3.4 Implement `PATCH /appointments/{record_id}`**
  - **Depends:** T3.3, T2.3
  - **PRD:** FR-A5, FR-V4
  - **Do:** Body typed as `StatusUpdate`. Check record exists → 404 if missing; update `status`; commit; return updated row dict. Invalid status handled by Pydantic → 422.
  - **Done when:** `test_update_status` and `test_update_with_unknown_status_is_422` pass.

- [x] **T3.5 Implement `DELETE /appointments/{record_id}`**
  - **Depends:** T3.4
  - **PRD:** FR-A6
  - **Do:** Check record exists → 404 if missing; delete; commit; return `Response(status_code=204)` (empty body).
  - **Done when:** `test_delete` passes (first delete 204, subsequent GET and DELETE 404).

- [x] **T3.6 Add response model for `/docs`**
  - **Depends:** T3.5
  - **PRD:** NFR-4
  - **Do:** Add `AppointmentOut` model in `src/models.py` (`appointment_id: str`, `patient_id: str`, `doctor_id: str`, `appointment_date: str`, `fee: float`, `status: Status`). Annotate: list → `list[AppointmentOut]`, get/create/patch → `AppointmentOut`; keep `status_code=201` on POST and `204` on DELETE.
  - **Done when:** `/docs` shows response schemas and status codes; all previously passing tests still pass.

- [x] **T3.7 Checkpoint — CRUD complete**
  - **Depends:** T3.6
  - **PRD:** Section 8
  - **Do:** Run `.venv\Scripts\python.exe -m pytest -q`.
  - **Done when:** **15 passed, 3 failed** (only the three report tests fail).

---

## Phase 4 — Reports (`src/main.py`, plain SQL) *(can start after Phase 1, parallel to Phase 3)*

- [x] **T4.1 Implement `GET /reports/daily`**
  - **Depends:** T1.9
  - **PRD:** FR-R1
  - **Do:** SQL: `SELECT appointment_date AS "date", COUNT(*) AS "count", SUM(fee) AS "total" FROM appointments GROUP BY appointment_date ORDER BY appointment_date ASC;` Return list of dicts.
  - **Done when:** `test_report_daily` passes (rows oldest first, matching count and fee sum per date).

- [x] **T4.2 Implement `GET /reports/top?limit=5`**
  - **Depends:** T1.9
  - **PRD:** FR-R2
  - **Do:** Read `rank_by = REPORTS["top"]["rank_by"]` (for health: `count`); whitelist to `{"count", "total"}`. SQL joins `appointments a` to `doctors d` on `d.doctor_id = a.doctor_id`; select `d.doctor_id AS id`, `d.name AS name`, `COUNT(*) AS count`, `SUM(a.fee) AS total` (qualify `a.fee` because `doctors` also has `fee`); group by `d.doctor_id, d.name`; `ORDER BY <rank_by> DESC, d.doctor_id ASC LIMIT ?`.
  - **Done when:** `test_report_top` passes (top `limit` doctors, ranking and tie-break by doctor id ascending match).

- [x] **T4.3 Implement `GET /reports/attention`**
  - **Depends:** T1.9
  - **PRD:** FR-R3
  - **Do:** Read `REPORTS["attention"]["statuses"]` (`["no_show"]`); build parameterized `IN (?, ...)`; `SELECT * FROM appointments WHERE status IN (...) ORDER BY appointment_date ASC, appointment_id ASC`; return list of dicts.
  - **Done when:** `test_report_attention` passes (only `no_show` appointments, ordered by date then id).

- [x] **T4.4 Checkpoint — full suite green**
  - **Depends:** T4.1, T4.2, T4.3, T3.7
  - **PRD:** Section 8
  - **Do:** Run `.venv\Scripts\python.exe -m pytest -q`.
  - **Done when:** **18 passed, 0 failed**.

---

## Phase 5 — Verification / QA

- [x] **T5.1 Run full test suite from clean state**
  - **Depends:** T4.4
  - **PRD:** Section 8, NFR-1
  - **Do:** Delete `health.db`; run `.venv\Scripts\python.exe src\load_data.py`; run `.venv\Scripts\python.exe -m pytest -q`.
  - **Done when:** DB loads (120 / 12 / 1,000 rows) and **18 passed**.

- [x] **T5.2 Start server and inspect `/docs`**
  - **Depends:** T5.1
  - **PRD:** NFR-4, NFR-6
  - **Do:** Run `.venv\Scripts\uvicorn.exe main:app --reload --app-dir src`; open `http://127.0.0.1:8000/docs`.
  - **Done when:** All routes listed: `/health`, `/appointments` (GET, POST), `/appointments/{record_id}` (GET, PATCH, DELETE), `/reports/daily`, `/reports/top`, `/reports/attention`; request bodies and status codes visible.

- [x] **T5.3 Manual check `/health`**
  - **Depends:** T5.2
  - **PRD:** FR-A1
  - **Do:** Try `GET /health` on `/docs`.
  - **Done when:** Response has `status: "ok"`, `company: "AtliQ Health"`, `appointments: 1000`.

- [x] **T5.4 Manual check list + filter**
  - **Depends:** T5.2
  - **PRD:** FR-A2
  - **Do:** Try `GET /appointments?limit=3`, then `GET /appointments?status=no_show&limit=3`.
  - **Done when:** First returns 3 newest records descending by date; second returns only `no_show` records.

- [x] **T5.5 Manual check get one + 404**
  - **Depends:** T5.2
  - **PRD:** FR-A3
  - **Do:** Try `GET /appointments/APT-10001`, then `GET /appointments/NOPE-1`.
  - **Done when:** First returns the record; second returns 404.

- [x] **T5.6 Manual check create path + error codes**
  - **Depends:** T5.2
  - **PRD:** FR-A4, FR-V2
  - **Do:** `POST /appointments` with valid patient/doctor (e.g. `P1061`, `D108`, date `2026-12-11`, fee `800`, status `scheduled`); then repeat with unknown patient `NOPE`, unknown doctor `NOPE`, and `fee: -5`.
  - **Done when:** Valid → 201 with new id `APT-11001`; unknown patient → 400; unknown doctor → 400; negative fee → 422.

- [x] **T5.7 Manual check patch path**
  - **Depends:** T5.2
  - **PRD:** FR-A5
  - **Do:** `PATCH /appointments/APT-11001` with `{"status": "no_show"}`, then `{"status": "banana"}`, then `PATCH /appointments/NOPE-1` with valid status.
  - **Done when:** First → 200 and GET reflects `no_show`; banana → 422; missing id → 404.

- [x] **T5.8 Manual check delete path**
  - **Depends:** T5.2
  - **PRD:** FR-A6
  - **Do:** `DELETE /appointments/APT-11001`, then `GET /appointments/APT-11001`, then `DELETE` again.
  - **Done when:** 204, then 404, then 404.

- [x] **T5.9 Manual sanity check all 3 reports**
  - **Depends:** T5.1
  - **PRD:** FR-R1, FR-R2, FR-R3
  - **Do:** Call `/reports/daily`, `/reports/top?limit=5`, `/reports/attention` on `/docs`.
  - **Done when:** Daily rows are oldest-first with plausible counts/totals; top has 5 doctors with descending `count`; attention contains only `no_show` records ordered by date/id.

- [x] **T5.10 Cleanup and ignore check**
  - **Depends:** T5.3, T5.4, T5.5, T5.6, T5.7, T5.8, T5.9
  - **PRD:** NFR-6
  - **Do:** Stop the server; confirm `.gitignore` ignores `.env`, `*.db`, `.venv/`; leave a fresh valid `health.db` (or rebuild via loader).
  - **Done when:** `health.db` exists with 1,000 appointments; no secrets or DB files would be tracked.

---

## Phase 6 — Ship

- [ ] ~~**T6.1 Create Postman collection**~~ — skipped: Swagger `/docs` used instead
  - **Depends:** T5.10
  - **PRD:** Section 11, NFR-6
  - **Do:** Build a collection with `baseUrl` variable `http://127.0.0.1:8000` and folders: Health, Appointments (list/filter/get/create/patch/delete), Reports (daily/top/attention). Use valid IDs from `data/health/`. Export to `postman/AtliQ-Health.postman_collection.json`.
  - **Done when:** Collection imports into Postman and each request succeeds against a running local server with seeded data.

- [x] **T6.2 Write project README**
  - **Depends:** T5.10
  - **PRD:** Section 11, NFR-6
  - **Do:** Replace starter `README.md` with: overview, architecture (SQLite → FastAPI), data model (patients/doctors/appointments + keys/indexes), endpoint table with status codes, the 3 report definitions, project structure, and Codebasics attribution/license note.
  - **Done when:** A reviewer can understand the project and endpoint list from the README alone.

- [x] **T6.3 Add "Run in 5 minutes" quickstart**
  - **Depends:** T6.2
  - **PRD:** NFR-6, Section 12
  - **Do:** Add exact PowerShell/bash steps: create venv, install `requirements.txt`, `python src/load_data.py`, `uvicorn main:app --reload --app-dir src`, open `/docs`. No `.env` step (health is fixed).
  - **Done when:** Commands match actual repo files and work in order.

- [x] **T6.4 Add `/docs` screenshot**
  - **Depends:** T6.3
  - **PRD:** Section 9, 11
  - **Do:** With server running, capture `/docs` showing the endpoints; save to `docs/screenshots/swagger-docs.png`; embed in README.
  - **Done when:** Image exists and renders in README.

- [x] **T6.5 Add test results proof**
  - **Depends:** T6.3
  - **PRD:** Section 9, 11
  - **Do:** Run `pytest -q`; paste output summary (18 passed) into README (and optional screenshot in `docs/screenshots/tests.png`).
  - **Done when:** README shows the `18 passed` result.

- [ ] **T6.6 Initialize Git and commit**
  - **Depends:** T6.1, T6.4, T6.5
  - **PRD:** Section 9, 11
  - **Do:** Run `git init`; check `git status` excludes `.env`, `.venv/`, `*.db`; stage app, data, tests, README, PRD, tasks, Postman collection, screenshots; commit.
  - **Done when:** Clean initial commit exists; `health.db` and `.env` are untracked.

- [ ] **T6.7 Push and verify clean-clone run**
  - **Depends:** T6.6
  - **PRD:** Section 12, NFR-6
  - **Do:** Create GitHub repo and push. Clone into a temp directory and follow README from scratch.
  - **Done when:** Fresh clone → quickstart → `/docs` works and `pytest -q` shows **18 passed**.

- [x] **T6.8 Write answers to the 3 proof questions**
  - **Depends:** T5.10
  - **PRD:** Section 12
  - **Do:** Write short notes (in README or `docs/notes.md`): (1) request lifecycle from client to SQLite and back; (2) why these tables/keys/FKs/indexes; (3) how to make `/reports/daily` fast at 1M rows.
  - **Done when:** Each question has a concise, technically correct answer you can say out loud.

---

## Phase 7 — Stretch (optional)

- [x] **T7.1 Optional API-key auth**
  - **Depends:** Phase 6 complete (or T3.7)
  - **PRD:** Section 10
  - **Do:** Add middleware/dependency that checks `X-API-Key` against `API_KEY` env var **only when `API_KEY` is set**; return 401 when missing/wrong; otherwise tests behave unchanged.
  - **Done when:** With `API_KEY` unset: 18 tests pass. With `API_KEY` set: requests without header → 401, with header → success.

- [x] **T7.2 Optional pagination**
  - **Depends:** T3.1
  - **PRD:** Section 10
  - **Do:** Add `offset: int = 0` query param to `GET /appointments`; `LIMIT ? OFFSET ?` with stable ordering (`appointment_date DESC, appointment_id DESC`).
  - **Done when:** Existing list tests still pass; `limit=5&offset=5` returns the next 5 distinct records.

- [x] **T7.3 Generate 1,000,000-row dataset**
  - **Depends:** T7.2 (or Phase 6)
  - **PRD:** Section 10, NFR-3
  - **Do:** Back up `data/appointments.csv` to temp; run `.venv\Scripts\python.exe scripts\make_data.py --rows 1000000`; confirm CSV has 1,000,001 lines.
  - **Done when:** Large CSV exists (do **not** commit it) and backup path is recorded.

- [x] **T7.4 Rebuild DB at 1M rows**
  - **Depends:** T7.3
  - **PRD:** NFR-3
  - **Do:** Run `.venv\Scripts\python.exe src\load_data.py`; record load time and `health.db` file size.
  - **Done when:** `appointments` has 1,000,000 rows; load time/size recorded.

- [x] **T7.5 Time daily report WITH index**
  - **Depends:** T7.4
  - **PRD:** NFR-3
  - **Do:** Time the `/reports/daily` SQL directly (or via HTTP) several times; capture `EXPLAIN QUERY PLAN` and median time.
  - **Done when:** Indexed median ms and query plan recorded.

- [x] **T7.6 Time daily report WITHOUT index**
  - **Depends:** T7.5
  - **PRD:** NFR-3
  - **Do:** In a test DB or after `DROP INDEX idx_appointments_date`, repeat the same timing and plan.
  - **Done when:** Non-indexed median ms recorded and compared to indexed value.

- [x] **T7.7 Restore original dataset and DB**
  - **Depends:** T7.6
  - **PRD:** FR-D5
  - **Do:** Restore original `appointments.csv` from backup (or `git restore`); rebuild DB via loader; rerun `.venv\Scripts\python.exe -m pytest -q`.
  - **Done when:** CSV has original 1,000 data rows; DB rebuilt; **18 passed**.

- [x] **T7.8 Document benchmark results**
  - **Depends:** T7.6
  - **PRD:** Section 10, NFR-3
  - **Do:** Add a "Performance at 1M rows" section (table: with/without index, ms, plan) to README or `PERFORMANCE.md`.
  - **Done when:** Numbers and methodology are documented and reproducible.

---

## Definition of Done (core, Phases 0–6)

- [ ] Project is health-only: `data/` contains only health CSVs; `config.py` holds health constants (no `DOMAIN`, no YAML).
- [ ] `src/schema.sql` defines 3 tables, PKs, 2 FKs, CHECKs, 3 indexes.
- [ ] `src/models.py` defines `Status`, `AppointmentIn`, `StatusUpdate`, `AppointmentOut`.
- [ ] All endpoints implemented; `/docs` complete.
- [ ] `python -m pytest -q` → **18 passed**.
- [ ] Manual checks for every endpoint done.
- [ ] README, `/docs` screenshot, test proof committed; `*.db` not committed.
- [ ] GitHub repo pushed; clean clone verified.
