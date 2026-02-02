import { spawn } from 'child_process'
import { existsSync } from 'fs'
import { resolve } from 'path'
import { randomUUID } from 'crypto'

export interface EnqueueResult {
  task_id: string
}

export async function enqueueCeleryJob(params: {
  jobId: string
  filename: string
  uploadPath: string
}): Promise<EnqueueResult> {
  if (process.env.NODE_ENV === 'test' || process.env.MOCK_CELERY === 'true') {
    const failsLeftRaw = process.env.MOCK_CELERY_FAILS_LEFT
    const failsLeft = failsLeftRaw ? Number.parseInt(failsLeftRaw, 10) : 0

    if (Number.isFinite(failsLeft) && failsLeft > 0) {
      process.env.MOCK_CELERY_FAILS_LEFT = String(failsLeft - 1)
      throw new Error('Broker connection refused')
    }

    const forcedTaskId = process.env.MOCK_CELERY_TASK_ID

    return {
      task_id: forcedTaskId && forcedTaskId.length > 0 ? forcedTaskId : randomUUID(),
    }
  }

  const venvPythonCandidate = resolve(process.cwd(), '../clinical_summarizer/.venv/bin/python')
  const pythonPath = process.env.PYTHON_BIN || (existsSync(venvPythonCandidate) ? venvPythonCandidate : 'python3')
  const scriptPath = process.env.CELERY_ENQUEUE_SCRIPT || '../clinical_summarizer/src/enqueue_job.py'
  const resolvedScriptPath = resolve(process.cwd(), scriptPath)

  return new Promise<EnqueueResult>((resolve, reject) => {
    const proc = spawn(
      pythonPath,
      [resolvedScriptPath, '--job-id', params.jobId, '--filename', params.filename, '--file', params.uploadPath],
      {
        stdio: ['ignore', 'pipe', 'pipe'],
      }
    )

    let stdout = ''
    let stderr = ''

    proc.stdout.on('data', (chunk) => {
      stdout += chunk.toString()
    })

    proc.stderr.on('data', (chunk) => {
      stderr += chunk.toString()
    })

    proc.on('error', (err) => {
      reject(err)
    })

    proc.on('close', (code) => {
      if (code !== 0) {
        reject(new Error(stderr || `Enqueue failed with exit code ${code}`))
        return
      }

      try {
        const parsed = JSON.parse(stdout.trim()) as EnqueueResult
        if (!parsed.task_id) {
          reject(new Error('Enqueue did not return task_id'))
          return
        }
        resolve(parsed)
      } catch (err) {
        reject(err)
      }
    })
  })
}
