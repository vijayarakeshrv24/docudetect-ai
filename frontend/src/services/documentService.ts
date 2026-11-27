
import axios from 'axios'
import api from './api'

import type {
  DocumentRecord,
  DocumentDetails,
  DocumentListResponse,
  DocumentUploadResponse,
  DocumentDeleteResponse,
} from '../types/document'

export async function getDocuments(
  signal?: AbortSignal
): Promise<DocumentRecord[]> {
  const response =
    await api.get<DocumentListResponse>(
      '/api/documents/',
      { signal }
    )

  if (!Array.isArray(response.data.documents)) {
    throw new Error(
      'Unexpected document list response from the backend.'
    )
  }

  return response.data.documents
}

export async function uploadDocument(
  file: File,
  onProgress?: (progress: number) => void
): Promise<DocumentUploadResponse> {
  const formData = new FormData()

  formData.append('file', file)

  const response =
    await api.post<DocumentUploadResponse>(
      '/api/documents/upload',
      formData,
      {
        onUploadProgress: (event) => {
          if (event.total && event.total > 0) {
            const progress = Math.round(
              (event.loaded / event.total) * 100
            )

            onProgress?.(Math.min(progress, 100))
          }
        },
      }
    )

  return response.data
}

export async function getDocumentDetails(
  documentId: string,
  signal?: AbortSignal
): Promise<DocumentDetails> {
  const response = await api.get<
    DocumentDetails |
    { document: DocumentDetails }
  >(
    `/api/documents/${encodeURIComponent(documentId)}`,
    { signal }
  )

  const data = response.data

  const details =
    'document' in data ? data.document : data

  if (
    typeof details.filename !== 'string' ||
    !Array.isArray(details.page_numbers)
  ) {
    throw new Error(
      'Unexpected document details response.'
    )
  }

  return details
}

export async function deleteDocument(
  documentId: string
): Promise<DocumentDeleteResponse> {
  const response =
    await api.delete<DocumentDeleteResponse>(
      `/api/documents/${encodeURIComponent(documentId)}`
    )

  return response.data
}

export function getApiError(error: unknown): string {
  if (axios.isAxiosError(error)) {
    const detail = error.response?.data?.detail

    if (typeof detail === 'string') {
      return detail
    }

    if (error.code === 'ECONNABORTED') {
      return 'The request timed out. Refresh the document library before retrying.'
    }

    if (!error.response) {
      return 'Unable to connect to the backend.'
    }

    return `Request failed with status ${error.response.status}.`
  }

  if (error instanceof Error) {
    return error.message
  }

  return 'An unexpected error occurred.'
}
