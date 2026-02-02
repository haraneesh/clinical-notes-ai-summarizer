# Frontend/Backend Integration: Next.js + Celery Implementation Guide

**Goal**: Build a web interface for CAMS that allows users to upload CDA documents and view clinical summaries in real-time with progress updates.

**Tech Stack**:
- **Frontend + API**: Next.js (TypeScript)
- **Async Processing**: Celery + Redis
- **Storage**: PostgreSQL + File System
- **Real-Time Updates**: WebSocket (native Next.js)

---

## Architecture

```
┌──────────────────────────────┐
│     Next.js Full-Stack       │
├──────────────────────────────┤
│ Frontend (React components)  │
│ ├─ Upload form              │
│ ├─ Job status display       │
│ ├─ WebSocket listener       │
│ └─ Summary viewer           │
│                              │
│ API Routes (app/api/)       │
│ ├─ POST /upload            │
│ ├─ GET /job/[id]           │
│ ├─ WS /ws/[job_id]         │
│ └─ GET /job/[id]/summary   │
└──────────┬───────────────────┘
           │ (enqueue task)
           ▼
┌──────────────────────────────┐
│   Celery Worker (Python)     │
├──────────────────────────────┤
│ • Receives CAMS job          │
│ • Calls clinical_summarizer/ │
│ • Emits progress via Redis   │
│ • Stores results in DB       │
└──────────────────────────────┘
           │
     ┌─────┴─────┐
     │           │
┌────▼───┐  ┌────▼──────┐
│ Redis  │  │ PostgreSQL │
│ Broker │  │ Job State  │
└────────┘  └────────────┘
```

---

## Component Breakdown

### 1. Next.js Project Structure
```
clin_summary/
├── clinical_summarizer/        (Python CAMS system - unchanged)
│
└── frontend/                    (New Next.js app)
    ├── app/
    │   ├── api/
    │   │   ├── upload/route.ts          (handle file upload, create job)
    │   │   ├── job/[id]/route.ts        (get job status)
    │   │   ├── job/[id]/summary/route.ts (fetch final summary)
    │   │   └── ws/route.ts              (WebSocket upgrade handler)
    │   ├── page.tsx                      (upload form)
    │   ├── job/[id]/page.tsx            (results display)
    │   └── layout.tsx
    ├── components/
    │   ├── UploadForm.tsx
    │   ├── ProgressMonitor.tsx
    │   ├── SummaryDisplay.tsx
    │   └── WebSocketListener.tsx
    ├── lib/
    │   ├── db.ts                        (PostgreSQL client)
    │   ├── redis.ts                     (Redis client for job queue)
    │   └── types.ts                     (Job, Summary types)
    ├── package.json
    ├── tsconfig.json
    └── next.config.js
```

### 2. Database Schema (PostgreSQL)
```sql
CREATE TABLE jobs (
  id UUID PRIMARY KEY,
  user_id VARCHAR(255),
  filename VARCHAR(255),
  status VARCHAR(50),           -- 'queued', 'processing', 'complete', 'error'
  progress_message TEXT,
  created_at TIMESTAMP DEFAULT NOW(),
  completed_at TIMESTAMP,
  error_message TEXT
);

CREATE TABLE summaries (
  id UUID PRIMARY KEY,
  job_id UUID REFERENCES jobs(id),
  final_summary JSONB,          -- final_summary.json output
  created_at TIMESTAMP DEFAULT NOW()
);

CREATE TABLE agent_results (
  id UUID PRIMARY KEY,
  job_id UUID REFERENCES jobs(id),
  agent_name VARCHAR(100),      -- 'problems', 'medications', etc.
  result JSONB,
  created_at TIMESTAMP
);
```

### 3. Celery Task Definition
```python
# celery_app.py

@app.task(bind=True)
def summarize_clinical_document(self, job_id: str, file_path: str):
    """
    Main Celery task: processes CDA through CAMS pipeline.
    Emits progress updates to Redis for WebSocket listener.
    """
    # 1. Update DB: status = 'processing'
    # 2. Call clinical_summarizer/src/main.py
    # 3. Emit agent-level progress: "Problems agent running..."
    # 4. Emit per-agent completion: "Problems: 5 diagnoses found"
    # 5. Store agent_results in DB
    # 6. Run master synthesis
    # 7. Store final_summary in DB
    # 8. Update DB: status = 'complete'
```

### 4. WebSocket Flow
- **Frontend**: Connects to `/ws/{job_id}` on job submission
- **Next.js**: Subscribes to Redis channel `job:{job_id}:progress`
- **Celery**: Publishes progress events to Redis
- **Next.js**: Broadcasts to WebSocket client
- **Frontend**: Receives updates in real-time, updates UI

### 5. API Endpoints

#### POST `/api/upload`
- Request: FormData with file
- Response: `{ job_id: "uuid", status: "queued" }`
- Action: Validate file, save to disk, create DB job record, enqueue Celery task

#### GET `/api/job/[id]`
- Response: `{ status: "processing", progress_message: "Medications agent running..." }`
- Source: PostgreSQL jobs table

#### GET `/api/job/[id]/summary`
- Response: Full `final_summary.json` from summaries table
- Available after job status = 'complete'

#### WS `/api/ws/[job_id]` (WebSocket)
- Upgrade HTTP to WebSocket
- Subscribe to Redis progress channel
- Send events to client: `{ agent: "medications", message: "..." }`

---

## Implementation Phases

### Phase 1: Project Setup & Database
- [ ] Create Next.js app with TypeScript
- [ ] Set up PostgreSQL schema
- [ ] Configure Redis client
- [ ] Write migration scripts

### Phase 2: File Upload & Job Queue
- [ ] Implement `/api/upload` endpoint
- [ ] Integrate Celery task enqueueing
- [ ] Create Celery worker with basic CAMS integration
- [ ] Test end-to-end: file → job creation → task execution

### Phase 3: Real-Time Updates
- [ ] Implement WebSocket handler `/api/ws`
- [ ] Add Redis pub/sub in Celery worker
- [ ] Create ProgressMonitor component
- [ ] Test progress streaming

### Phase 4: Results Display
- [ ] Implement `/api/job/[id]/summary` endpoint
- [ ] Create SummaryDisplay component (problems, meds, allergies, etc.)
- [ ] Implement status polling fallback (if WebSocket unavailable)
- [ ] Test full UI flow

### Phase 5: Error Handling & Polish
- [ ] Retry logic for failed jobs
- [ ] User-friendly error messages
- [ ] File validation (size, format)
- [ ] Clean up old jobs from DB

---

## Key Integration Points with Existing CAMS

1. **Celery Worker calls**: `python clinical_summarizer/src/main.py --document /path/to/file.txt`
2. **Output parsing**: Read `results/*.json` files from disk
3. **Progress events**: Instrument agents to emit status (see Phase 3 requirements)
4. **Summary storage**: Store `final_summary.json` in DB

---

## Testing Strategy (TDD)

Following `processes/TDD.creating_tests.process.md`:

### Test Scope 1: File Upload & Job Creation
- Test: Valid CDA file upload → job created in DB
- Test: Invalid file type → 400 error
- Test: File size exceeds limit → 413 error
- Test: Job enqueued to Celery

### Test Scope 2: Job Status Tracking
- Test: GET `/api/job/[id]` returns correct status
- Test: Status transitions: queued → processing → complete
- Test: Error status with error_message populated

### Test Scope 3: WebSocket Progress
- Test: WebSocket connects and receives initial status
- Test: Progress events streamed in order
- Test: WebSocket closes gracefully on job completion

### Test Scope 4: Summary Retrieval
- Test: Final summary available after job completion
- Test: Summary contains all agent outputs
- Test: Summary valid JSON structure

---

## Deployment Considerations

- **Containerize**: Dockerfile for Next.js, separate Dockerfile for Celery worker
- **Environment vars**: API URLs, DB credentials, Redis connection
- **Celery concurrency**: Start with 2 workers (adjust based on load)
- **WebSocket**: Requires sticky sessions if load-balancing (or use Socket.IO)

---

## Unknowns / Questions for Reddy

1. **File storage**: Save uploads to disk or S3?
2. **Job retention**: Keep completed jobs forever or purge after 30 days?
3. **User authentication**: Multi-tenant or single-user pilot?
4. **Error handling**: Retry failed jobs automatically or require user resubmission?
5. **Celery concurrency**: How many concurrent CAMS jobs?
