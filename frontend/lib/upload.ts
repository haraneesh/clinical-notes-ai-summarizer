import { promises as fs } from 'fs'
import { join } from 'path'
import { randomUUID } from 'crypto'

export const UPLOADS_DIR = join(process.cwd(), 'uploads')
export const MAX_FILE_SIZE = 50 * 1024 * 1024 // 50MB
export const ALLOWED_EXTENSIONS = ['.cda', '.xml', '.txt']

export interface UploadError {
  code: 'INVALID_FILE_TYPE' | 'FILE_TOO_LARGE' | 'FILE_EMPTY' | 'NO_FILE'
  message: string
}

export async function initializeUploadsDir(): Promise<void> {
  try {
    await fs.mkdir(UPLOADS_DIR, { recursive: true })
  } catch (err) {
    console.error('Failed to create uploads directory:', err)
    throw err
  }
}

export function validateFileExtension(filename: string): boolean {
  const ext = filename.substring(filename.lastIndexOf('.')).toLowerCase()
  return ALLOWED_EXTENSIONS.includes(ext)
}

export function validateFileSize(size: number): boolean {
  return size > 0 && size <= MAX_FILE_SIZE
}

export function getFileSizeError(size: number): UploadError | null {
  if (size === 0) {
    return {
      code: 'FILE_EMPTY',
      message: 'File is empty (0 bytes)',
    }
  }
  if (size > MAX_FILE_SIZE) {
    return {
      code: 'FILE_TOO_LARGE',
      message: `File too large. Maximum size is 50MB, but got ${(size / 1024 / 1024).toFixed(2)}MB`,
    }
  }
  return null
}

export function getExtensionError(): UploadError {
  return {
    code: 'INVALID_FILE_TYPE',
    message: 'Invalid file type. Allowed types: .cda, .xml, .txt',
  }
}

export async function saveUploadedFile(
  buffer: Buffer,
  originalFilename: string
): Promise<string> {
  // Generate unique filename to prevent collisions
  const ext = originalFilename.substring(originalFilename.lastIndexOf('.'))
  const uniqueFilename = `${randomUUID()}${ext}`
  const filepath = join(UPLOADS_DIR, uniqueFilename)

  await fs.writeFile(filepath, buffer)
  return filepath
}

export async function fileExists(filepath: string): Promise<boolean> {
  try {
    await fs.access(filepath)
    return true
  } catch {
    return false
  }
}
