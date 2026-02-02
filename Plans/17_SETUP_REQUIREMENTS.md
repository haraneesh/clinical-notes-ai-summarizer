# Setup Requirements for Feature 1 Tests

## Prerequisites

To run Feature 1 tests and verify the implementation, you need:

### 1. PostgreSQL Database

**Option A: Using Docker (Recommended)**
```bash
docker run --name clin-summary-postgres \
  -e POSTGRES_PASSWORD=postgres \
  -e POSTGRES_DB=clin_summary_test \
  -p 5432:5432 \
  -d postgres:15
```

**Option B: Local Installation**
- macOS: `brew install postgresql@15`
- Linux: `sudo apt-get install postgresql`
- Verify: `psql --version`

**Create test database:**
```bash
createdb -U postgres clin_summary_test
```

### 2. Redis Cache

**Option A: Using Docker (Recommended)**
```bash
docker run --name clin-summary-redis \
  -p 6379:6379 \
  -d redis:7
```

**Option B: Local Installation**
- macOS: `brew install redis`
- Linux: `sudo apt-get install redis-server`
- Verify: `redis-cli --version`

**Start Redis:**
```bash
redis-server
```

### 3. Node.js & npm

- Node.js 18+ (already installed)
- npm 9+ (already installed)

## Environment Configuration

The frontend tests use environment variables from:
1. `frontend/.env.local` (for local development)
2. `frontend/.env.test` (for test runs)

**Current configuration:**
```
DATABASE_URL=postgresql://postgres:postgres@localhost:5432/clin_summary_test
REDIS_URL=redis://localhost:6379
API_BASE_URL=http://localhost:3000
```

Adjust these if your database/redis are on different hosts or ports.

## Running Feature 1 Tests

Once PostgreSQL and Redis are running:

```bash
cd frontend
npm install
npm test
```

Expected output:
```
PASS tests/setup.test.ts
  Feature 1: Project Setup & PostgreSQL Schema
    Database Schema Creation
      ✓ should create jobs table with correct structure
      ✓ should create summaries table with correct structure
      ...
    [32+ tests total]

Test Suites: 1 passed, 1 total
Tests:       34 passed, 34 total
```

## Troubleshooting

### "PostgreSQL connection refused"
- Ensure PostgreSQL is running: `brew services start postgresql` (macOS)
- Check port: `lsof -i :5432`
- Verify database exists: `psql -U postgres -l | grep clin_summary_test`

### "Redis connection refused"
- Ensure Redis is running: `brew services start redis` (macOS)
- Check port: `lsof -i :6379`
- Try manual connection: `redis-cli ping` (should return `PONG`)

### "Cannot find module" errors
- Run `npm install` in the frontend directory
- Clear node_modules: `rm -rf node_modules && npm install`

## Quick Start (Docker Compose)

Create `docker-compose.yml` in project root:

```yaml
version: '3.8'
services:
  postgres:
    image: postgres:15
    environment:
      POSTGRES_PASSWORD: postgres
      POSTGRES_DB: clin_summary_test
    ports:
      - "5432:5432"
    volumes:
      - postgres_data:/var/lib/postgresql/data

  redis:
    image: redis:7
    ports:
      - "6379:6379"

volumes:
  postgres_data:
```

Then run:
```bash
docker-compose up -d
```

## What's Been Implemented

✅ Database client utilities (`lib/db.ts`)
✅ Redis client utilities (`lib/redis.ts`)
✅ Health check API endpoint (`app/api/health/route.ts`)
✅ 34 comprehensive test cases

## Next Steps

1. Set up PostgreSQL and Redis (choose Option A or B above)
2. Run tests: `npm test`
3. All tests should pass (GREEN phase complete)
4. Proceed to Feature 2: File Upload API
