# Quick Start Guide

## 60-Second Setup

### 1. Start Services (4 terminals)

**Terminal 1: PostgreSQL**
```bash
# macOS
brew services start postgresql

# Or verify running
psql -U postgres -c "SELECT 1;"
```

**Terminal 2: Redis**
```bash
# macOS
brew services start redis

# Or verify running
redis-cli ping  # Should return PONG
```

**Terminal 3: Celery Worker**
```bash
cd clinical_summarizer

# Activate venv (if not already)
source .venv/bin/activate

# Start worker
celery -A src.celery_app worker --loglevel=info
```

**Terminal 4: Frontend Dev Server**
```bash
cd frontend

# Install deps (first time only)
npm install

# Start dev server
npm run dev
```

### 2. Access System
- **Frontend**: http://localhost:3000
- **Health Check**: curl http://localhost:3000/api/health

## Basic Workflow

1. **Open Frontend**
   ```
   http://localhost:3000
   ```

2. **Upload Document**
   - Drag file to upload area OR click "Select File"
   - Supported: .cda, .xml, .txt (max 50MB)
   - See job_id appear

3. **Monitor Progress**
   - Live progress appears below upload area
   - Shows which agent is working
   - Real-time updates via WebSocket

4. **View Job Status**
   - Click "Job History" tab
   - See all jobs with status badges
   - Auto-refreshes every 2 seconds

5. **View Results**
   - Click "View Summary →" on completed job
   - See master synthesis JSON
   - Switch to "Agent Results" tab for details

## Common Commands

### Check Status
```bash
# Is PostgreSQL running?
brew services list | grep postgresql

# Is Redis running?
redis-cli ping

# Are Celery workers running?
celery -A src.celery_app inspect active

# Is frontend up?
curl http://localhost:3000
```

### View Logs
```bash
# Frontend errors
# → Browser DevTools (F12)

# Backend errors
# → Celery terminal output

# Database errors
# → PostgreSQL logs
```

### Database Inspection
```bash
# Connect to database
psql -U postgres -d clin_summary_test

# View jobs
SELECT id, filename, status, created_at FROM jobs ORDER BY created_at DESC;

# View summaries
SELECT job_id, created_at FROM summaries LIMIT 5;

# View agent results
SELECT job_id, agent_name, created_at FROM agent_results ORDER BY created_at DESC;
```

### Test API Manually
```bash
# Upload a test file
curl -X POST http://localhost:3000/api/upload \
  -F "file=@clinical_summarizer/samples/note1.txt"

# Get job ID from response, then:
JOB_ID="<job-id>"

# Check status
curl http://localhost:3000/api/jobs/$JOB_ID/status

# Get summary (when complete)
curl http://localhost:3000/api/jobs/$JOB_ID/summary

# Get agent results
curl http://localhost:3000/api/jobs/$JOB_ID/agents
```

## Troubleshooting

### "Connection refused" error
```bash
# Start PostgreSQL
brew services start postgresql

# Start Redis
brew services start redis

# Verify
psql -U postgres -c "SELECT 1;"
redis-cli ping
```

### "Module not found" error
```bash
cd clinical_summarizer
source .venv/bin/activate
pip install -r requirements.txt
```

### Frontend shows "Cannot reach API"
```bash
# Verify .env.local exists
cat frontend/.env.local

# Should have:
# DATABASE_URL=postgresql://postgres:postgres@localhost:5432/clin_summary_test
# REDIS_URL=redis://localhost:6379

# If missing, create it
cp frontend/.env.example frontend/.env.local

# Restart frontend
# Ctrl+C in Terminal 4, then: npm run dev
```

### No jobs appearing in history
```bash
# Check database connection
psql -U postgres -d clin_summary_test -c "SELECT COUNT(*) FROM jobs;"

# If table doesn't exist, check Feature 1 setup
# See FRONTEND_SETUP.md for schema initialization
```

### Progress not updating in real-time
```bash
# Check WebSocket connection
# → Open browser DevTools (F12)
# → Network tab
# → Look for "ws://" connection
# → Should show "101 Switching Protocols"

# If not connecting, verify Redis is running
redis-cli INFO

# Restart Celery worker
# → Ctrl+C in Terminal 3
# → Run: celery -A src.celery_app worker --loglevel=info
```

## File Locations

| File | Purpose |
|------|---------|
| `frontend/.env.local` | Frontend configuration |
| `clinical_summarizer/.env` | Backend configuration |
| `frontend/uploads/` | Uploaded documents |
| `clinical_summarizer/samples/` | Sample documents |
| `plans/task.md` | Master checklist |

## Next Steps

### After Basic Testing
1. See FRONTEND_SETUP.md for full frontend docs
2. See clinical_summarizer/README.md for backend docs
3. See SYSTEM_OVERVIEW.md for architecture
4. See plans/ directory for implementation details

### To Add Features
1. Follow TDD workflow in rules/Agents.md
2. Write tests first in clinical_summarizer/tests/
3. Implement code to pass tests
4. Update frontend if needed

### To Deploy
1. Build frontend: `npm run build`
2. Deploy to Vercel or similar
3. Deploy backend workers (systemd, Docker, etc)
4. See SYSTEM_OVERVIEW.md for deployment section

## Quick Reference

| Component | Port | Command |
|-----------|------|---------|
| PostgreSQL | 5432 | `brew services start postgresql` |
| Redis | 6379 | `brew services start redis` |
| Celery Worker | - | `celery -A src.celery_app worker --loglevel=info` |
| Frontend | 3000 | `npm run dev` |

## Health Check

All running? Test this:
```bash
# 1. Database
psql -U postgres -c "SELECT 1;"

# 2. Redis
redis-cli ping

# 3. Frontend
curl http://localhost:3000/api/health

# 4. Upload file
curl -X POST http://localhost:3000/api/upload \
  -F "file=@clinical_summarizer/samples/note1.txt"
```

If all pass, system is ready! 🎉

---

**Need help?**
1. Check SYSTEM_OVERVIEW.md → Troubleshooting section
2. Check specific setup docs (FRONTEND_SETUP.md, clinical_summarizer/README.md)
3. Check test output: `pytest clinical_summarizer/tests/`
4. Check logs in each terminal

**Happy summarizing!**
