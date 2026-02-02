import { NextRequest, NextResponse } from 'next/server'
import { getAgentResults } from '@/lib/db'

interface AgentsResponse {
  results?: Array<{
    id: string
    job_id: string
    agent_name: string
    result: Record<string, unknown> | string
    created_at: string
  }>
  error?: string
}

export async function GET(
  request: NextRequest,
  { params }: { params: { jobId: string } }
): Promise<NextResponse<AgentsResponse>> {
  try {
    const results = await getAgentResults(params.jobId)
    
    return NextResponse.json(
      {
        results: results.map((r) => ({
          id: r.id,
          job_id: r.job_id,
          agent_name: r.agent_name,
          result: typeof r.result === 'string' 
            ? (r.result.startsWith('{') ? JSON.parse(r.result) : r.result)
            : r.result,
          created_at: r.created_at.toISOString(),
        })),
      },
      { status: 200 }
    )
  } catch (error) {
    console.error('Get agent results error:', error)
    return NextResponse.json(
      { error: 'Internal server error' },
      { status: 500 }
    )
  }
}
