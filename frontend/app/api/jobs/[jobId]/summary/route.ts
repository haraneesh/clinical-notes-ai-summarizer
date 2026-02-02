import { NextRequest, NextResponse } from 'next/server'
import { getSummary } from '@/lib/db'

interface SummaryResponse {
  summary?: {
    id: string
    job_id: string
    final_summary: Record<string, unknown>
    created_at: string
  }
  error?: string
}

export async function GET(
  request: NextRequest,
  { params }: { params: { jobId: string } }
): Promise<NextResponse<SummaryResponse>> {
  try {
    const summary = await getSummary(params.jobId)
    
    if (!summary) {
      return NextResponse.json(
        { error: 'Summary not found' },
        { status: 404 }
      )
    }

    return NextResponse.json(
      {
        summary: {
          id: summary.id,
          job_id: summary.job_id,
          final_summary: typeof summary.final_summary === 'string' 
            ? JSON.parse(summary.final_summary) 
            : summary.final_summary,
          created_at: summary.created_at.toISOString(),
        },
      },
      { status: 200 }
    )
  } catch (error) {
    console.error('Get summary error:', error)
    return NextResponse.json(
      { error: 'Internal server error' },
      { status: 500 }
    )
  }
}
