# Delta Plan: Complete CCD XML → Extract → Summary Capability

## Context
Goal: complete the end-to-end capability: **user uploads CCD/C-CDA XML → system extracts clinically relevant sections → generates a structured summary → persists results → UI/API can retrieve them**.

This delta is based on the current codebase state:
- `frontend/` (Next.js UI + API routes + Postgres access)
- `clinical_summarizer/` (Python summarizer + Celery orchestration)

---

## 1. Current implementation reality (what works today)

### 1.1 What the Next.js app does
- `POST /api/upload`
  - Validates extension + size
  - Saves upload to `frontend/uploads/<uuid>.<ext>`
  - Creates a DB job row via `createJob(filename)`
  - Returns `job_id`

### 1.2 What is missing from Next.js pipeline
- Upload route does **not** trigger processing.
- Upload route does **not** persist the saved file path in the DB.

### 1.3 What the Python backend does
There are two separate Python “pipelines”:

- `clinical_summarizer/src/main.py` (CLI) contains:
  - XML section extraction (`extract_xml_sections`) and cleanup (`xml_cleanup`)
  - Parallel specialist extraction + master synthesis (via CrewAI + prompts)
  - Writes output files under a `results/` directory

- `clinical_summarizer/src/celery_app.py` (Celery worker) contains:
  - Celery tasks and DB writes to `jobs`, `agent_results`, `summaries`
  - BUT extraction logic is currently placeholder (`extract_data_section` = substring search)
  - AND it generates its own `job_id` (not integrated with Next.js job IDs)

---

## 2. Primary gaps preventing “CCD XML → summary” from working end-to-end

- **GAP-1: No processing kickoff from upload**
  - Job is created but never sent to Python/Celery.

- **GAP-2: The worker cannot locate the uploaded file**
  - The uploaded file is saved to disk, but DB does not store `filepath` / `stored_filename`.

- **GAP-3: Mismatched job IDs and job state model**
  - Next.js creates `jobs.id` in Postgres.
  - Python Celery code currently generates a different UUID and inserts its own `jobs` row.

- **GAP-4: CCD extraction logic is not used by the Celery worker**
  - The high-value XML extraction is in `main.py`, but Celery tasks use placeholder parsing.

- **GAP-5: WebSocket progress is not implemented**
  - `/api/ws` only returns a handshake response; it does not stream Redis pub/sub messages.

- **GAP-6: Job status vocabulary inconsistency**
  - `frontend/lib/db.ts:createJob()` sets status to `queued`.
  - UI expects `pending`, `running_agents`, `master_synthesis`, `completed`, `failed`.

---

## 3. Proposed target behavior (minimal “complete capability”)

### Target flow
1. User uploads `.xml` (CCD/C-CDA).
2. System creates job row (status `pending`) with:
   - original filename
   - stored file path or stored filename
3. System enqueues processing asynchronously.
4. Worker reads the CCD XML file, extracts relevant sections, runs LLM summarization.
5. Worker persists:
   - agent results
   - final summary
   - job status transitions
6. UI can:
   - poll status via `/api/jobs/:id/status`
   - fetch summary via `/api/jobs/:id/summary`

### Optional enhancements
- Real-time progress streaming (WebSocket or SSE).

---

## 4. Delta: file-by-file required changes

### 4.1 Database schema delta (required)
**Problem:** worker needs to know which uploaded file belongs to which job.

- **Change**: add a column to `jobs` table in Postgres:
  - `upload_path TEXT` (absolute path) OR
  - `stored_filename VARCHAR(255)` (uuid filename) + derive `uploads/` path

**Where**:
- `frontend/lib/db.ts:initializeDatabase()`

**Acceptance**:
- A created job row has a non-null reference to the saved file.

---

### 4.2 Next.js upload route (required)
**Problem:** upload creates a job, but never enqueues processing.

- **Change A**: when saving file, keep the returned `filepath` and store it in `jobs.upload_path`.
- **Change B**: enqueue processing after job creation.

**Where**:
- `frontend/app/api/upload/route.ts`
- `frontend/lib/db.ts` (extend `createJob` and/or add `updateJob` call with `upload_path`)

**Enqueue options (choose one)**:
- **Option 1 (recommended for correctness): Add a small Python HTTP API**
  - Next.js calls `POST http://localhost:<port>/jobs/:id/start` with file path
  - Python service enqueues Celery tasks using native Python Celery client
  - Pros: clean separation, no shelling out
  - Cons: add a Python web service

- **Option 2 (minimal changes): Spawn a Python enqueue script from Next.js**
  - Next.js runs a command like:
    - `python clinical_summarizer/src/enqueue_job.py --job-id <id> --file <path>`
  - The script calls Celery (`workflow.apply_async()`) with `job_id` and `document_text` (or file path)
  - Pros: no new service
  - Cons: depends on local Python env; production hosting may be tricky

**Acceptance**:
- After upload, the job transitions away from `pending` within a few seconds (worker-dependent).

---

### 4.3 Unify job IDs between Next.js and Python worker (required)
**Problem:** Celery pipeline currently generates a new job id, which breaks lookup from UI.

- **Change**: refactor `clinical_summarizer/src/celery_app.py` to accept **existing job IDs**.

**Target API shape** (one possible approach):
- Replace `create_processing_job(filename, document_text)` with:
  - `start_processing_job(job_id: str, filename: str, document_text: str)`
  - This should update the existing `jobs` row rather than insert a new one.

**Also fix** empty/malformed handling:
- If document is empty/whitespace:
  - update the existing job row to `failed`
  - do not attempt to update a non-existent row

**Acceptance**:
- Job IDs returned from `/api/upload` match the job IDs updated by Celery.
- `/api/jobs/:id/status` reflects worker transitions.

---

### 4.4 Make Celery worker actually process CCD XML (required)
**Problem:** current Celery extraction is placeholder.

- **Change**: reuse or port the XML extraction logic from `clinical_summarizer/src/main.py` into the Celery tasks.

**Two viable implementations**:
- **Option A (recommended): Call a shared “summarize_document_text(text)” function**
  - Extract `ClinicalSummarizer` (or its relevant methods) into an importable module
  - Celery task reads the file into `text` and calls that function

- **Option B (minimal): Call the existing `ClinicalSummarizer.process(text)` directly**
  - Ensure it returns JSON objects (it already returns `final_json`)
  - Avoid writing files or make file output optional

**Where**:
- `clinical_summarizer/src/main.py` (refactor to make core logic importable)
- `clinical_summarizer/src/celery_app.py` (use real parsing + LLM calls)

**Acceptance**:
- Uploading a CCD XML with `<ClinicalDocument>` produces non-empty output in `summaries.final_summary`.

---

### 4.5 Status vocabulary alignment (required)
**Problem:** UI expects a known set of statuses.

- **Change**: choose one canonical vocabulary and update all writers.

**Recommended canonical statuses**:
- `pending` → `running_agents` → `master_synthesis` → `completed` / `failed`

**Where**:
- `frontend/lib/db.ts:createJob()` should start with `pending` (not `queued`).
- Python worker should only write statuses from the same set.
- UI badge map in `frontend/components/JobTracker.tsx` already matches these.

**Acceptance**:
- Job history badges display correctly for all jobs.

---

### 4.6 Progress streaming (optional for capability; required if you want “live progress”)

**Reality check:** Next.js App Router route handlers are not a straightforward place to run a full WebSocket server.

**Two pragmatic options**:
- **Option A (recommended): Replace WebSocket with SSE**
  - Implement `GET /api/jobs/:id/progress` as Server-Sent Events
  - Server subscribes to Redis channel and streams events
  - Frontend uses `EventSource`

- **Option B: Keep WebSocket but move to a custom server**
  - Use a custom Node server with the `ws` package
  - This is more complex and may not deploy cleanly on serverless platforms

**Python side**
- Celery tasks should publish progress to Redis channel `job:{jobId}:progress`.

**Where**:
- `clinical_summarizer/src/celery_app.py` (publish progress)
- `frontend/app/api/ws/route.ts` (replace or remove)
- `frontend/components/ProgressMonitor.tsx` (switch to SSE if chosen)

**Acceptance**:
- During job execution, the UI shows incremental progress events.

---

## 5. Acceptance criteria (definition of “capability complete”)

### Must-have
- Uploading a CCD XML (`.xml`) results in:
  - a job row in DB
  - a completed job status (`completed`)
  - a persisted summary in `summaries` for that job
- `GET /api/jobs/:id/summary` returns non-empty JSON.
- `GET /api/jobs/:id/agents` returns specialist outputs (or at minimum the configured set).

### Should-have
- Error cases:
  - empty file is rejected (400) OR job becomes `failed` with `error_message`
  - malformed XML becomes `failed` with `error_message`

### Nice-to-have
- Live progress streaming.

---

## 6. Suggested work breakdown (BMAD story slices)

1. **Story 1: Persist upload path + status vocabulary alignment**
   - Add `upload_path` (or equivalent)
   - Set initial job status to `pending`

2. **Story 2: Add enqueue mechanism (Python script or service)**
   - Upload triggers background processing

3. **Story 3: Worker reads CCD XML and produces real summary**
   - Use `main.py` extraction + LLM logic

4. **Story 4 (optional): Progress streaming (SSE preferred)**

---

## 7. Open decision points
- Do you want to keep **Celery** as the orchestrator, or is a synchronous “run Python summarizer immediately” acceptable for MVP?
- Do you want **WebSocket** specifically, or is **SSE** acceptable (simpler in Next.js)?
- Should the system store the **full raw CCD content** in DB (generally not recommended for PHI), or only store file path?
