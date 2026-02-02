'use client'

import { useEffect, useState } from 'react'

interface Job {
  id: string
  filename: string
  status: string
  created_at: string
  completed_at?: string
  error_message?: string
}

interface JobTrackerProps {
  onSelectJob: (jobId: string) => void
}

const statusColors: Record<string, string> = {
  pending: 'bg-yellow-100 text-yellow-800',
  running_agents: 'bg-blue-100 text-blue-800',
  master_synthesis: 'bg-purple-100 text-purple-800',
  completed: 'bg-green-100 text-green-800',
  failed: 'bg-red-100 text-red-800',
}

const statusIcons: Record<string, string> = {
  pending: '⏳',
  running_agents: '⚙️',
  master_synthesis: '🧠',
  completed: '✅',
  failed: '❌',
}

export default function JobTracker({ onSelectJob }: JobTrackerProps) {
  const [jobs, setJobs] = useState<Job[]>([])
  const [isLoading, setIsLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)
  const [refreshInterval, setRefreshInterval] = useState<NodeJS.Timeout | null>(null)

  useEffect(() => {
    fetchJobs()
    const interval = setInterval(fetchJobs, 2000)
    setRefreshInterval(interval)
    return () => clearInterval(interval)
  }, [])

  const fetchJobs = async () => {
    try {
      const response = await fetch('/api/jobs')
      if (!response.ok) throw new Error('Failed to fetch jobs')
      const data = await response.json()
      setJobs(data.jobs || [])
      setError(null)
    } catch (err) {
      setError('Failed to load jobs')
      console.error(err)
    } finally {
      setIsLoading(false)
    }
  }

  if (isLoading) {
    return <div className="text-center py-8">Loading jobs...</div>
  }

  if (error) {
    return (
      <div className="bg-red-50 border border-red-200 rounded-lg p-4">
        <p className="text-red-800">{error}</p>
      </div>
    )
  }

  if (jobs.length === 0) {
    return (
      <div className="text-center py-12">
        <p className="text-slate-600 text-lg">No jobs yet. Upload a document to get started.</p>
      </div>
    )
  }

  return (
    <div className="space-y-4">
      <div className="flex justify-between items-center mb-4">
        <h2 className="text-2xl font-bold text-slate-900">Job History</h2>
        <button
          onClick={fetchJobs}
          className="px-4 py-2 bg-slate-200 hover:bg-slate-300 rounded-lg font-medium transition-colors"
        >
          Refresh
        </button>
      </div>

      <div className="overflow-x-auto">
        <table className="w-full text-sm">
          <thead className="bg-slate-100 border-b border-slate-200">
            <tr>
              <th className="text-left px-4 py-3 font-medium text-slate-900">Job ID</th>
              <th className="text-left px-4 py-3 font-medium text-slate-900">Filename</th>
              <th className="text-left px-4 py-3 font-medium text-slate-900">Status</th>
              <th className="text-left px-4 py-3 font-medium text-slate-900">Created</th>
              <th className="text-left px-4 py-3 font-medium text-slate-900">Action</th>
            </tr>
          </thead>
          <tbody>
            {jobs.map((job) => (
              <tr key={job.id} className="border-b border-slate-200 hover:bg-slate-50">
                <td className="px-4 py-3">
                  <code className="text-xs bg-slate-100 px-2 py-1 rounded font-mono">
                    {job.id.slice(0, 8)}...
                  </code>
                </td>
                <td className="px-4 py-3 text-slate-900">{job.filename}</td>
                <td className="px-4 py-3">
                  <span className={`inline-flex items-center gap-2 px-3 py-1 rounded-full font-medium ${statusColors[job.status] || 'bg-gray-100'}`}>
                    <span>{statusIcons[job.status] || '❓'}</span>
                    {job.status.replace(/_/g, ' ')}
                  </span>
                </td>
                <td className="px-4 py-3 text-slate-600 text-xs">
                  {new Date(job.created_at).toLocaleString()}
                </td>
                <td className="px-4 py-3">
                  {job.status === 'completed' && (
                    <button
                      onClick={() => onSelectJob(job.id)}
                      className="text-blue-600 hover:text-blue-800 font-medium transition-colors"
                    >
                      View Summary →
                    </button>
                  )}
                  {job.status === 'failed' && (
                    <div className="text-red-600 text-xs">
                      <p className="font-medium">Failed</p>
                      {job.error_message && <p className="mt-1">{job.error_message}</p>}
                    </div>
                  )}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  )
}
