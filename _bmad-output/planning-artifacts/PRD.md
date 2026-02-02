# Product Requirements Document (PRD)

## Product: Clinical Summary System (CAMS)

### Document status
- **Source of truth**: Current repository implementation (Next.js + Postgres + Redis + Python summarizer)
- **Scope**: Upload, asynchronous processing, job tracking, and summary viewing for clinical documents

---

## 1. Problem statement
Clinical teams and downstream systems often need a fast, structured summary of a clinical document (C-CDA XML/CDA or free-text notes). Manually extracting problems/medications/allergies/immunizations and synthesizing a concise summary is time-consuming and error-prone.

This system provides a web UI and API for uploading clinical documents, tracking processing as jobs, and retrieving a final summary plus per-agent extractions.

---

## 2. Goals
- Provide a simple workflow to upload a clinical document and retrieve structured summarization outputs.
- Support asynchronous processing with persistent job status and results storage.
- Provide clear monitoring UX (job history + status + errors).
- Provide machine-consumable outputs (JSON) and a human-friendly viewer.

### Success metrics (initial)
- **Upload success rate**: > 99% for supported file types under size limit.
- **Job completion rate**: > 95% (excluding upstream LLM outages).
- **Median time to first result**: < 60 seconds (LLM-dependent).
- **Operational visibility**: health endpoint indicates DB/Redis connectivity.

---

## 3. Non-goals
- User authentication / RBAC / multi-tenant access control.
- PDF/Word export.
- Batch uploads and bulk job management.
- HIPAA-grade compliance guarantees (see risks; security requirements can be expanded).
- Deep clinical validation / terminology normalization (ICD/SNOMED/RxNorm) beyond what the LLM provides.

---

## 4. Users & personas
- **Clinical analyst / care coordinator**
  - Uploads a clinical note and reviews summary + extracted lists.
  - Needs fast turnaround and clear error reporting.

- **Developer / integrator**
  - Uses HTTP endpoints to submit documents and retrieve results.
  - Needs stable APIs, predictable schemas, and job tracking.

---

## 5. User journeys
### 5.1 Upload & process (happy path)
1. User opens the dashboard.
2. User uploads a `.cda`, `.xml`, or `.txt` file (<= 50MB).
3. System creates a job record and begins background processing.
4. User sees live progress updates (agent-by-agent) and/or can view job history.
5. When complete, user opens the summary view.
6. User can copy summary JSON and inspect agent outputs.

### 5.2 Failure path
1. User uploads an invalid file type or oversized file.
2. System rejects the request with a user-readable error.

OR

1. Job is accepted but an agent fails.
2. Job transitions to `failed` with an error message.
3. User can view the failure reason in job history.

---

## 6. Functional requirements

### 6.1 Document ingestion
- **FR-ING-1**: Support uploads via browser UI and `multipart/form-data` API.
- **FR-ING-2**: Validate file extension.
  - Allowed: `.cda`, `.xml`, `.txt`
- **FR-ING-3**: Validate file size.
  - Maximum: `50MB`
  - Reject empty file (0 bytes).
- **FR-ING-4**: Persist uploaded file to disk on the frontend server.
- **FR-ING-5**: Create a job record in PostgreSQL.

### 6.2 Job orchestration
- **FR-JOB-1**: Job lifecycle statuses must be well-defined and consistent across UI/API.
  - Target states:
    - `pending` (created, not started)
    - `running_agents` (parallel agent extraction)
    - `master_synthesis` (final synthesis)
    - `completed`
    - `failed`
- **FR-JOB-2**: Background processing must run asynchronously.
  - Intended implementation: Celery workers with Redis broker/backend.
- **FR-JOB-3**: On completion, write:
  - Agent results for each extraction agent.
  - Final summary document.
  - Completed timestamp.
- **FR-JOB-4**: On failure, set:
  - `status = failed`
  - `error_message`
  - `completed_at`

### 6.3 Result retrieval
- **FR-RES-1**: Provide API to retrieve job status.
- **FR-RES-2**: Provide API to retrieve final summary JSON.
- **FR-RES-3**: Provide API to retrieve per-agent outputs.

### 6.4 Monitoring UX
- **FR-UX-1**: Provide dashboard with three primary areas:
  - Upload
  - Job history
  - Summary view (for a selected job)
- **FR-UX-2**: Job history auto-refreshes and shows state badges.
- **FR-UX-3**: Summary viewer shows:
  - Master summary JSON
  - Agent results list (if available)
  - Copy-to-clipboard for JSON

### 6.5 Real-time progress
- **FR-RT-1**: Provide real-time progress updates per job.
- **FR-RT-2**: Message format:
  - `agent`: string
  - `message`: string
  - `timestamp`: ISO string
- **FR-RT-3**: Client must show connection status and append incoming messages.

### 6.6 Health check
- **FR-HC-1**: Provide a health endpoint that checks connectivity to:
  - PostgreSQL
  - Redis
- **FR-HC-2**: Return `ok` only when both are connected; otherwise `degraded`.

---

## 7. API requirements (current routes)

### 7.1 Upload
- **Endpoint**: `POST /api/upload`
- **Input**: `multipart/form-data` with `file`
- **Responses**:
  - `200`: `{ success: true, job_id, status, filename, created_at }`
  - `400/413`: `{ success: false, error, code }`
  - `500`: `{ success: false, error }`

### 7.2 Jobs list
- **Endpoint**: `GET /api/jobs`
- **Response**: `{ jobs: [{ id, filename, status, created_at, completed_at?, error_message? }, ...] }`

### 7.3 Job status
- **Endpoint**: `GET /api/jobs/:jobId/status`
- **Response**: `{ id, status, filename, created_at, completed_at?, error_message? }`

### 7.4 Summary
- **Endpoint**: `GET /api/jobs/:jobId/summary`
- **Response**: `{ summary: { id, job_id, final_summary, created_at } }`

### 7.5 Agent results
- **Endpoint**: `GET /api/jobs/:jobId/agents`
- **Response**: `{ results: [{ id, job_id, agent_name, result, created_at }, ...] }`

### 7.6 Real-time progress
- **Endpoint**: `WS /api/ws?jobId=:jobId`
- **Messages**: `{ agent, message, timestamp }`

### 7.7 Health
- **Endpoint**: `GET /api/health`
- **Response**: `{ status: 'ok'|'degraded', db: 'connected'|'disconnected', redis: 'connected'|'disconnected', responseTime }`

---

## 8. Data model requirements

### 8.1 PostgreSQL tables
- **jobs**
  - `id` (uuid)
  - `filename`
  - `status`
  - `progress_message` (optional)
  - `created_at`
  - `completed_at` (optional)
  - `error_message` (optional)

- **summaries**
  - `id` (uuid)
  - `job_id` (uuid fk -> jobs)
  - `final_summary` (jsonb)
  - `created_at`

- **agent_results**
  - `id` (uuid)
  - `job_id` (uuid fk -> jobs)
  - `agent_name`
  - `result` (jsonb)
  - `created_at`

### 8.2 Job state machine
- `pending` -> `running_agents` -> `master_synthesis` -> `completed`
- Any failure -> `failed`

---

## 9. Backend processing requirements

### 9.1 Agent pipeline
- **Specialists (parallel)**:
  - Problems extraction
  - Medications extraction
  - Allergies extraction
  - Immunizations extraction
- **Master synthesis (after specialists)**:
  - Integrates and produces final summary

### 9.2 Inputs
- Extractors operate on document text (plain text or extracted sections for XML).

### 9.3 Outputs
- Persist each agent’s output as a structured JSON document or text.
- Persist final summary as JSON.

---

## 10. Non-functional requirements

### 10.1 Security & privacy (PHI)
- Do not log raw clinical documents in plaintext logs by default.
- Ensure secrets are configured via environment variables.
- Consider encryption-at-rest for uploaded files and database.
- Provide data retention controls (future enhancement).

### 10.2 Reliability
- System must handle transient failures to Redis/Postgres with clear errors.
- Background jobs must be retryable (future enhancement).

### 10.3 Performance
- Upload validation should be immediate.
- Job list retrieval should remain performant for at least the latest 100 jobs.

### 10.4 Observability
- Health endpoint must reflect real connectivity.
- Errors should be surfaced to users with actionable messages.

---

## 11. Risks
- **PHI handling**: uploading and persisting clinical documents introduces compliance risk.
- **LLM variability**: outputs may be inconsistent; may require prompt tuning and output validation.
- **Operational complexity**: multiple services (Next.js, Postgres, Redis, Celery workers) are required.

---

## 12. Open questions
- Should uploaded files be retained long-term, or deleted after summarization completes?
- Should there be authentication and per-user isolation (job ownership)?
- What is the expected output schema for `final_summary` (standardized keys)?
- Should the system support PDF ingestion (requires OCR/parsing)?

---

## 13. Implementation notes (observed gaps vs intended requirements)
This section documents mismatches between the intended product flow and the current code behavior.

- **Processing kickoff from `/api/upload`**:
  - The API route saves the file and creates a DB job, but does not (in this repo) invoke the Python/Celery pipeline or send document text to it.

- **WebSocket progress streaming**:
  - The `/api/ws` route currently performs only a WebSocket handshake and does not bridge Redis pub/sub messages to the connected browser client.
  - Frontend `ProgressMonitor` expects JSON messages from the socket.

- **Status vocabulary consistency**:
  - Frontend DB `createJob()` currently initializes status as `queued`, while the UI badge map expects `pending`, `running_agents`, `master_synthesis`, `completed`, `failed`.

These gaps should be resolved if the goal is a fully functional end-to-end upload -> async processing -> real-time progress -> results retrieval workflow.
