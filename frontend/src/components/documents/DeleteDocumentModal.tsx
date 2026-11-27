
import { useEffect, useState } from 'react'

import {
  Trash2,
  LoaderCircle,
  AlertCircle,
} from 'lucide-react'

import {
  deleteDocument,
  getApiError,
} from '../../services/documentService'

import type {
  DocumentRecord,
} from '../../types/document'

interface DeleteDocumentModalProps {
  document: DocumentRecord
  onClose: () => void
  onDeleted: () => void
}

export default function DeleteDocumentModal({
  document,
  onClose,
  onDeleted,
}: DeleteDocumentModalProps) {
  const [deleting, setDeleting] = useState(false)

  const [error, setError] =
    useState<string | null>(null)

  useEffect(() => {
    function handleKeyDown(event: KeyboardEvent) {
      if (event.key === 'Escape' && !deleting) {
        onClose()
      }
    }

    window.addEventListener('keydown', handleKeyDown)

    return () =>
      window.removeEventListener(
        'keydown',
        handleKeyDown
      )
  }, [deleting, onClose])

  async function handleDelete() {
    if (deleting) return

    setDeleting(true)
    setError(null)

    try {
      await deleteDocument(document.document_id)
    } catch (error) {
      setError(getApiError(error))
      setDeleting(false)
      return
    }

    setDeleting(false)
    onDeleted()
  }

  return (
    <div className="fixed inset-0 z-[70] flex items-center justify-center p-4">

      <button
        aria-label="Cancel deletion"
        disabled={deleting}
        onClick={onClose}
        className="absolute inset-0 bg-slate-900/30 backdrop-blur-sm"
      />

      <section
        role="alertdialog"
        aria-modal="true"
        aria-labelledby="delete-document-title"
        className="relative w-full max-w-md rounded-2xl border border-line bg-white p-6 shadow-xl"
      >

        <div className="mb-5 inline-flex rounded-full bg-red-50 p-3">

          <Trash2
            size={26}
            className="text-danger"
          />

        </div>

        <h2
          id="delete-document-title"
          className="text-xl font-semibold text-heading"
        >
          Delete document?
        </h2>

        <p className="mt-3 text-sm leading-relaxed text-muted">
          Are you sure you want to remove this document
          from your knowledge base?
        </p>

        <div className="mt-4 rounded-lg border border-line bg-background p-4">

          <p className="break-all text-sm font-medium text-heading">
            {document.filename}
          </p>

          <p className="mt-2 text-xs text-muted">
            {document.total_pages} indexed pages ·{' '}
            {document.total_chunks} chunks
          </p>

        </div>

        <p className="mt-4 text-sm leading-relaxed text-muted">
          All associated text chunks and vector embeddings
          will be permanently removed from ChromaDB.
          This action cannot be undone.
        </p>

        {error && (
          <div
            role="alert"
            className="mt-4 flex items-start gap-2 rounded-lg bg-red-50 p-3 text-sm text-danger"
          >

            <AlertCircle
              size={18}
              className="shrink-0"
            />

            {error}

          </div>
        )}

        <div className="mt-6 flex justify-end gap-3">

          <button
            autoFocus
            onClick={onClose}
            disabled={deleting}
            className="rounded-lg border border-line px-4 py-2.5 text-sm font-medium text-body hover:bg-slate-50 disabled:opacity-50"
          >
            Cancel
          </button>

          <button
            onClick={() => void handleDelete()}
            disabled={deleting}
            className="flex items-center gap-2 rounded-lg bg-danger px-4 py-2.5 text-sm font-medium text-white hover:bg-red-700 disabled:opacity-50"
          >

            {deleting && (
              <LoaderCircle
                size={16}
                className="animate-spin"
              />
            )}

            {deleting
              ? 'Deleting...'
              : 'Delete document'}

          </button>

        </div>

      </section>

    </div>
  )
}
