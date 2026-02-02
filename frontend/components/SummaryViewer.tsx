'use client'

import { useEffect, useState } from 'react'

interface SummaryData {
  id: string
  job_id: string
  final_summary: Record<string, unknown>
  created_at: string
}

interface SummaryViewerProps {
  jobId: string
}

export default function SummaryViewer({ jobId }: SummaryViewerProps) {
  const [summary, setSummary] = useState<SummaryData | null>(null)
  const [agentResults, setAgentResults] = useState<any[]>([])
  const [isLoading, setIsLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)
  const [activeTab, setActiveTab] = useState<'summary' | 'agents'>('summary')

  useEffect(() => {
    fetchSummary()
  }, [jobId])

  const fetchSummary = async () => {
    try {
      const [summaryRes, agentsRes] = await Promise.all([
        fetch(`/api/jobs/${jobId}/summary`),
        fetch(`/api/jobs/${jobId}/agents`),
      ])

      if (!summaryRes.ok) throw new Error('Failed to fetch summary')
      const summaryData = await summaryRes.json()
      setSummary(summaryData.summary)

      if (agentsRes.ok) {
        const agentsData = await agentsRes.json()
        setAgentResults(agentsData.results || [])
      }

      setError(null)
    } catch (err) {
      setError('Failed to load summary')
      console.error(err)
    } finally {
      setIsLoading(false)
    }
  }

  if (isLoading) {
    return <div className="text-center py-8">Loading summary...</div>
  }

  if (error) {
    return (
      <div className="bg-red-50 border border-red-200 rounded-lg p-4">
        <p className="text-red-800">{error}</p>
      </div>
    )
  }

  if (!summary) {
    return (
      <div className="text-center py-8">
        <p className="text-slate-600">No summary available yet</p>
      </div>
    )
  }

  return (
    <div className="space-y-6">
      <div className="bg-blue-50 border border-blue-200 rounded-lg p-4">
        <p className="text-sm text-blue-700">
          <span className="font-medium">Job ID:</span> {jobId}
        </p>
      </div>

      <div className="flex gap-4 border-b border-slate-200">
        <button
          onClick={() => setActiveTab('summary')}
          className={`px-4 py-3 font-medium transition-colors ${
            activeTab === 'summary'
              ? 'text-blue-600 border-b-2 border-blue-600'
              : 'text-slate-600 hover:text-slate-900'
          }`}
        >
          Master Summary
        </button>
        {agentResults.length > 0 && (
          <button
            onClick={() => setActiveTab('agents')}
            className={`px-4 py-3 font-medium transition-colors ${
              activeTab === 'agents'
                ? 'text-blue-600 border-b-2 border-blue-600'
                : 'text-slate-600 hover:text-slate-900'
            }`}
          >
            Agent Results ({agentResults.length})
          </button>
        )}
      </div>

      {activeTab === 'summary' && (
        <div className="space-y-4">
          <div className="bg-slate-50 rounded-lg p-6 font-mono text-sm">
            <pre className="whitespace-pre-wrap overflow-auto max-h-96">
              {JSON.stringify(summary.final_summary, null, 2)}
            </pre>
          </div>
          <button
            onClick={() => {
              const json = JSON.stringify(summary.final_summary, null, 2)
              navigator.clipboard.writeText(json)
            }}
            className="px-4 py-2 bg-slate-200 hover:bg-slate-300 rounded-lg font-medium transition-colors"
          >
            Copy JSON
          </button>
        </div>
      )}

      {activeTab === 'agents' && (
        <div className="space-y-4">
          {agentResults.map((result, idx) => (
            <div key={idx} className="border border-slate-200 rounded-lg overflow-hidden">
              <div className="bg-slate-100 px-4 py-3 font-medium text-slate-900">
                {result.agent_name}
              </div>
              <div className="p-4 bg-slate-50 font-mono text-sm">
                <pre className="whitespace-pre-wrap overflow-auto max-h-48">
                  {typeof result.result === 'string'
                    ? result.result
                    : JSON.stringify(result.result, null, 2)}
                </pre>
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  )
}
