
export interface DocumentRecord {
  document_id: string
  filename: string
  total_pages: number
  total_chunks: number
  total_vectors?: number
}

export interface DocumentDetails extends DocumentRecord {
  page_numbers: number[]
}

export interface DocumentListResponse {
  message?: string
  total_documents: number
  documents: DocumentRecord[]
}

export interface DocumentUploadResponse {
  message: string
  document_id: string
  filename: string
  total_pages: number
  total_chunks: number
  stored_vectors: number
}

export interface DocumentDeleteResponse {
  message: string
  document_id: string
  deleted_chunks?: number
  deleted_vectors?: number
}

export type UploadStatus =
  | 'pending'
  | 'uploading'
  | 'processing'
  | 'success'
  | 'error'

export interface UploadItem {
  id: string
  file: File
  progress: number
  status: UploadStatus
  error?: string
}
