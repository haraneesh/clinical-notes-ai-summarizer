'use client'

import { useState } from 'react'
import ProgressMonitor from './ProgressMonitor'

interface UploadResponse {
  success: boolean
  job_id?: string
  status?: string
  filename?: string
  created_at?: string
  error?: string
  code?: string
}

export default function FileUploadSection() {
  const [isDragging, setIsDragging] = useState(false)
  const [isUploading, setIsUploading] = useState(false)
  const [uploadResult, setUploadResult] = useState<UploadResponse | null>(null)
  const [error, setError] = useState<string | null>(null)

  const handleDragOver = (e: React.DragEvent) => {
    e.preventDefault()
    setIsDragging(true)
  }

  const handleDragLeave = () => {
    setIsDragging(false)
  }

  const handleDrop = (e: React.DragEvent) => {
    e.preventDefault()
    setIsDragging(false)
    const files = e.dataTransfer.files
    if (files.length > 0) {
      uploadFile(files[0])
    }
  }

  const handleFileSelect = (e: React.ChangeEvent<HTMLInputElement>) => {
    const files = e.currentTarget.files
    if (files && files.length > 0) {
      uploadFile(files[0])
    }
  }

  const uploadFile = async (file: File) => {
    setError(null)
    setUploadResult(null)
    setIsUploading(true)

    const formData = new FormData()
    formData.append('file', file)

    try {
      const response = await fetch('/api/upload', {
        method: 'POST',
        body: formData,
      })

      const data: UploadResponse = await response.json()

      if (data.success) {
        setUploadResult(data)
      } else {
        setError(data.error || 'Upload failed')
      }
    } catch (err) {
      setError('Network error during upload')
      console.error(err)
    } finally {
      setIsUploading(false)
    }
  }

  return (
    <div className="space-y-6">
      <div
        onDragOver={handleDragOver}
        onDragLeave={handleDragLeave}
        onDrop={handleDrop}
        className={`border-2 border-dashed rounded-lg p-8 text-center transition-colors ${
          isDragging
            ? 'border-blue-500 bg-blue-50'
            : 'border-slate-300 bg-slate-50 hover:border-slate-400'
        }`}
      >
        <div className="space-y-4">
          <div className="text-4xl">📄</div>
          <div>
            <p className="text-lg font-medium text-slate-900 mb-2">
              Drag and drop your clinical document here
            </p>
            <p className="text-sm text-slate-600 mb-4">
              Supported formats: .cda, .xml, .txt (max 50MB)
            </p>
            <label className="inline-block">
              <input
                type="file"
                onChange={handleFileSelect}
                accept=".cda,.xml,.txt"
                disabled={isUploading}
                className="hidden"
              />
              <span className="inline-block px-6 py-2 bg-blue-600 text-white rounded-lg hover:bg-blue-700 cursor-pointer font-medium transition-colors disabled:opacity-50">
                {isUploading ? 'Uploading...' : 'Select File'}
              </span>
            </label>
          </div>
        </div>
      </div>

      {error && (
        <div className="bg-red-50 border border-red-200 rounded-lg p-4">
          <p className="text-red-800 font-medium">Upload Error</p>
          <p className="text-red-700 text-sm mt-1">{error}</p>
        </div>
      )}

      {uploadResult && (
        <div className="bg-green-50 border border-green-200 rounded-lg p-4 space-y-4">
          <div className="flex items-start gap-3">
            <span className="text-2xl">✅</span>
            <div className="flex-1">
              <p className="font-medium text-green-900">Upload Successful</p>
              <p className="text-green-700 text-sm mt-1">
                Document is now being processed
              </p>
            </div>
          </div>
          
          <div className="bg-white rounded p-3 space-y-2 text-sm">
            <div>
              <span className="font-medium text-slate-700">Job ID:</span>
              <code className="ml-2 text-xs bg-slate-100 px-2 py-1 rounded">
                {uploadResult.job_id}
              </code>
            </div>
            <div>
              <span className="font-medium text-slate-700">Filename:</span>
              <span className="ml-2 text-slate-600">{uploadResult.filename}</span>
            </div>
            <div>
              <span className="font-medium text-slate-700">Status:</span>
              <span className="ml-2 text-slate-600">{uploadResult.status}</span>
            </div>
            <div>
              <span className="font-medium text-slate-700">Created:</span>
              <span className="ml-2 text-slate-600">
                {uploadResult.created_at && new Date(uploadResult.created_at).toLocaleString()}
              </span>
            </div>
          </div>

          {uploadResult.job_id && (
            <ProgressMonitor jobId={uploadResult.job_id} />
          )}
        </div>
      )}
    </div>
  )
}
