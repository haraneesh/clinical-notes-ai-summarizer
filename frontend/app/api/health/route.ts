import { NextResponse } from 'next/server'
import { getDbPool } from '@/lib/db'
import { getRedisClient } from '@/lib/redis'

interface HealthResponse {
  status: 'ok' | 'degraded'
  db: 'connected' | 'disconnected'
  redis: 'connected' | 'disconnected'
  responseTime: number
}

export async function GET(): Promise<NextResponse<HealthResponse>> {
  const startTime = Date.now()
  let dbStatus: 'connected' | 'disconnected' = 'disconnected'
  let redisStatus: 'connected' | 'disconnected' = 'disconnected'

  try {
    const pool = getDbPool()
    const client = await pool.connect()
    client.release()
    dbStatus = 'connected'
  } catch (err) {
    console.error('Database health check failed:', err)
  }

  try {
    const redisClient = await getRedisClient()
    if (redisClient.isOpen) {
      redisStatus = 'connected'
    }
  } catch (err) {
    console.error('Redis health check failed:', err)
  }

  const responseTime = Date.now() - startTime
  const status = dbStatus === 'connected' && redisStatus === 'connected' ? 'ok' : 'degraded'

  return NextResponse.json(
    {
      status,
      db: dbStatus,
      redis: redisStatus,
      responseTime,
    },
    {
      status: status === 'ok' ? 200 : 503,
    }
  )
}
