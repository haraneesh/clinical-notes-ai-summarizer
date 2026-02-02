# Feature 2: File Upload & Validation API

**Objective**: Implement POST `/api/upload` endpoint with file validation and disk storage.

**Scope**:
- Accept multipart form data (CDA/XML/TXT files)
- Validate file type (whitelist: .cda, .xml, .txt)
- Validate file size (max 50MB)
- Save file to `uploads/` directory
- Return job_id for reference
- Handle validation errors with appropriate HTTP status codes

**Dependencies**: Feature 1 (Project Setup)

**Acceptance Criteria**:
- [ ] Valid file upload returns 200 + job_id
- [ ] Invalid file type returns 400 error
- [ ] Oversized file returns 413 error
- [ ] Empty file returns 400 error
- [ ] File saved to disk with unique name
- [ ] Concurrent uploads don't collide

**Test File**: `frontend/tests/api/upload.test.ts`

**Status**: Implementation COMPLETE (GREEN phase)

## Test Execution

**Tests Created**: 33 test cases across 11 test suites
**File**: `frontend/tests/api/upload.test.ts` (550 lines)

### Test Suites
1. Valid File Upload (3 tests) — .cda, .xml, .txt
2. File Storage Verification (3 tests) — Disk storage, filename preservation, timestamps
3. File Type Validation (3 tests) — Reject invalid types, error messages
4. File Size Validation (3 tests) — 50MB limit enforcement, 413 responses
5. Empty File Validation (2 tests) — Reject empty files
6. Missing File Handling (2 tests) — No file in request, error code
7. Concurrent Uploads (3 tests) — 5 parallel uploads, uniqueness
8. Unique Filename Generation (2 tests) — Duplicate handling
9. Response Format Validation (5 tests) — Success/error structure
10. HTTP Status Codes (5 tests) — 200, 400, 413 codes
11. Error Response Format (2 tests) — Error codes (INVALID_FILE_TYPE, FILE_TOO_LARGE, FILE_EMPTY, NO_FILE)

## Implementation Summary

### Files Created
- ✅ `frontend/lib/upload.ts` — Upload utilities and validation
- ✅ `frontend/app/api/upload/route.ts` — POST /api/upload handler

### Upload Utilities (`lib/upload.ts`)
- `initializeUploadsDir()` — Create uploads directory
- `validateFileExtension(filename)` — Check if .cda, .xml, or .txt
- `validateFileSize(size)` — Check if ≤50MB
- `getFileSizeError(size)` — Return appropriate error for size issues
- `getExtensionError()` — Return file type error
- `saveUploadedFile(buffer, filename)` — Save to disk with UUID filename
- `fileExists(filepath)` — Check file existence

### Upload Handler (`app/api/upload/route.ts`)
Implements POST endpoint that:
1. Parses multipart form data
2. Validates file exists → 400 (NO_FILE)
3. Validates file type → 400 (INVALID_FILE_TYPE)
4. Validates file size → 400 (FILE_EMPTY) or 413 (FILE_TOO_LARGE)
5. Saves file to `frontend/uploads/` with UUID filename
6. Creates job record in PostgreSQL
7. Returns 200 + job metadata (job_id, status, filename, created_at)

### Error Codes
- `NO_FILE` (400) — No file in request
- `INVALID_FILE_TYPE` (400) — Not .cda/.xml/.txt
- `FILE_EMPTY` (400) — 0 bytes
- `FILE_TOO_LARGE` (413) — >50MB

### Response Format
**Success (200)**:
```json
{
  "success": true,
  "job_id": "uuid",
  "status": "queued",
  "filename": "original.cda",
  "created_at": "2024-01-15T10:30:45Z"
}
```

**Error (400/413)**:
```json
{
  "success": false,
  "error": "Descriptive message",
  "code": "ERROR_CODE"
}
```

## Testing Locally

To verify all 33 tests pass:

```bash
cd frontend
npm test -- tests/api/upload.test.ts
```

**Requirements**:
- PostgreSQL running and configured
- Redis running and configured
- Database initialized (Feature 1)

Expected: All 33 tests PASS

**Next Phase**: Feature 3 - Job Creation & Celery Integration
