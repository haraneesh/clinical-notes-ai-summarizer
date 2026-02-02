import { NextRequest, NextResponse } from 'next/server'
import { getAllJobs } from '@/lib/db'

interface JobsResponse {
  jobs: Array<{
    id: string
    filename: string
    status: string
    created_at: string
    completed_at?: string
    error_message?: string
  }>
}

export async function GET(request: NextRequest): Promise<NextResponse<JobsResponse>> {
  try {
    const jobs = await getAllJobs()
    return NextResponse.json(
      {
        jobs: jobs.map((job) => ({
          id: job.id,
          filename: job.filename,
          status: job.status,
          created_at: job.created_at.toISOString(),
          completed_at: job.completed_at?.toISOString(),
          error_message: job.error_message,
        })),
      },
      { status: 200 }
    )
  } catch (error) {
    console.error('Get jobs error:', error)
    return NextResponse.json(
      { jobs: [] },
      { status: 500 }
    )
  }
}
