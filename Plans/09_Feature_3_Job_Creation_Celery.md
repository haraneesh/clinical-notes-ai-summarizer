# Feature 3: Job Creation & Celery Integration

**Objective**: Create job record in PostgreSQL and enqueue task to Celery.

**Scope**:
- Create job record in DB (status='queued')
- Enqueue CAMS task to Celery (includes file path)
- Return job_id + initial status
- Handle Celery connection failures gracefully

**Dependencies**: Feature 1 (Project Setup), Feature 2 (File Upload)

**Acceptance Criteria**:
- [ ] Job record created in PostgreSQL with queued status
- [ ] Task enqueued to Celery with correct parameters
- [ ] Job record has timestamps (created_at)
- [ ] Job ID returned matches DB record
- [ ] Celery broker unavailable returns error with fallback message
- [ ] Multiple jobs can be queued concurrently

**Test File**: `frontend/tests/api/job-creation.test.ts`

**Status**: Not started
