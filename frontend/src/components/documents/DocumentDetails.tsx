
import { useEffect, useState } from 'react'

import {
  X,
  FileText,
  LoaderCircle,
  AlertCircle,
  CheckCircle2,
} from 'lucide-react'

import {
  getDocumentDetails,
  getApiError,
} from '../../services/documentService'

import type {
  DocumentDetails as DocumentDetailsType,
} from '../../types/document'

interface DocumentDetailsProps {
  documentId: string
  onClose: () => void
}

export default function DocumentDetails({
  documentId,
  onClose,
}: DocumentDetailsProps) {
  const [details, setDetails] =
    useState<DocumentDetailsType | null>(null)

  const [loading, setLoading] = useState(true)

  const [error, setError] =
    useState<string | null>(null)

  useEffect(() => {
    const controller = new AbortController()

    async function fetchDetails() {
      setLoading(true)
      setError(null)
      setDetails(null)

      try {
        const result = await getDocumentDetails(
          documentId,
          controller.signal
        )

        if (!controller.signal.aborted) {
          setDetails(result)
        }
      } catch (error) {
        if (!controller.signal.aborted) {
          setError(getApiError(error))
        }
      } finally {
        if (!controller.signal.aborted) {
          setLoading(false)
        }
      }
    }

    void fetchDetails()

    return () => controller.abort()
  }, [documentId])

  useEffect(() => {
    function handleKeyDown(event: KeyboardEvent) {
      if (event.key === 'Escape') {
        onClose()
      }
    }

    window.addEventListener('keydown', handleKeyDown)

    return () =>
      window.removeEventListener(
        'keydown',
        handleKeyDown
      )
  }, [onClose])

  return (
    <div className="fixed inset-0 z-[60]">

      <button
        aria-label="Close document details"
        onClick={onClose}
        className="absolute inset-0 bg-slate-900/30 backdrop-blur-sm"
      />

      <aside
        role="dialog"
        aria-modal="true"
        aria-labelledby="document-details-title"
        className="absolute inset-y-0 right-0 flex w-full max-w-lg flex-col bg-white shadow-2xl"
      >

        <header className="flex items-center justify-between border-b border-line p-6">

          <div>

            <h2
              id="document-details-title"
              className="text-lg font-semibold text-heading"
            >
              Document details
            </h2>

            <p className="mt-1 text-xs text-muted">
              Indexed document metadata
            </p>

          </div>

          <button
            autoFocus
            onClick={onClose}
            aria-label="Close details panel"
            className="rounded-lg p-2 text-muted hover:bg-slate-100"
          >
            <X size={22} />
          </button>

        </header>

        <div className="flex-1 overflow-y-auto p-6">

          {loading && (
            <div className="flex flex-col items-center justify-center py-20">

              <LoaderCircle
                size={30}
                className="animate-spin text-primary"
              />

              <p className="mt-3 text-sm text-muted">
                Loading document details...
              </p>

            </div>
          )}

          {error && (
            <div
              role="alert"
              className="flex items-start gap-2 rounded-lg border border-red-200 bg-red-50 p-4 text-sm text-danger"
            >

              <AlertCircle
                size={20}
                className="shrink-0"
              />

              {error}

            </div>
          )}

          {!loading && details && (
            <div className="space-y-7">

              <div className="flex items-start gap-4">

                <div className="shrink-0 rounded-xl bg-red-50 p-4">

                  <FileText
                    size={30}
                    className="text-red-500"
                  />

                </div>

                <div className="min-w-0">

                  <h3 className="break-all font-semibold text-heading">
                    {details.filename}
                  </h3>

                  <p className="mt-2 flex items-center gap-1.5 text-xs font-medium text-success">

                    <CheckCircle2 size={15} />

                    Successfully indexed

                  </p>

                </div>

              </div>

              <div className="grid grid-cols-3 gap-3">

                {[
                  {
                    label: 'Pages',
                    value: details.total_pages,
                  },
                  {
                    label: 'Chunks',
                    value: details.total_chunks,
                  },
                  {
                    label: 'Vectors',
                    value:
                      details.total_vectors ?? '—',
                  },
                ].map((item) => (
                  <div
                    key={item.label}
                    className="rounded-lg border border-line bg-background p-4"
                  >

                    <p className="text-xs text-muted">
                      {item.label}
                    </p>

                    <p className="mt-2 text-2xl font-semibold text-heading">
                      {item.value}
                    </p>

                  </div>
                ))}

              </div>

              <section>

                <h3 className="text-sm font-semibold text-heading">
                  Indexed page numbers
                </h3>

                <p className="mt-1 text-xs text-muted">
                  Pages containing indexed text content
                </p>

                <div className="mt-4 flex flex-wrap gap-2">

                  {details.page_numbers.map((page) => (
                    <span
                      key={page}
                      className="flex h-8 min-w-8 items-center justify-center rounded-md border border-blue-100 bg-primary-light px-2 text-xs font-medium text-primary"
                    >
                      {page}
                    </span>
                  ))}

                </div>

              </section>

              <section className="rounded-lg border border-line bg-background p-4">

                <p className="text-xs text-muted">
                  Document identifier
                </p>

                <p className="mt-2 break-all font-mono text-xs text-body">
                  {details.document_id}
                </p>

              </section>

              <section className="rounded-lg border border-blue-100 bg-blue-50 p-4">

                <p className="text-sm font-medium text-primary">
                  Available for AI research
                </p>

                <p className="mt-2 text-xs leading-relaxed text-body">
                  Indexed text from this document can be
                  retrieved during question answering.
                </p>

              </section>

            </div>
          )}

        </div>

        <footer className="border-t border-line p-5">

          <button
            onClick={onClose}
            className="w-full rounded-lg border border-line py-2.5 text-sm font-medium text-body hover:bg-slate-50"
          >
            Close
          </button>

        </footer>

      </aside>

    </div>
  )
}
