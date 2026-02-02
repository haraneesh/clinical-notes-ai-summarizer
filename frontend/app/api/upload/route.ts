import { NextRequest, NextResponse } from 'next/server'
import { createJob, updateJob } from '@/lib/db'
import { enqueueCeleryJob } from '@/lib/enqueue'
import {
  initializeUploadsDir,
  validateFileExtension,
  getFileSizeError,
  getExtensionError,
  saveUploadedFile,
} from '@/lib/upload'

interface UploadResponse {
  success: boolean
  job_id?: string
  status?: string
  filename?: string
  created_at?: string
  error?: string
  code?: string
}

export async function POST(request: NextRequest): Promise<NextResponse<UploadResponse>> {
  try {
    // Initialize uploads directory
    await initializeUploadsDir()

    // Parse form data
    const formData = await request.formData()
    const file = formData.get('file') as File | null

    // Check if file exists
    if (!file) {
      return NextResponse.json(
        {
          success: false,
          error: 'No file provided',
          code: 'NO_FILE',
        },
        { status: 400 }
      )
    }

    const filename = file.name
    const fileSize = file.size

    // Validate file extension
    if (!validateFileExtension(filename)) {
      return NextResponse.json(
        {
          success: false,
          error: getExtensionError().message,
          code: 'INVALID_FILE_TYPE',
        },
        { status: 400 }
      )
    }

    // Validate file size
    const sizeError = getFileSizeError(fileSize)
    if (sizeError) {
      const statusCode = sizeError.code === 'FILE_TOO_LARGE' ? 413 : 400
      return NextResponse.json(
        {
          success: false,
          error: sizeError.message,
          code: sizeError.code,
        },
        { status: statusCode }
      )
    }

    // Read file buffer
    const buffer = await file.arrayBuffer()
    const fileBuffer = Buffer.from(buffer)

    // Save file to disk
    const filepath = await saveUploadedFile(fileBuffer, filename)

    // Create job in database
    const job = await createJob(filename)

    await updateJob(job.id, {
      upload_path: filepath,
    })

    try {
      const enqueueResult = await enqueueCeleryJob({
        jobId: job.id,
        filename,
        uploadPath: filepath,
      })
      await updateJob(job.id, {
        celery_task_id: enqueueResult.task_id,
      })
    } catch (enqueueError) {
      console.error('Enqueue error:', enqueueError)
      await updateJob(job.id, {
        status: 'failed',
        error_message: 'Failed to enqueue background processing',
      })
    }

    return NextResponse.json(
      {
        success: true,
        job_id: job.id,
        status: job.status,
        filename: job.filename,
        created_at: job.created_at.toISOString(),
      },
      { status: 200 }
    )
  } catch (error) {
    console.error('Upload error:', error)
    return NextResponse.json(
      {
        success: false,
        error: 'Internal server error',
      },
      { status: 500 }
    )
  }
}
