'use client'

import { useEffect, useState } from 'react'

interface ProgressMessage {
  agent: string
  message: string
  timestamp: string
}

interface ProgressMonitorProps {
  jobId: string
}

export default function ProgressMonitor({ jobId }: ProgressMonitorProps) {
  const [progress, setProgress] = useState<ProgressMessage[]>([])
  const [isConnected, setIsConnected] = useState(false)

  useEffect(() => {
    setProgress([])
    setIsConnected(false)

    const es = new EventSource(`/api/ws?jobId=${encodeURIComponent(jobId)}`)

    es.onopen = () => {
      setIsConnected(true)
    }

    es.onmessage = (event) => {
      try {
        const data = JSON.parse(event.data)
        if (data && (data.type === 'ping' || data.type === 'connected')) {
          return
        }
        setProgress((prev) => [...prev, data as ProgressMessage])
      } catch (err) {
        console.error('Failed to parse progress message:', err)
      }
    }

    es.onerror = (error) => {
      console.error('SSE error:', error)
      setIsConnected(false)
    }

    return () => {
      es.close()
    }
  }, [jobId])

  return (
    <div className="bg-slate-50 rounded-lg p-4 border border-slate-200">
      <div className="flex items-center gap-2 mb-4">
        <div className={`w-2 h-2 rounded-full ${isConnected ? 'bg-green-500' : 'bg-red-500'}`} />
        <span className="text-sm font-medium text-slate-700">
          {isConnected ? 'Live' : 'Disconnected'}
        </span>
      </div>

      <div className="space-y-2 max-h-96 overflow-y-auto">
        {progress.length === 0 ? (
          <p className="text-sm text-slate-500 italic">Waiting for progress updates...</p>
        ) : (
          progress.map((msg, idx) => (
            <div key={idx} className="text-sm bg-white p-2 rounded border border-slate-100">
              <div className="flex gap-2">
                <span className="font-medium text-blue-600 min-w-fit">{msg.agent}</span>
                <span className="text-slate-700">{msg.message}</span>
              </div>
              <span className="text-xs text-slate-400 mt-1">
                {new Date(msg.timestamp).toLocaleTimeString()}
              </span>
            </div>
          ))
        )}
      </div>
    </div>
  )
}
