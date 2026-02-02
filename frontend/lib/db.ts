import { Pool } from 'pg'

let pool: Pool | null = null

export function getDbPool(): Pool {
  if (!pool) {
    const databaseUrl = process.env.DATABASE_URL
    if (!databaseUrl) {
      throw new Error('DATABASE_URL environment variable not set')
    }

    pool = new Pool({
      connectionString: databaseUrl,
    })
  }
  return pool
}

export async function initializeDatabase(): Promise<void> {
  const dbPool = getDbPool()

  await dbPool.query(`
    CREATE EXTENSION IF NOT EXISTS pgcrypto;
  `)

  await dbPool.query(`
    CREATE TABLE IF NOT EXISTS jobs (
      id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
      user_id VARCHAR(255),
      filename VARCHAR(255),
      status VARCHAR(50) NOT NULL,
      progress_message TEXT,
      created_at TIMESTAMP NOT NULL DEFAULT NOW(),
      completed_at TIMESTAMP,
      error_message TEXT
    );
  `)

  await dbPool.query(`
    ALTER TABLE jobs
    ADD COLUMN IF NOT EXISTS upload_path TEXT;
  `)

  await dbPool.query(`
    ALTER TABLE jobs
    ADD COLUMN IF NOT EXISTS celery_task_id UUID;
  `)

  await dbPool.query(`
    CREATE TABLE IF NOT EXISTS summaries (
      id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
      job_id UUID NOT NULL REFERENCES jobs(id) ON DELETE CASCADE,
      final_summary JSONB NOT NULL,
      created_at TIMESTAMP NOT NULL DEFAULT NOW()
    );
  `)

  await dbPool.query(`
    CREATE TABLE IF NOT EXISTS agent_results (
      id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
      job_id UUID NOT NULL REFERENCES jobs(id) ON DELETE CASCADE,
      agent_name VARCHAR(100) NOT NULL,
      result JSONB NOT NULL,
      created_at TIMESTAMP NOT NULL DEFAULT NOW()
    );
  `)
}

export interface Job {
  id: string
  user_id?: string
  filename?: string
  status: string
  progress_message?: string
  upload_path?: string
  celery_task_id?: string
  created_at: Date
  completed_at?: Date
  error_message?: string
}

export async function createJob(filename: string): Promise<Job> {
  const dbPool = getDbPool()
  const result = await dbPool.query<Job>(
    'INSERT INTO jobs (filename, status) VALUES ($1, $2) RETURNING *',
    [filename, 'pending']
  )
  return result.rows[0]
}

export async function getJob(jobId: string): Promise<Job | null> {
  const dbPool = getDbPool()
  const result = await dbPool.query<Job>(
    'SELECT * FROM jobs WHERE id = $1',
    [jobId]
  )
  return result.rows[0] || null
}

export async function getAllJobs(): Promise<Job[]> {
  const dbPool = getDbPool()
  const result = await dbPool.query<Job>(
    'SELECT * FROM jobs ORDER BY created_at DESC LIMIT 100'
  )
  return result.rows
}

export async function updateJob(
  jobId: string,
  updates: Partial<Job>
): Promise<Job> {
  const dbPool = getDbPool()

  const setClauses: string[] = []
  const values: unknown[] = []
  let paramCount = 1

  if (updates.status !== undefined) {
    setClauses.push(`status = $${paramCount++}`)
    values.push(updates.status)
  }
  if (updates.progress_message !== undefined) {
    setClauses.push(`progress_message = $${paramCount++}`)
    values.push(updates.progress_message)
  }
  if (updates.completed_at !== undefined) {
    setClauses.push(`completed_at = $${paramCount++}`)
    values.push(updates.completed_at)
  }
  if (updates.error_message !== undefined) {
    setClauses.push(`error_message = $${paramCount++}`)
    values.push(updates.error_message)
  }
  if (updates.upload_path !== undefined) {
    setClauses.push(`upload_path = $${paramCount++}`)
    values.push(updates.upload_path)
  }
  if (updates.celery_task_id !== undefined) {
    setClauses.push(`celery_task_id = $${paramCount++}`)
    values.push(updates.celery_task_id)
  }

  if (setClauses.length === 0) {
    return (await getJob(jobId)) as Job
  }

  values.push(jobId)
  const query = `UPDATE jobs SET ${setClauses.join(', ')} WHERE id = $${paramCount} RETURNING *`

  const result = await dbPool.query<Job>(query, values)
  return result.rows[0]
}

export interface Summary {
  id: string
  job_id: string
  final_summary: Record<string, unknown>
  created_at: Date
}

export async function storeSummary(
  jobId: string,
  finalSummary: Record<string, unknown>
): Promise<Summary> {
  const dbPool = getDbPool()
  const result = await dbPool.query<Summary>(
    'INSERT INTO summaries (job_id, final_summary) VALUES ($1, $2) RETURNING *',
    [jobId, JSON.stringify(finalSummary)]
  )
  const summary = result.rows[0]
  return {
    ...summary,
    final_summary: typeof summary.final_summary === 'string' 
      ? JSON.parse(summary.final_summary)
      : summary.final_summary
  }
}

export async function getSummary(jobId: string): Promise<Summary | null> {
  const dbPool = getDbPool()
  const result = await dbPool.query<Summary>(
    'SELECT * FROM summaries WHERE job_id = $1',
    [jobId]
  )
  if (result.rows.length === 0) return null
  
  const summary = result.rows[0]
  return {
    ...summary,
    final_summary: typeof summary.final_summary === 'string' 
      ? JSON.parse(summary.final_summary)
      : summary.final_summary
  }
}

export interface AgentResult {
  id: string
  job_id: string
  agent_name: string
  result: Record<string, unknown>
  created_at: Date
}

export async function storeAgentResult(
  jobId: string,
  agentName: string,
  result: Record<string, unknown>
): Promise<AgentResult> {
  const dbPool = getDbPool()
  const queryResult = await dbPool.query<AgentResult>(
    'INSERT INTO agent_results (job_id, agent_name, result) VALUES ($1, $2, $3) RETURNING *',
    [jobId, agentName, JSON.stringify(result)]
  )
  const agentResult = queryResult.rows[0]
  return {
    ...agentResult,
    result: typeof agentResult.result === 'string' 
      ? JSON.parse(agentResult.result)
      : agentResult.result
  }
}

export async function getAgentResults(jobId: string): Promise<AgentResult[]> {
  const dbPool = getDbPool()
  const result = await dbPool.query<AgentResult>(
    'SELECT * FROM agent_results WHERE job_id = $1 ORDER BY created_at ASC',
    [jobId]
  )
  return result.rows.map((r: AgentResult) => ({
    ...r,
    result: typeof r.result === 'string' 
      ? JSON.parse(r.result)
      : r.result
  }))
}

export async function closeDb(): Promise<void> {
  if (pool) {
    await pool.end()
    pool = null
  }
}
