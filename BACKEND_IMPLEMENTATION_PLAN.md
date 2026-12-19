# Saboot Netra — Backend Implementation Plan (Showcase MVP, 8 Parts)

**Source documents:** `README.md`, `TECHNICAL_DOCUMENTATION.md`, `TECHNOLOGY_STACK.md`, `Minor Project.pptx`
**Companion:** `FRONTEND_IMPLEMENTATION_PLAN.md` (the React app already calls the endpoint paths used below)
**Nature of this document:** plan only. No full source code.

---

## Strict tech stack (as named in the documents)

| Layer | Technology | Role in the MVP |
| :--- | :--- | :--- |
| Runtime | Python 3.11+ | Everything in `backend/` |
| Web framework | FastAPI 0.110+ | REST routes, auto Swagger at `/docs` |
| Server | Uvicorn 0.28+ | Runs the app on port 8000 |
| Validation / settings | Pydantic v2, pydantic-settings | Request/response models, `.env` reading |
| Uploads | python-multipart | Lets FastAPI accept file uploads |
| Database | SQLAlchemy 2.0 + SQLite (WAL mode) | Cases, evidence, custody blocks, cameras |
| Hashing | `hashlib` (standard library) | SHA-256 + MD5, ledger chaining |
| Carving | `re`, `struct` (standard library) | Signature scan for NALU / DHAV / JPEG |
| Images / CV | Pillow, NumPy, OpenCV | **Mostly deferred**; Pillow used only for a thumbnail in the PDF |
| PDF | ReportLab 4.1+ | Section 65B certificate |
| Tests | pytest + FastAPI `TestClient` | Six showcase tests |
| Packaging | Docker, docker-compose, `start.bat` / `start.sh` | One-command run |

**Deliberately not introduced:** no Alembic migrations (tables are created at startup), no Celery/Redis, no auth library, no cloud storage, no YOLO/model downloads, no logging framework beyond `logging` from the standard library.

---

## Handwritten code style guidelines (apply to every part)

- Plain, descriptive names: `compute_hashes`, `append_block`, `verify_chain`. No `Manager`, `Factory`, `AbstractBase…`.
- One module per concern, functions over classes except SQLAlchemy models and Pydantic schemas.
- Flat control flow: early `return`/`raise`, at most two levels of nesting.
- Comments explain *why* ("read in 64 KB chunks so a 2 GB disk image does not load into RAM"), not *what* each line does.
- No generated boilerplate: no docstring on every function, no `__init__.py` content beyond what imports need, no unused config keys.
- Error handling only where a user can hit it: missing case → `404`, bad file → `400`. Let everything else raise.
- Keep each route function under ~25 lines; move real work into the engine modules.

---

## Showcase scope (demo readiness)

**In — four features that visibly prove the backend works end-to-end**

1. **Create a case and ingest an evidence file** → the file is copied into `storage/evidence/original/`, locked read-only, a forensic working copy is made, SHA-256 + MD5 are computed and stored, and the vendor is identified from magic bytes.
2. **Verify integrity and simulate tamper** → re-hash from disk and compare to the baseline; a "flip one byte in the working copy" endpoint makes the next verification report `TAMPER DETECTED`.
3. **Chain-of-custody ledger** → every action above automatically appends a hash-chained block; a verify endpoint walks the chain and pinpoints a broken block.
4. **Section 65B PDF report** → one endpoint compiles case, evidence hashes, and the full custody chain into a PDF, hashes the PDF, and returns it for download.

Plus two small supporting pieces because the frontend already calls them and they are a few lines each: a **signature-scan carver** (`/recovery/carve`) and **camera clock offsets** (`/cases/{id}/timeline`, `PATCH /cameras/{id}/offset`).

**Skipped for now (deferred, out of MVP scope)**

- Full vendor filesystem parsers (HIK-FS, DHFS, CPFS, SafeFS cluster walking). Only magic-byte identification ships.
- OpenCV/NumPy computer-vision detections and the universal 4-in-1 diagnose endpoint. The frontend falls back to demo data when these return `404`.
- RTSP live intake.
- Error Level Analysis and transcoder-tag tamper analysis for photos/videos.
- Multi-user accounts, login, roles.
- PostgreSQL, object storage, background workers.

---

## Part 1 — Project skeleton, settings, and a running server

**Goal:** Get a FastAPI app running on port 8000 with a health route, a settings object, and the storage folders created, so every later part has somewhere to plug in.

**Files / Folders Involved**
- `backend/requirements.txt`
- `backend/app/__init__.py`
- `backend/app/main.py`
- `backend/app/core/config.py`
- `backend/app/api/routes.py` (empty router with `/health`)
- `storage/evidence/original/`, `storage/evidence/forensic_copies/`, `storage/recovered/`, `storage/reports/` (created at startup)
- `start.bat`, `start.sh`
- `.env.example`

**Key Steps**
1. List dependencies in `requirements.txt`: fastapi, uvicorn, pydantic, pydantic-settings, python-multipart, sqlalchemy, reportlab, pillow, numpy, opencv-python, pytest.
2. In `config.py`, define a `Settings` class (pydantic-settings) with: `database_url` (default `sqlite:///./forensic_evidence.db`), `storage_dir` (default `storage`), `app_name`, `api_prefix = "/api"`.
3. In `main.py`, create the `FastAPI` app, add CORS for `http://localhost:5173`, include the router under `settings.api_prefix`, and in a startup hook create the four storage folders.
4. Add `GET /api/health` returning `{"status": "ok", "app": ..., "version": "1.0.0"}` and `GET /api/metrics` returning the fixed benchmark numbers from the README (recovery rate, precision, etc.).
5. Write `start.bat` / `start.sh` that run `python -m uvicorn backend.app.main:app --reload --port 8000`.

**Inputs & Outputs**
- `GET /api/health` → `{"status":"ok"}`
- `GET /api/metrics` → `{"recoveryRate":94.8,"timestampPrecision":0.25,"cvPrecision":92.4,"cvRecall":89.6,"f1":91.0,"hashMatch":100.0}`

**Gap Check:** none. CORS middleware is built into FastAPI/Starlette.

**Simple Explanation:** "This part is the empty shell: one command starts the server and the frontend's status pill turns green."

---

## Part 2 — Database and the four tables

**Goal:** Define the minimal SQLite schema with SQLAlchemy so cases, evidence, cameras, and custody blocks can be stored and read back.

**Files / Folders Involved**
- `backend/app/database/session.py`
- `backend/app/models/forensic_models.py`
- `backend/app/services/demo_data.py`
- update `backend/app/main.py` (create tables and seed on startup)

**Key Steps**
1. In `session.py`: build the engine from `settings.database_url`, run `PRAGMA journal_mode=WAL` once on connect (so the frontend can read while an upload is writing), and expose a `get_db()` generator for FastAPI's `Depends`.
2. In `forensic_models.py`, declare four models with plain columns:
   - `Case`: `case_id`, `case_number`, `name`, `investigator_name`, `organization`, `priority`, `status`, `created_at`
   - `Camera`: `camera_id`, `case_id`, `channel_number`, `name`, `clock_offset_seconds`, `resolution`, `fps`
   - `Evidence`: `evidence_id`, `case_id`, `camera_id` (nullable), `filename`, `evidence_type`, `size_bytes`, `vendor`, `hash_sha256`, `hash_md5`, `is_read_only`, `original_path`, `forensic_copy_path`, `ingested_at`
   - `CustodyBlock`: `block_id`, `case_id`, `block_number`, `previous_hash`, `current_hash`, `timestamp`, `actor_name`, `action`, `payload`
3. Use `Base.metadata.create_all(engine)` at startup. No migration tool.
4. Add a tiny `seed_demo_data()` in `demo_data.py` that inserts one case and four cameras if the `cases` table is empty, so the UI is never blank.

**Inputs & Outputs:** no HTTP routes yet; the file `forensic_evidence.db` appears on first run. All timestamps are stored as ISO 8601 UTC strings (`2026-09-14T09:12:00Z`).

**Gap Check:** The spec's `Device`, `Detection`, `RecoveryRecord`, `Report`, `User` tables are deferred. Evidence stores `vendor` directly instead of linking to a `Device` row; this keeps the demo to four tables.

**Simple Explanation:** "Four tables, created automatically on first start, with one demo case seeded so the dashboard has data."

---

## Part 3 — Pydantic schemas and case endpoints

**Goal:** Expose the case list and case creation with validated input and clean JSON output that matches what the React app expects.

**Files / Folders Involved**
- `backend/app/schemas/forensic_schemas.py`
- update `backend/app/api/routes.py`

**Key Steps**
1. Define `CaseCreate` (input: `case_number`, `name`, `investigator_name`, `organization`, `priority`) and `CaseOut` (output: all columns, `from_attributes=True`).
2. Define `EvidenceOut`, `CameraOut`, `CustodyBlockOut`, `OffsetUpdate` (`clock_offset_seconds: int`) now, so later parts only add routes.
3. Routes:
   - `GET /api/cases` → list ordered by `created_at` desc
   - `POST /api/cases` → insert, then write a `CASE_CREATED` ledger block (the helper arrives in Part 6; leave a one-line call to wire then)
   - `GET /api/cases/{case_id}` → one case or `404`
4. Add `GET /api/adapters` returning a fixed list of the five vendor entries (vendor, filesystem, magic bytes, codecs) from the docs. It is static data, so no table.

**Inputs & Outputs**
- `POST /api/cases` body `{"case_number":"FIR/2026/0412","name":"…","investigator_name":"…","organization":"…","priority":"HIGH"}` → `201` with `CaseOut`
- `GET /api/cases` → `[CaseOut, …]`

**Gap Check:** none.

**Simple Explanation:** "Pydantic checks what comes in, SQLAlchemy stores it, and the same shape goes back out to React."

---

## Part 4 — Hashing engine and write-blocked evidence ingestion

**Goal:** Accept an uploaded file, preserve it as a read-only original plus a working copy, compute dual hashes in chunks, identify the vendor from magic bytes, and record everything.

**Files / Folders Involved**
- `backend/app/hashing/integrity.py`
- `backend/app/parsers/device_identifier.py`
- update `backend/app/api/routes.py`

**Key Steps**
1. `integrity.py` → `compute_hashes(path) -> (sha256_hex, md5_hex)`: open the file once, read 64 KB chunks, update both `hashlib` objects together. Why chunks: a 2 GB DVR image must not be loaded into RAM.
2. `device_identifier.py` → `identify_vendor(header_bytes) -> dict`: scan the first 64 bytes for `b"HIK"`, `b"DAHUA"`, `b"DHAV"`, `b"CPPLUS"`, `b"MATRIX"`, and `b"ftyp"` at offset 4; return vendor + filesystem name or "Generic".
3. Route `POST /api/cases/{case_id}/evidence` (multipart: `file`, form field `evidence_type`):
   1. Stream the upload to `storage/evidence/original/<case_id>/<filename>` with `shutil.copyfileobj`.
   2. `os.chmod(path, stat.S_IREAD)` — the "write-block".
   3. Copy to `storage/evidence/forensic_copies/<case_id>/<filename>`.
   4. Hash the original, identify vendor, insert the `Evidence` row.
   5. Append `EVIDENCE_INGESTED` and `HASH_BASELINE` ledger blocks (Part 6).
4. Route `GET /api/cases/{case_id}/evidence` → list for the case.

**Inputs & Outputs**
- `POST /api/cases/1/evidence` form-data `file=<binary>`, `evidence_type=video` → `EvidenceOut` including `hash_sha256`, `hash_md5`, `vendor`, `is_read_only: true`
- Error: unknown case → `404`; empty file → `400`

**Gap Check:** On Windows, the read-only attribute set by `chmod` blocks normal writes, which is enough for the demo. Note in the README that true write-blocking is a hardware/OS concern.

**Simple Explanation:** "Upload once, lock the original, work on a copy, and seal it with two independent hashes."

---

## Part 5 — Integrity verification and tamper simulation

**Goal:** Prove the hashes mean something: re-read the bytes on disk and compare with the baseline, and offer a demo button that corrupts one byte so the audience sees detection happen.

**Files / Folders Involved**
- update `backend/app/hashing/integrity.py`
- update `backend/app/api/routes.py`

**Key Steps**
1. `verify_file_integrity(evidence) -> dict`: hash the **forensic copy**, compare both digests to the stored baseline, return `is_valid`, `tamper_detected`, the live digests, `checked_at`.
2. `find_first_difference(original_path, copy_path) -> int | None`: compare the two files chunk by chunk and return the first mismatching byte offset (sent as a `0x…` string). Why: the frontend shows "first mutated byte at 0x0001B420".
3. `simulate_tamper(copy_path)`: open the working copy in `r+b`, seek to the middle, XOR one byte with `0x01`. Never touch the original.
4. Routes:
   - `POST /api/evidence/{id}/verify` → result dict; append `INTEGRITY_VERIFIED` or `TAMPER_DETECTED` block.
   - `POST /api/evidence/{id}/simulate-tamper` → performs the flip, then returns the verify result; append `TAMPER_SIMULATED` block.
   - `POST /api/evidence/{id}/restore-copy` → re-copy from the locked original so the demo can be repeated.

**Inputs & Outputs**
- `POST /api/evidence/1/verify` → `{"is_valid":true,"tamper_detected":false,"sha256_disk":"…","md5_disk":"…","checked_at":"…"}`
- `POST /api/evidence/1/simulate-tamper` → same shape with `tamper_detected:true` and `first_mutated_offset:"0x0001B420"`

**Gap Check:** none.

**Simple Explanation:** "Change one bit of the copy and both hashes break; the original stays locked and untouched."

---

## Part 6 — Chain-of-custody ledger

**Goal:** Give every action a tamper-evident audit block chained by SHA-256, and let the client verify the whole chain.

**Files / Folders Involved**
- `backend/app/custody/ledger.py`
- update `backend/app/api/routes.py` (ledger routes, plus wiring the calls left open in Parts 3–5)

**Key Steps**
1. `append_block(db, case_id, actor, action, payload)`: read the last block for the case (or use 64 zeros as the genesis previous hash), build `previous_hash + timestamp + actor + action + payload`, SHA-256 it, insert the new `CustodyBlock`. The string order must match the frontend's `utils/custody.js` so both sides compute the same hash.
2. `verify_chain(db, case_id) -> dict`: walk blocks in order, recompute each hash, check `previous_hash` links; return `{"valid": true}` or `{"valid": false, "broken_block_index": n, "reason": "…"}`.
3. Call `append_block` from: case creation, evidence ingestion (two blocks), verify, simulate-tamper, offset change (Part 7), report export (Part 8).
4. Routes:
   - `GET /api/cases/{id}/ledger` → ordered list of `CustodyBlockOut`
   - `POST /api/cases/{id}/ledger/verify` → verification dict
   - `POST /api/cases/{id}/ledger/tamper-demo` → edits `actor_name` of block #2 directly in the DB without re-hashing (demo only, documented as such), so the next verify fails at block 2.

**Inputs & Outputs**
- `GET /api/cases/1/ledger` → `[{"block_number":0,"previous_hash":"000…","current_hash":"…","timestamp":"…","actor_name":"SYSTEM","action":"CASE_CREATED","payload":"…"}, …]`
- `POST /api/cases/1/ledger/verify` → `{"valid":false,"broken_block_index":2,"reason":"payload changed"}`

**Gap Check:** none. `hashlib` and an ordinary table are enough; there is no need for a blockchain library.

**Simple Explanation:** "Each audit record includes the hash of the one before it, so editing history breaks every hash after the edit."

---

## Part 7 — Signature-scan carver and camera clock offsets

**Goal:** Deliver the two lightweight analysis features the frontend already calls: find video/image signatures inside any uploaded file, and store per-camera clock offsets that normalize a timeline.

**Files / Folders Involved**
- `backend/app/recovery/carver.py`
- update `backend/app/services/demo_data.py` (fixed timeline events)
- update `backend/app/api/routes.py`

**Key Steps**
1. `carver.py` → `scan_signatures(path, max_hits=500) -> list[dict]`: read the file in 1 MB chunks with a small overlap, use one compiled `re` pattern of the alternatives `\x00\x00\x00\x01[\x67\x68\x65\x40]`, `DHAV`, `ftyp`, `\xff\xd8\xff`; for each hit record `cluster_offset`, `hex_signature`, `codec` name, a simple `confidence` (1.0 for JPEG/DHAV, 0.9 for SPS, 0.6 for isolated IDR), and `recovery_status` derived from the confidence.
2. For JPEG hits, look ahead for `\xff\xd9` and, if found, write the slice to `storage/recovered/` and return its `recovered_path` so the file can be downloaded.
3. Routes:
   - `POST /api/recovery/carve` (multipart `file`) → `{"fragments":[…]}`; the upload is written to a temp file, scanned, then deleted.
   - `GET /api/recovery/download/{name}` → `FileResponse` of a recovered fragment.
   - `GET /api/cases/{id}/timeline` → `{"cameras":[CameraOut…],"events":[…]}` where events come from a small fixed list in `demo_data.py` keyed by camera (the CV engine that would produce real events is deferred).
   - `PATCH /api/cameras/{id}/offset` body `{"clock_offset_seconds": 330}` → updated `CameraOut`; append a `CLOCK_OFFSET_SET` ledger block. Original timestamps are never rewritten; normalization is computed when read.

**Inputs & Outputs**
- `POST /api/recovery/carve` → `{"fragments":[{"record_id":1,"cluster_offset":111648,"hex_signature":"00 00 00 01 67","codec":"H.264 SPS","confidence":0.9,"recovery_status":"Recovered"}]}`
- `PATCH /api/cameras/2/offset` `{"clock_offset_seconds":330}` → `{"camera_id":2,"clock_offset_seconds":330,…}`

**Gap Check:** True H.264 reassembly/decoding needs OpenCV plus ffmpeg and is deferred. The regex scan is the honest MVP: it finds and reports what is there, and extracts JPEG keyframes, which need no decoder.

**Simple Explanation:** "We search raw bytes for known video and image headers, and we fix clock drift by storing an offset instead of editing timestamps."

---

## Part 8 — Section 65B PDF report, tests, and packaging

**Goal:** Produce the court-style PDF from stored data, lock in the showcase with six pytest tests, and make the whole thing runnable with Docker and the frontend bundle served from FastAPI.

**Files / Folders Involved**
- `backend/app/reports/pdf_generator.py`
- `backend/tests/test_forensic_platform.py`
- `pytest.ini`
- `backend/Dockerfile`, `docker-compose.yml`
- update `backend/app/main.py` (mount `frontend/dist` as static files)

**Key Steps**
1. `generate_case_report(db, case_id) -> (pdf_path, sha256)`: with ReportLab `SimpleDocTemplate`, build in order: header (case number, investigator, organization, date), evidence table (filename, size, vendor, SHA-256, MD5, lock status), custody chain table (block #, action, actor, timestamp, current hash), a short Section 65B certificate paragraph with examiner name and a signature line. Save to `storage/reports/<case_number>_Section65B.pdf`, hash the PDF, append a `REPORT_EXPORTED` block whose payload is the PDF hash.
2. Route `POST /api/cases/{id}/report` → `FileResponse` with `application/pdf` and an `X-Report-SHA256` header.
3. Tests (each uses `TestClient` with a temp SQLite file and temp storage dir):
   1. hashes are 64/32 hex characters and match `hashlib` on the same bytes
   2. ingestion locks the original and creates a forensic copy
   3. simulate-tamper makes verify return `tamper_detected: true`
   4. ledger block N `previous_hash` equals block N−1 `current_hash`
   5. tamper-demo makes chain verification fail at index 2
   6. report endpoint returns a PDF starting with `%PDF`
4. `pytest.ini`: set `pythonpath = .` and `testpaths = backend/tests`.
5. `Dockerfile` (`python:3.11-slim`, install `libgl1` and friends for OpenCV as the spec lists), `docker-compose.yml` with `forensic_backend` on 8000, `forensic_frontend` on 3000, and the `forensic_storage` volume at `/app/storage`.
6. In `main.py`, if `frontend/dist` exists, mount it at `/` with `StaticFiles(html=True)` **after** the API router so `/api/*` still wins. This gives the single-port deployment from the README.

**Inputs & Outputs**
- `POST /api/cases/1/report` → PDF bytes, header `X-Report-SHA256: <64 hex>`
- `pytest` → 6 passed

**Gap Check:** Pillow is used only to place a thumbnail of a recovered JPEG in the PDF when one exists; skip the thumbnail if none, so the report never fails.

**Simple Explanation:** "One click turns the database into a sealed PDF, the tests prove each promise, and Docker runs everything with one command."

---

## Endpoint summary (matches `frontend/src/services/api.js`)

| Method | Path | Part |
| :--- | :--- | :--- |
| GET | `/api/health`, `/api/metrics` | 1 |
| GET / POST | `/api/cases`, `/api/cases/{id}` | 3 |
| GET | `/api/adapters` | 3 |
| GET / POST | `/api/cases/{id}/evidence` | 4 |
| POST | `/api/evidence/{id}/verify`, `…/simulate-tamper`, `…/restore-copy` | 5 |
| GET / POST | `/api/cases/{id}/ledger`, `…/ledger/verify`, `…/ledger/tamper-demo` | 6 |
| POST / GET | `/api/recovery/carve`, `/api/recovery/download/{name}` | 7 |
| GET / PATCH | `/api/cases/{id}/timeline`, `/api/cameras/{id}/offset` | 7 |
| POST | `/api/cases/{id}/report` | 8 |
| — | `/api/evidence/{id}/detections`, `/api/forensic/universal-diagnose`, `/api/cases/{id}/rtsp` | deferred (frontend falls back to demo data on 404) |

## Suggested build order and time

Parts 1–3 in one sitting (server, tables, cases), Parts 4–6 next (the forensic core and the demo moments), Parts 7–8 last (analysis extras, PDF, tests, Docker). Each part ends with a Swagger check at `http://127.0.0.1:8000/docs`.
