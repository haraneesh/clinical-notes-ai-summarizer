import { NextRequest, NextResponse } from 'next/server'
import { getJob } from '@/lib/db'

interface StatusResponse {
  id: string
  status: string
  filename: string
  created_at: string
  completed_at?: string
  error_message?: string
}

export async function GET(
  request: NextRequest,
  { params }: { params: { jobId: string } }
): Promise<NextResponse<StatusResponse | { error: string }>> {
  try {
    const job = await getJob(params.jobId)
    
    if (!job) {
      return NextResponse.json(
        { error: 'Job not found' },
        { status: 404 }
      )
    }

    return NextResponse.json(
      {
        id: job.id,
        status: job.status,
        filename: job.filename,
        created_at: job.created_at.toISOString(),
        completed_at: job.completed_at?.toISOString(),
        error_message: job.error_message,
      },
      { status: 200 }
    )
  } catch (error) {
    console.error('Get job status error:', error)
    return NextResponse.json(
      { error: 'Internal server error' },
      { status: 500 }
    )
  }
}
