'use client'

import { useState } from 'react'
import FileUploadSection from '@/components/FileUploadSection'
import JobTracker from '@/components/JobTracker'
import SummaryViewer from '@/components/SummaryViewer'

type Tab = 'upload' | 'jobs' | 'summary'

export default function Home() {
  const [activeTab, setActiveTab] = useState<Tab>('upload')
  const [selectedJobId, setSelectedJobId] = useState<string | null>(null)

  return (
    <main className="min-h-screen bg-gradient-to-br from-slate-50 to-slate-100">
      <div className="max-w-6xl mx-auto px-4 py-8">
        <header className="mb-8">
          <h1 className="text-4xl font-bold text-slate-900 mb-2">
            Clinical Summary System
          </h1>
          <p className="text-lg text-slate-600">
            Upload and process clinical documents (CDA, XML, TXT)
          </p>
        </header>

        <nav className="flex gap-4 mb-8 border-b border-slate-200">
          <button
            onClick={() => setActiveTab('upload')}
            className={`px-4 py-3 font-medium transition-colors ${
              activeTab === 'upload'
                ? 'text-blue-600 border-b-2 border-blue-600'
                : 'text-slate-600 hover:text-slate-900'
            }`}
          >
            Upload
          </button>
          <button
            onClick={() => setActiveTab('jobs')}
            className={`px-4 py-3 font-medium transition-colors ${
              activeTab === 'jobs'
                ? 'text-blue-600 border-b-2 border-blue-600'
                : 'text-slate-600 hover:text-slate-900'
            }`}
          >
            Job History
          </button>
          {selectedJobId && (
            <button
              onClick={() => setActiveTab('summary')}
              className={`px-4 py-3 font-medium transition-colors ${
                activeTab === 'summary'
                  ? 'text-blue-600 border-b-2 border-blue-600'
                  : 'text-slate-600 hover:text-slate-900'
              }`}
            >
              Summary
            </button>
          )}
        </nav>

        <div className="bg-white rounded-lg shadow-md p-8">
          {activeTab === 'upload' && <FileUploadSection />}
          {activeTab === 'jobs' && (
            <JobTracker
              onSelectJob={(jobId) => {
                setSelectedJobId(jobId)
                setActiveTab('summary')
              }}
            />
          )}
          {activeTab === 'summary' && selectedJobId && (
            <SummaryViewer jobId={selectedJobId} />
          )}
        </div>
      </div>
    </main>
  )
}
