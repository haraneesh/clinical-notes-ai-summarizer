import { NextRequest, NextResponse } from 'next/server'
import { enqueueCeleryJob } from '@/lib/enqueue'
import { getJob, updateJob } from '@/lib/db'

interface EnqueueRequestBody {
  job_id?: string
  file_path?: string
}

interface EnqueueResponse {
  success: boolean
  job_id?: string
  status?: string
  task_id?: string
  error?: string
  code?: string
}

async function sleep(ms: number): Promise<void> {
  await new Promise((resolve) => setTimeout(resolve, ms))
}

export async function POST(request: NextRequest): Promise<NextResponse<EnqueueResponse>> {
  try {
    const body = (await request.json()) as EnqueueRequestBody
    const jobId = body.job_id
    const filePath = body.file_path

    if (!jobId) {
      return NextResponse.json(
        { success: false, error: 'job_id is required', code: 'INVALID_JOB_ID' },
        { status: 400 }
      )
    }

    if (!filePath) {
      return NextResponse.json(
        { success: false, error: 'file_path is required', code: 'INVALID_FILE_PATH' },
        { status: 400 }
      )
    }

    const job = await getJob(jobId)
    if (!job) {
      return NextResponse.json(
        { success: false, error: 'Job not found', code: 'JOB_NOT_FOUND' },
        { status: 404 }
      )
    }

    // Store upload path as early as possible.
    await updateJob(jobId, { upload_path: filePath })

    const maxAttempts = 4
    const backoffsMs = process.env.NODE_ENV === 'test' ? [0, 10, 20, 40] : [0, 1000, 2000, 4000]

    for (let attempt = 1; attempt <= maxAttempts; attempt++) {
      try {
        if (backoffsMs[attempt - 1] > 0) {
          await sleep(backoffsMs[attempt - 1])
        }

        const result = await enqueueCeleryJob({
          jobId,
          filename: job.filename || 'unknown',
          uploadPath: filePath,
        })

        await updateJob(jobId, {
          celery_task_id: result.task_id,
        })

        return NextResponse.json(
          {
            success: true,
            job_id: jobId,
            status: 'pending',
            task_id: result.task_id,
          },
          { status: 200 }
        )
      } catch (err) {
        console.error(`Enqueue attempt ${attempt} failed for job ${jobId}:`, err)
      }
    }

    await updateJob(jobId, {
      status: 'failed',
      error_message: `Failed to enqueue job after ${maxAttempts - 1} retries`,
    })

    return NextResponse.json(
      {
        success: false,
        error: 'Failed to enqueue job after retries',
        code: 'ENQUEUE_FAILED',
      },
      { status: 503 }
    )
  } catch (error) {
    console.error('Enqueue error:', error)
    return NextResponse.json(
      { success: false, error: 'Internal server error' },
      { status: 500 }
    )
  }
}
