# Feature 9: Task Orchestration (CAMS Integration)

**Objective**: Implement Celery task that calls clinical_summarizer pipeline and emits progress.

**Scope**:
- Define `summarize_clinical_document(job_id, file_path)` Celery task
- Call `clinical_summarizer/src/main.py --document {file_path}`
- Capture agent-level outputs (problems.json, meds.json, etc.)
- Emit progress events to Redis for each agent
- Store agent results in PostgreSQL
- Handle errors and update job status
- Store final_summary.json in DB

**Dependencies**: Feature 8 (Celery Worker), Feature 1 (DB schema)

**Acceptance Criteria**:
- [ ] Task receives job_id and file_path
- [ ] Main.py executes successfully
- [ ] Progress events published to Redis `job:{job_id}:progress`
- [ ] Each agent completion emits event (Problems, Medications, Allergies, etc.)
- [ ] Agent results stored in agent_results table with timestamps
- [ ] Final summary stored in summaries table
- [ ] Job status updated to 'complete' on success
- [ ] Job status updated to 'error' with message on failure
- [ ] File not found handled gracefully
- [ ] LLM API errors propagated and logged

**Test File**: `celery_worker/tests/task_orchestration.test.py`

**Status**: Not started
