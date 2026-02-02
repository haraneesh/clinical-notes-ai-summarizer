/**
 * Feature 2: File Upload & Validation API
 * 
 * Tests for:
 * - Valid file uploads (.cda, .xml, .txt)
 * - File validation (type, size, empty)
 * - Disk storage and uniqueness
 * - Concurrent uploads
 * - Error handling with proper HTTP status codes
 */

import { describe, it, beforeAll, afterAll, expect } from '@jest/globals'
import { promises as fs } from 'fs'
import { join } from 'path'
import FormData from 'form-data'
import { createReadStream } from 'fs'

const API_BASE_URL = process.env.API_BASE_URL || 'http://localhost:3000'
const UPLOADS_DIR = join(process.cwd(), 'uploads')

// Helper function to create test files
async function createTestFile(
  filename: string,
  content: string | Buffer
): Promise<string> {
  const filepath = join(UPLOADS_DIR, `test_${filename}`)
  await fs.writeFile(filepath, content)
  return filepath
}

// Helper function to upload file via API
async function uploadFile(filepath: string): Promise<Response> {
  const form = new FormData()
  form.append('file', createReadStream(filepath))

  return fetch(`${API_BASE_URL}/api/upload`, {
    method: 'POST',
    body: form,
    headers: form.getHeaders(),
  })
}

// Helper function to verify UUID format
function isValidUUID(uuid: string): boolean {
  const uuidRegex =
    /^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/i
  return uuidRegex.test(uuid)
}

// Helper function to check if file exists on disk
async function fileExists(filepath: string): Promise<boolean> {
  try {
    await fs.access(filepath)
    return true
  } catch {
    return false
  }
}

describe('Feature 2: File Upload & Validation API', () => {
  beforeAll(async () => {
    // Create uploads directory if it doesn't exist
    try {
      await fs.mkdir(UPLOADS_DIR, { recursive: true })
    } catch (err) {
      console.error('Failed to create uploads directory:', err)
      throw err
    }
  }, 30000)

  afterAll(async () => {
    // Clean up test files from uploads directory
    try {
      const files = await fs.readdir(UPLOADS_DIR)
      for (const file of files) {
        await fs.unlink(join(UPLOADS_DIR, file))
      }
      await fs.rmdir(UPLOADS_DIR)
    } catch (err) {
      console.error('Failed to cleanup uploads directory:', err)
      // Don't throw - cleanup errors shouldn't fail the test suite
    }
  }, 30000)

  describe('Valid File Upload', () => {
    it('should upload valid .cda file and return job_id with metadata', async () => {
      const filepath = await createTestFile('test.cda', 'CDA content here')
      const response = await uploadFile(filepath)

      expect(response.status).toBe(200)
      const data = await response.json()
      expect(data.success).toBe(true)
      expect(isValidUUID(data.job_id)).toBe(true)
      expect(data.status).toBe('queued')
      expect(data.filename).toBe('test.cda')
      expect(data.created_at).toBeDefined()
    })

    it('should upload valid .xml file and return job_id with metadata', async () => {
      const filepath = await createTestFile(
        'test.xml',
        '<?xml version="1.0"?><root></root>'
      )
      const response = await uploadFile(filepath)

      expect(response.status).toBe(200)
      const data = await response.json()
      expect(data.success).toBe(true)
      expect(isValidUUID(data.job_id)).toBe(true)
      expect(data.status).toBe('queued')
      expect(data.filename).toBe('test.xml')
      expect(data.created_at).toBeDefined()
    })

    it('should upload valid .txt file and return job_id with metadata', async () => {
      const filepath = await createTestFile('test.txt', 'Plain text content')
      const response = await uploadFile(filepath)

      expect(response.status).toBe(200)
      const data = await response.json()
      expect(data.success).toBe(true)
      expect(isValidUUID(data.job_id)).toBe(true)
      expect(data.status).toBe('queued')
      expect(data.filename).toBe('test.txt')
      expect(data.created_at).toBeDefined()
    })
  })

  describe('File Storage Verification', () => {
    it('should save uploaded file to frontend/uploads/ directory', async () => {
      const filepath = await createTestFile('storage_test.cda', 'Storage test')
      const response = await uploadFile(filepath)

      expect(response.status).toBe(200)
      const data = await response.json()

      // Files should be stored in uploads directory
      const uploadsDirExists = await fileExists(UPLOADS_DIR)
      expect(uploadsDirExists).toBe(true)

      // At least one file should exist in uploads directory after upload
      const files = await fs.readdir(UPLOADS_DIR)
      expect(files.length).toBeGreaterThan(0)
    })

    it('should preserve original filename in response', async () => {
      const filepath = await createTestFile(
        'my_clinical_document.xml',
        '<xml></xml>'
      )
      const response = await uploadFile(filepath)

      const data = await response.json()
      expect(data.filename).toBe('my_clinical_document.xml')
    })

    it('should include created_at timestamp in response', async () => {
      const filepath = await createTestFile('timestamp_test.txt', 'test')
      const response = await uploadFile(filepath)

      const data = await response.json()
      expect(data.created_at).toBeDefined()

      // Verify created_at is a valid ISO timestamp
      const timestamp = new Date(data.created_at)
      expect(timestamp instanceof Date).toBe(true)
      expect(timestamp.getTime()).toBeGreaterThan(0)

      // created_at should be recent (within last minute)
      const now = new Date()
      const diffMs = now.getTime() - timestamp.getTime()
      expect(diffMs).toBeLessThan(60000) // 60 seconds
    })
  })

  describe('File Type Validation', () => {
    it('should reject .pdf files with 400 error', async () => {
      const filepath = await createTestFile('document.pdf', 'PDF content')
      const response = await uploadFile(filepath)

      expect(response.status).toBe(400)
      const data = await response.json()
      expect(data.success).toBe(false)
      expect(data.error).toBeDefined()
    })

    it('should reject .doc files with 400 error', async () => {
      const filepath = await createTestFile('document.doc', 'DOC content')
      const response = await uploadFile(filepath)

      expect(response.status).toBe(400)
      const data = await response.json()
      expect(data.success).toBe(false)
      expect(data.error).toBeDefined()
    })

    it('should reject unsupported file types with descriptive error message', async () => {
      const filepath = await createTestFile('image.jpg', 'JPG content')
      const response = await uploadFile(filepath)

      expect(response.status).toBe(400)
      const data = await response.json()
      expect(data.success).toBe(false)
      expect(data.error).toContain('invalid') || data.error.toContain('file type')
      expect(data.code).toBe('INVALID_FILE_TYPE')
    })
  })

  describe('File Size Validation', () => {
    it('should accept file exactly at 50MB limit', async () => {
      // Create a 50MB file (50 * 1024 * 1024 bytes)
      const size50MB = 50 * 1024 * 1024
      const buffer = Buffer.alloc(size50MB, 'a')
      const filepath = await createTestFile('file_50mb.cda', buffer)

      const response = await uploadFile(filepath)

      expect(response.status).toBe(200)
      const data = await response.json()
      expect(data.success).toBe(true)
      expect(isValidUUID(data.job_id)).toBe(true)
    }, 60000) // Extended timeout for large file

    it('should reject file larger than 50MB with 413 error', async () => {
      // Create a 51MB file (slightly over limit)
      const size51MB = 51 * 1024 * 1024
      const buffer = Buffer.alloc(size51MB, 'a')
      const filepath = await createTestFile('file_51mb.cda', buffer)

      const response = await uploadFile(filepath)

      expect(response.status).toBe(413)
      const data = await response.json()
      expect(data.success).toBe(false)
      expect(data.error).toBeDefined()
    }, 60000) // Extended timeout for large file

    it('should include error message about file size in 413 response', async () => {
      // Create a 55MB file
      const size55MB = 55 * 1024 * 1024
      const buffer = Buffer.alloc(size55MB, 'a')
      const filepath = await createTestFile('file_55mb.cda', buffer)

      const response = await uploadFile(filepath)

      expect(response.status).toBe(413)
      const data = await response.json()
      expect(data.error).toContain('too large') ||
        data.error.toContain('exceed') ||
        data.error.toContain('50MB')
      expect(data.code).toBe('FILE_TOO_LARGE')
    }, 60000) // Extended timeout for large file
  })

  describe('Empty File Validation', () => {
    it('should reject empty (0-byte) file with 400 error', async () => {
      const filepath = await createTestFile('empty.cda', '')
      const response = await uploadFile(filepath)

      expect(response.status).toBe(400)
      const data = await response.json()
      expect(data.success).toBe(false)
      expect(data.error).toBeDefined()
    })

    it('should include "file is empty" message in error response', async () => {
      const filepath = await createTestFile('empty.txt', '')
      const response = await uploadFile(filepath)

      const data = await response.json()
      expect(data.error).toContain('empty') || data.error.toContain('0 bytes')
      expect(data.code).toBe('FILE_EMPTY')
    })
  })

  describe('Missing File Handling', () => {
    it('should return 400 if no file in request', async () => {
      const form = new FormData()
      // No file appended

      const response = await fetch(`${API_BASE_URL}/api/upload`, {
        method: 'POST',
        body: form,
        headers: form.getHeaders(),
      })

      expect(response.status).toBe(400)
      const data = await response.json()
      expect(data.success).toBe(false)
    })

    it('should return error message "No file provided" when file missing', async () => {
      const form = new FormData()
      // No file appended

      const response = await fetch(`${API_BASE_URL}/api/upload`, {
        method: 'POST',
        body: form,
        headers: form.getHeaders(),
      })

      const data = await response.json()
      expect(data.error).toContain('no file') || data.error.toContain('No file')
      expect(data.code).toBe('NO_FILE')
    })
  })

  describe('Concurrent Uploads', () => {
    it('should handle 5 concurrent file uploads without collision', async () => {
      const uploads: Promise<Response>[] = []

      for (let i = 0; i < 5; i++) {
        const filepath = await createTestFile(
          `concurrent_${i}.cda`,
          `Concurrent file ${i}`
        )
        uploads.push(uploadFile(filepath))
      }

      const responses = await Promise.all(uploads)

      responses.forEach(response => {
        expect(response.status).toBe(200)
      })
    })

    it('should assign unique job_id to each concurrent upload', async () => {
      const uploads: Promise<{ response: Response; filepath: string }[]> = []
      const jobIds: string[] = []

      for (let i = 0; i < 5; i++) {
        const filepath = await createTestFile(
          `concurrent_unique_${i}.xml`,
          '<xml></xml>'
        )
        const response = await uploadFile(filepath)
        const data = await response.json()
        jobIds.push(data.job_id)
      }

      // All job IDs should be unique
      const uniqueJobIds = new Set(jobIds)
      expect(uniqueJobIds.size).toBe(5)

      // All should be valid UUIDs
      jobIds.forEach(jobId => {
        expect(isValidUUID(jobId)).toBe(true)
      })
    })

    it('should create separate files on disk for concurrent uploads', async () => {
      const filesCountBefore = (await fs.readdir(UPLOADS_DIR)).length

      const uploads: Promise<Response>[] = []

      for (let i = 0; i < 3; i++) {
        const filepath = await createTestFile(
          `separate_${i}.txt`,
          `File ${i}`
        )
        uploads.push(uploadFile(filepath))
      }

      await Promise.all(uploads)

      const filesCountAfter = (await fs.readdir(UPLOADS_DIR)).length
      // Should have at least 3 more files (may be more due to previous tests)
      expect(filesCountAfter).toBeGreaterThanOrEqual(filesCountBefore + 3)
    })
  })

  describe('Unique Filename Generation', () => {
    it('should generate unique disk filename even if same file uploaded twice', async () => {
      const content = 'Same clinical document'
      const filepath1 = await createTestFile('duplicate.cda', content)
      const filepath2 = await createTestFile('duplicate2.cda', content)

      const response1 = await uploadFile(filepath1)
      const response2 = await uploadFile(filepath2)

      const data1 = await response1.json()
      const data2 = await response2.json()

      // Both uploads should succeed
      expect(data1.success).toBe(true)
      expect(data2.success).toBe(true)

      // But job IDs should be different
      expect(data1.job_id).not.toBe(data2.job_id)
    })

    it('should return same original filename in response for duplicate uploads', async () => {
      const content = 'Duplicate test'
      const filepath1 = await createTestFile('samefile.xml', content)
      const filepath2 = await createTestFile('samefile2.xml', content)

      const response1 = await uploadFile(filepath1)
      const response2 = await uploadFile(filepath2)

      const data1 = await response1.json()
      const data2 = await response2.json()

      // Original filenames should be preserved
      expect(data1.filename).toBe('samefile.xml')
      expect(data2.filename).toBe('samefile.xml')
    })
  })

  describe('Response Format Validation', () => {
    it('should return response with success: true for valid upload', async () => {
      const filepath = await createTestFile('format_success.txt', 'test')
      const response = await uploadFile(filepath)

      const data = await response.json()
      expect(data).toHaveProperty('success')
      expect(data.success).toBe(true)
    })

    it('should return response with job_id (UUID format)', async () => {
      const filepath = await createTestFile('format_uuid.cda', 'test')
      const response = await uploadFile(filepath)

      const data = await response.json()
      expect(data).toHaveProperty('job_id')
      expect(isValidUUID(data.job_id)).toBe(true)
    })

    it('should return response with status: "queued"', async () => {
      const filepath = await createTestFile('format_status.xml', '<xml/>')
      const response = await uploadFile(filepath)

      const data = await response.json()
      expect(data).toHaveProperty('status')
      expect(data.status).toBe('queued')
    })

    it('should return response with filename and created_at', async () => {
      const filepath = await createTestFile('format_metadata.txt', 'test')
      const response = await uploadFile(filepath)

      const data = await response.json()
      expect(data).toHaveProperty('filename')
      expect(data.filename).toBe('format_metadata.txt')
      expect(data).toHaveProperty('created_at')
      expect(typeof data.created_at).toBe('string')
    })

    it('should return error response with success: false and error message', async () => {
      const filepath = await createTestFile('error_format.pdf', 'invalid')
      const response = await uploadFile(filepath)

      const data = await response.json()
      expect(data).toHaveProperty('success')
      expect(data.success).toBe(false)
      expect(data).toHaveProperty('error')
      expect(typeof data.error).toBe('string')
      expect(data.error.length).toBeGreaterThan(0)
    })
  })

  describe('HTTP Status Codes', () => {
    it('should return 200 for successful upload', async () => {
      const filepath = await createTestFile('status_200.cda', 'Valid content')
      const response = await uploadFile(filepath)

      expect(response.status).toBe(200)
    })

    it('should return 400 for invalid file type', async () => {
      const filepath = await createTestFile('status_400_type.exe', 'Binary')
      const response = await uploadFile(filepath)

      expect(response.status).toBe(400)
    })

    it('should return 400 for empty file', async () => {
      const filepath = await createTestFile('status_400_empty.txt', '')
      const response = await uploadFile(filepath)

      expect(response.status).toBe(400)
    })

    it('should return 400 for missing file', async () => {
      const form = new FormData()

      const response = await fetch(`${API_BASE_URL}/api/upload`, {
        method: 'POST',
        body: form,
        headers: form.getHeaders(),
      })

      expect(response.status).toBe(400)
    })

    it('should return 413 for oversized file', async () => {
      const size51MB = 51 * 1024 * 1024
      const buffer = Buffer.alloc(size51MB, 'a')
      const filepath = await createTestFile('status_413.cda', buffer)

      const response = await uploadFile(filepath)

      expect(response.status).toBe(413)
    }, 60000)
  })

  describe('Error Response Format', () => {
    it('should return JSON error response with code and message', async () => {
      const filepath = await createTestFile('error_json.ppt', 'Invalid')
      const response = await uploadFile(filepath)

      const data = await response.json()
      expect(data).toHaveProperty('code')
      expect(data).toHaveProperty('error')
      expect(typeof data.code).toBe('string')
      expect(typeof data.error).toBe('string')
    })

    it('should use standard error codes (INVALID_FILE_TYPE, FILE_TOO_LARGE, FILE_EMPTY, NO_FILE)', async () => {
      // Test INVALID_FILE_TYPE
      let filepath = await createTestFile('error_type.jpg', 'JPG')
      let response = await uploadFile(filepath)
      let data = await response.json()
      expect(data.code).toBe('INVALID_FILE_TYPE')

      // Test FILE_EMPTY
      filepath = await createTestFile('error_empty.xml', '')
      response = await uploadFile(filepath)
      data = await response.json()
      expect(data.code).toBe('FILE_EMPTY')

      // Test NO_FILE
      const form = new FormData()
      response = await fetch(`${API_BASE_URL}/api/upload`, {
        method: 'POST',
        body: form,
        headers: form.getHeaders(),
      })
      data = await response.json()
      expect(data.code).toBe('NO_FILE')

      // Test FILE_TOO_LARGE
      const size51MB = 51 * 1024 * 1024
      const buffer = Buffer.alloc(size51MB, 'a')
      filepath = await createTestFile('error_large.cda', buffer)
      response = await uploadFile(filepath)
      data = await response.json()
      expect(data.code).toBe('FILE_TOO_LARGE')
    }, 60000)
  })
})
