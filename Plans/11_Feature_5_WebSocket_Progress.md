# Feature 5: WebSocket Progress Streaming API

**Objective**: Implement WS `/api/ws/[job_id]` endpoint for real-time progress updates.

**Scope**:
- Upgrade HTTP connection to WebSocket
- Subscribe to Redis channel `job:{job_id}:progress`
- Stream progress events to connected client
- Handle connection errors and disconnects
- Send initial job status on connect
- Gracefully close on job completion

**Dependencies**: Feature 1 (Project Setup), Feature 3 (Job Creation)

**Acceptance Criteria**:
- [ ] WebSocket connects successfully
- [ ] Initial job status sent immediately on connect
- [ ] Progress events streamed from Redis in real-time
- [ ] Events formatted as JSON: { agent: string, message: string, timestamp: string }
- [ ] Connection closes gracefully when job completes
- [ ] Invalid job_id returns 404 before upgrade
- [ ] Multiple concurrent connections don't interfere
- [ ] Reconnection attempts handled properly

**Test File**: `frontend/tests/api/websocket.test.ts`

**Status**: Not started
