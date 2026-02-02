import { NextRequest } from 'next/server'
import { subscribeProgress } from '@/lib/redis'

export async function GET(request: NextRequest) {
  const { searchParams } = new URL(request.url)
  const jobId = searchParams.get('jobId')

  if (!jobId) {
    return new Response('Job ID required', { status: 400 })
  }

  const encoder = new TextEncoder()

  const stream = new ReadableStream<Uint8Array>({
    start(controller) {
      let closed = false
      let unsubscribe: null | (() => Promise<void>) = null
      let closePromise: null | Promise<void> = null

      const send = (payload: unknown) => {
        if (closed) return
        controller.enqueue(encoder.encode(`data: ${JSON.stringify(payload)}\n\n`))
      }

      send({ type: 'connected', jobId, timestamp: new Date().toISOString() })

      const keepAlive = setInterval(() => {
        send({ type: 'ping', timestamp: new Date().toISOString() })
      }, 25000)

      const safeCloseController = () => {
        try {
          controller.close()
        } catch {
          // Ignore double-close races
        }
      }

      const closeStream = async () => {
        if (closePromise) return closePromise

        closePromise = (async () => {
          if (closed) return
          closed = true
          clearInterval(keepAlive)
          try {
            if (unsubscribe) await unsubscribe()
          } finally {
            safeCloseController()
          }
        })()

        return closePromise
      }

      subscribeProgress(jobId, (msg) => {
        send(msg)
      })
        .then((fn) => {
          if (closed) {
            void fn()
            return
          }
          unsubscribe = fn
        })
        .catch((err) => {
          send({ type: 'error', error: String(err) })
          void closeStream()
        })

      const abort = async () => {
        await closeStream()
      }

      if (request.signal.aborted) {
        void abort()
      } else {
        request.signal.addEventListener('abort', () => {
          void abort()
        })
      }
    },
  })

  return new Response(stream, {
    headers: {
      'Content-Type': 'text/event-stream; charset=utf-8',
      'Cache-Control': 'no-cache, no-transform',
      Connection: 'keep-alive',
    },
  })
}
