# Feature 4: Job Status API

**Objective**: Implement GET `/api/job/[id]` endpoint to retrieve current job status.

**Scope**:
- Fetch job record from PostgreSQL by job_id
- Return status (queued, processing, complete, error)
- Return progress message if available
- Return error message if status=error
- Handle job not found (404)

**Dependencies**: Feature 1 (Project Setup), Feature 3 (Job Creation)

**Acceptance Criteria**:
- [ ] Valid job_id returns 200 + full job object
- [ ] Invalid job_id returns 404
- [ ] Status reflects current state (queued, processing, complete, error)
- [ ] Progress message populated during processing
- [ ] Error message populated on failure
- [ ] Timestamps included (created_at, completed_at)

**Test File**: `frontend/tests/api/job-status.test.ts`

**Status**: Not started
