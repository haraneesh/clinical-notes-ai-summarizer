# Feature 6: Summary Retrieval API

**Objective**: Implement GET `/api/job/[id]/summary` endpoint to retrieve completed summary.

**Scope**:
- Fetch summary from PostgreSQL summaries table by job_id
- Return final_summary.json (full CAMS output)
- Return 404 if summary not found
- Return 202 (Accepted) if job still processing
- Cache summary in Redis for performance

**Dependencies**: Feature 1 (Project Setup), Feature 4 (Job Status)

**Acceptance Criteria**:
- [ ] Completed job returns 200 + full summary JSON
- [ ] Processing job returns 202 (come back later)
- [ ] Failed job returns 400 + error_message
- [ ] Invalid job_id returns 404
- [ ] Summary includes all agent outputs (problems, medications, allergies, immunizations, notes)
- [ ] Summary structure matches final_summary.json schema from CAMS
- [ ] Redis cache prevents repeated DB queries

**Test File**: `frontend/tests/api/summary.test.ts`

**Status**: Not started
