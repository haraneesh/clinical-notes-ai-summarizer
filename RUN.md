# How to Run the Clinical Summary System

## Execution Steps

### Step 1: Install Dependencies (One-time)

#### 1a. Backend Python Dependencies

```bash
cd clinical_summarizer

# Create virtual environment
python3 -m venv .venv

# Activate it
source .venv/bin/activate

# Install Python packages
pip install celery redis psycopg2-binary
pip install pytest crewai pydantic PyYAML python-dotenv
```

**Expected output**: `Successfully installed celery-5.x.x redis-5.x.x ...`

#### 1b. Frontend Node Dependencies

```bash
cd frontend

# Install npm packages
npm install
```

**Expected output**: `added 100+ packages in X seconds`

---

### Step 2: Start Services (4 Terminal Windows)

Open 4 separate terminal windows and run these commands in each:

#### Terminal 1: PostgreSQL

```bash
# macOS
brew services start postgresql

# Or verify if running
psql -U postgres -c "SELECT 1;"
```

**Expected output**: `1`

---

#### Terminal 2: Redis

```bash
# macOS
brew services start redis

# Or verify if running
redis-cli ping
```

**Expected output**: `PONG`

---

#### Terminal 3: Celery Worker

```bash
cd clinical_summarizer

# Activate venv (if not already active)
source .venv/bin/activate

# Start worker
celery -A src.celery_app worker --loglevel=info
```

**Expected output**:
```
celery@hostname ready to accept tasks
```

---

#### Terminal 4: Frontend Dev Server

```bash
cd frontend

# Start dev server
npm run dev
```

**Expected output**:
```
ready - started server on 0.0.0.0:3000, url: http://localhost:3000
```

---

### Step 3: Test the System

#### 3a. Open Browser

```
http://localhost:3000
```

You should see:
- Clinical Summary System dashboard
- "Upload" tab (active)
- Drag-drop area
- "Job History" and "Summary" tabs

#### 3b. Upload a Document

```
Drag clinical_summarizer/samples/note1.txt 
   to the upload area
```

**Expected**: 
- Job ID appears
- Live progress messages show
- Status shows in green banner

#### 3c. Monitor Progress

```
Watch progress update in real-time
See agents processing:
  • Problems Agent
  • Medications Agent
  • Allergies Agent
  • Immunizations Agent
  • Master Synthesis
```

#### 3d. View Results

```
When status = "completed":
1. Click "View Summary →" button
2. See master synthesis JSON
3. Click "Agent Results" tab
4. See each agent's output
```

---

## Quick Test with curl (Alternative)

If you prefer testing via command line:

```bash
# 1. Upload file
curl -X POST http://localhost:3000/api/upload \
  -F "file=@clinical_summarizer/samples/note1.txt"

# 2. Copy job_id from response, e.g: 550e8400-...
JOB_ID="550e8400-e29b-41d4-a716-446655440000"

# 3. Check status
curl http://localhost:3000/api/jobs/$JOB_ID/status

# 4. Get summary (when status = "completed")
curl http://localhost:3000/api/jobs/$JOB_ID/summary

# 5. Get agent results
curl http://localhost:3000/api/jobs/$JOB_ID/agents
```

---

## Verify Everything is Running

Run this checklist:

```bash
# 1. PostgreSQL
psql -U postgres -c "SELECT 1;"
# Expected: 1

# 2. Redis
redis-cli ping
# Expected: PONG

# 3. Frontend
curl http://localhost:3000 -s | head -20
# Expected: HTML content

# 4. Health check
curl http://localhost:3000/api/health
# Expected: JSON response
```

---

## Troubleshooting

### PostgreSQL not found
```bash
# Install
brew install postgresql

# Start
brew services start postgresql

# Verify
psql -U postgres -c "SELECT 1;"
```

### Redis not found
```bash
# Install
brew install redis

# Start
brew services start redis

# Verify
redis-cli ping
```

### Python module not found
```bash
cd clinical_summarizer
source .venv/bin/activate
pip install -r requirements.txt
```

### Node modules missing
```bash
cd frontend
npm install
```

### Port 3000 already in use
```bash
# Find what's using port 3000
lsof -i :3000

# Kill it
kill -9 <PID>

# Restart frontend
npm run dev
```

### Celery worker not responding
```bash
# In Terminal 3, press Ctrl+C
# Then restart:
celery -A src.celery_app worker --loglevel=info
```

### slow pip install
```bash
# If pip is stuck resolving dependencies, Ctrl+C and use:
pip install --no-deps celery redis psycopg2-binary
```

---

## Expected Timeline

| Step | Time | Status |
|------|------|--------|
| 1a. Backend setup | 2-5 min | ⏳ Might be slow first time |
| 1b. Frontend setup | 1 min | ⏳ |
| 2. Start services | 1 min | ✅ All 4 terminals running |
| 3a. Open browser | <1 sec | ✅ Dashboard loads |
| 3b. Upload file | <1 sec | ✅ Job created |
| 3c. Process | 30-60 sec | ⏳ Depends on LLM |
| 3d. View results | <1 sec | ✅ Summary displays |

**Total first-time setup**: ~10-15 minutes

---

## What Each Terminal Does

| Terminal | Service | What to Watch |
|----------|---------|---------------|
| 1 | PostgreSQL | Runs silently (check with `psql`) |
| 2 | Redis | Runs silently (check with `redis-cli`) |
| 3 | Celery Worker | Shows task progress, agent logs |
| 4 | Frontend | Shows build logs, API requests |

---

## To Stop Everything

```bash
# Terminal 1: PostgreSQL
# (background service, use: brew services stop postgresql)

# Terminal 2: Redis
# (background service, use: brew services stop redis)

# Terminal 3: Celery Worker
Ctrl+C

# Terminal 4: Frontend Dev Server
Ctrl+C
```

---

## File Locations

| Path | Purpose |
|------|---------|
| `frontend/.env.local` | Frontend config (auto-created) |
| `clinical_summarizer/.env` | Backend config |
| `frontend/uploads/` | Uploaded files stored here |
| `clinical_summarizer/samples/` | Sample documents |

---

## Next Steps

After system is running:

1. **Read the docs**
   - QUICK_START.md - Overview
   - SYSTEM_OVERVIEW.md - Architecture
   - FRONTEND_SETUP.md - Detailed frontend guide

2. **Test uploads**
   - Upload different file types (.txt, .xml, .cda)
   - Test with small files first
   - Try samples/note1.txt

3. **Monitor processing**
   - Watch Celery terminal for task progress
   - Check browser console (F12) for API calls
   - View database: `psql -U postgres -d clin_summary_test`

4. **Integrate with your system**
   - Use /api/upload for document submission
   - Poll /api/jobs/:id/status for progress
   - Fetch results from /api/jobs/:id/summary

---

## Support

If stuck:
1. Check **logs in each terminal** for error messages
2. Run **troubleshooting checklist** above
3. Verify **all 4 services are running**
4. Check **.env.local** has correct database URL
5. Review **QUICK_START.md** Troubleshooting section

---

## Summary

```bash
# Setup (one-time)
cd clinical_summarizer && python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
cd ../frontend && npm install

# Run (every time, 4 terminals)
brew services start postgresql     # Terminal 1
brew services start redis          # Terminal 2
cd clinical_summarizer && celery -A src.celery_app worker --loglevel=info  # Terminal 3
cd frontend && npm run dev         # Terminal 4

# Access
http://localhost:3000
```

**Done!** System is ready to use.
