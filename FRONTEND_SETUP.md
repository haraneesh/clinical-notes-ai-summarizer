# Clinical Summary System - Frontend Setup

## Overview

Complete Next.js frontend with TypeScript, Tailwind CSS, and real-time WebSocket progress streaming.

## Architecture

```
User Browser
     ↓
┌─────────────────────────────────────────┐
│      Next.js Frontend (Port 3000)       │
├─────────────────────────────────────────┤
│ ✓ File Upload (drag & drop)             │
│ ✓ Job Status Tracking                   │
│ ✓ Real-time Progress (WebSocket)        │
│ ✓ Summary Viewer                        │
│ ✓ Agent Results Explorer                │
└─────────────────────────────────────────┘
     ↓ API Routes
┌─────────────────────────────────────────┐
│      Node.js API (Same Process)         │
├─────────────────────────────────────────┤
│ POST   /api/upload                      │
│ GET    /api/jobs                        │
│ GET    /api/jobs/:id/status             │
│ GET    /api/jobs/:id/summary            │
│ GET    /api/jobs/:id/agents             │
│ WS     /api/ws?jobId=:id                │
└─────────────────────────────────────────┘
     ↓ Database & Cache
┌─────────────────────────────────────────┐
│      PostgreSQL (jobs, summaries, ...)   │
│      Redis (job queue, progress)         │
└─────────────────────────────────────────┘
     ↓ Backend Services
┌─────────────────────────────────────────┐
│      Celery Workers                     │
│      Agent Pipeline (Athena API)        │
└─────────────────────────────────────────┘
```

## Pages & Components

### Pages
- **`app/page.tsx`** - Main dashboard with tab navigation
  - Upload tab
  - Job History tab
  - Summary viewer tab

### Components
- **`components/FileUploadSection.tsx`** - File upload with drag-drop
- **`components/JobTracker.tsx`** - Job history and status
- **`components/SummaryViewer.tsx`** - View master summary + agent results
- **`components/ProgressMonitor.tsx`** - Real-time progress via WebSocket

### API Routes
- **`app/api/upload/route.ts`** - File upload endpoint
- **`app/api/jobs/route.ts`** - Get all jobs (paginated, ordered by date)
- **`app/api/jobs/[jobId]/status/route.ts`** - Get job status
- **`app/api/jobs/[jobId]/summary/route.ts`** - Get final summary
- **`app/api/jobs/[jobId]/agents/route.ts`** - Get agent results
- **`app/api/ws/route.ts`** - WebSocket for real-time progress

## Database Integration

Uses Feature 1 schema (from frontend/lib/db.ts):
- **jobs** table - Job records
- **summaries** table - Final synthesis output
- **agent_results** table - Individual agent outputs

### Functions
```typescript
getAllJobs()              // Fetch jobs (latest 100)
getJob(jobId)            // Fetch single job
createJob(filename)      // Create new job
updateJob(jobId, updates) // Update job status
getSummary(jobId)        // Fetch final summary
getAgentResults(jobId)   // Fetch agent results
```

## Setup & Installation

### Prerequisites
- Node.js 18+ and npm
- PostgreSQL running (Feature 1 schema)
- Redis running (for Celery)

### Installation

```bash
cd frontend
npm install
```

### Environment Variables

Create `.env.local`:
```bash
DATABASE_URL=postgresql://postgres:postgres@localhost:5432/clin_summary_test
REDIS_URL=redis://localhost:6379
API_BASE_URL=http://localhost:3000
```

### Running Development Server

```bash
cd frontend
npm run dev
```

Visit: http://localhost:3000

### Production Build

```bash
npm run build
npm start
```

## Features Implemented

### 1. File Upload
- Drag & drop support
- File type validation (.cda, .xml, .txt)
- File size validation (max 50MB)
- UUID-based storage on disk
- Database job creation
- Response with job_id for tracking

### 2. Job Tracking
- List all jobs (latest first)
- Real-time status updates (auto-refresh every 2s)
- Status badges with icons
- Error message display
- Direct link to completed summaries

### 3. Real-time Progress
- WebSocket connection per job
- Live agent progress messages
- Timestamp for each event
- Connection status indicator
- Auto-reconnect on disconnect

### 4. Summary Viewer
- Master synthesis in JSON format
- Agent results breakdown
- Copy-to-clipboard functionality
- Formatted JSON display
- All agent outputs visible

### 5. Responsive UI
- Mobile-friendly design
- Tailwind CSS styling
- Smooth transitions
- Accessibility support
- Dark/light mode ready

## User Flows

### Upload & Process
1. User selects or drags file
2. Frontend validates file
3. POST /api/upload
4. Backend creates job, queues Celery tasks
5. Frontend shows job_id and live progress
6. User can switch to Job History tab

### Track Job Status
1. Job History tab lists all jobs
2. Auto-refresh shows status updates
3. Click "View Summary" when complete
4. Navigate to Summary tab

### View Results
1. Summary Viewer shows master synthesis
2. Agent Results tab shows breakdown
3. User can copy JSON output
4. Download/export ready

## Testing

### Manual Testing

1. **Upload Test**
   ```bash
   curl -X POST http://localhost:3000/api/upload \
     -F "file=@sample.txt"
   ```

2. **Jobs List**
   ```bash
   curl http://localhost:3000/api/jobs
   ```

3. **Job Status**
   ```bash
   curl http://localhost:3000/api/jobs/{jobId}/status
   ```

### Browser Testing
1. Open http://localhost:3000
2. Drag file to upload area
3. See job_id and progress
4. Switch to Job History
5. Wait for completion
6. View summary

## Styling

- **Framework**: Tailwind CSS
- **Colors**: Slate theme with blue accents
- **Icons**: Emoji (easily replaceable with icon library)
- **Typography**: System fonts

## Performance Optimizations

- Client-side file validation
- Streaming responses
- Connection pooling (pg)
- Auto-refresh debouncing
- Component lazy loading
- CSS minification (production)

## Future Enhancements

1. Authentication & multi-user support
2. Document templates
3. Batch processing
4. Export to PDF/Word
5. Advanced filtering
6. Full-text search
7. User preferences
8. Dark mode toggle
9. Mobile app (React Native)
10. API rate limiting

## Troubleshooting

### Connection Refused (Database)
- Ensure PostgreSQL is running
- Check DATABASE_URL in .env.local
- Verify credentials

### File Upload Fails
- Check file size (max 50MB)
- Verify file type (.cda, .xml, .txt)
- Check disk space in frontend/uploads/

### Progress Not Updating
- Check Redis connection
- Verify Celery workers running
- Check WebSocket console errors

### Build Errors
- Clear .next: `rm -rf .next`
- Reinstall deps: `npm install`
- Check TypeScript: `npx tsc --noEmit`

## API Reference

### POST /api/upload
Upload clinical document

**Request**: `multipart/form-data` with `file`
**Response**: `{ success, job_id, status, filename, created_at }`

### GET /api/jobs
List all jobs

**Response**: `{ jobs: [...] }` (paginated, ordered DESC by created_at)

### GET /api/jobs/:jobId/status
Get job status

**Response**: `{ id, status, filename, created_at, completed_at, error_message }`

### GET /api/jobs/:jobId/summary
Get final summary

**Response**: `{ summary: { id, job_id, final_summary, created_at } }`

### GET /api/jobs/:jobId/agents
Get agent results

**Response**: `{ results: [{ agent_name, result, created_at }, ...] }`

### WS /api/ws?jobId=:id
WebSocket for live progress

**Message**: `{ agent, message, timestamp }`

## Deployment

### Vercel
```bash
vercel deploy
```

### Docker
See DOCKER_SETUP.md

### Manual VPS
```bash
npm install
npm run build
npm start
```

## Support

For issues or questions, check:
1. Frontend logs: Browser console + Network tab
2. Backend logs: Next.js server output
3. Database logs: PostgreSQL logs
4. Worker logs: Celery worker output
