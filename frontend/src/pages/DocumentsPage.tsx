
import { useEffect, useMemo, useState } from 'react'

import {
  Files,
  FileText,
  Database,
  Search,
  RefreshCw,
  LoaderCircle,
  AlertCircle,
  CheckCircle2,
  X,
} from 'lucide-react'

import StatCard from '../components/ui/StatCard'

import DocumentUpload from '../components/documents/DocumentUpload'
import DocumentTable from '../components/documents/DocumentTable'
import DocumentDetails from '../components/documents/DocumentDetails'
import DeleteDocumentModal from '../components/documents/DeleteDocumentModal'

import {
  getDocuments,
  getApiError,
} from '../services/documentService'

import type {
  DocumentRecord,
} from '../types/document'

export default function DocumentsPage() {
  const [documents, setDocuments] =
    useState<DocumentRecord[]>([])

  const [loading, setLoading] = useState(true)

  const [error, setError] =
    useState<string | null>(null)

  const [successMessage, setSuccessMessage] =
    useState<string | null>(null)

  const [searchQuery, setSearchQuery] =
    useState('')

  const [refreshKey, setRefreshKey] =
    useState(0)

  const [selectedDocument, setSelectedDocument] =
    useState<DocumentRecord | null>(null)

  const [documentToDelete, setDocumentToDelete] =
    useState<DocumentRecord | null>(null)

  useEffect(() => {
    const controller = new AbortController()

    async function fetchDocuments() {
      setLoading(true)
      setError(null)

      try {
        const result = await getDocuments(
          controller.signal
        )

        if (!controller.signal.aborted) {
          setDocuments(result)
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

    void fetchDocuments()

    return () => controller.abort()
  }, [refreshKey])

  useEffect(() => {
    if (!successMessage) return

    const timeout = window.setTimeout(() => {
      setSuccessMessage(null)
    }, 5000)

    return () => window.clearTimeout(timeout)
  }, [successMessage])

  function refreshDocuments() {
    setRefreshKey((previous) => previous + 1)
  }

  const filteredDocuments = useMemo(() => {
    const query = searchQuery.trim().toLowerCase()

    return documents.filter((document) =>
      document.filename.toLowerCase().includes(query)
    )
  }, [documents, searchQuery])

  const statistics = useMemo(() => {
    return {
      totalDocuments: documents.length,

      totalPages: documents.reduce(
        (total, document) =>
          total + document.total_pages,
        0
      ),

      totalChunks: documents.reduce(
        (total, document) =>
          total + document.total_chunks,
        0
      ),
    }
  }, [documents])

  function handleUploadComplete() {
    refreshDocuments()
  }

  function handleDeleted() {
    const filename = documentToDelete?.filename

    setDocumentToDelete(null)

    setSuccessMessage(
      filename
        ? `${filename} was deleted successfully.`
        : 'Document deleted successfully.'
    )

    refreshDocuments()
  }

  return (
    <div className="space-y-7">

      {/* Page heading */}

      <div className="flex flex-wrap items-start justify-between gap-4">

        <div>

          <p className="mb-2 text-[11px] font-semibold tracking-widest text-primary">
            KNOWLEDGE BASE
          </p>

          <h1 className="text-3xl font-semibold tracking-tight text-heading">
            Documents
          </h1>

          <p className="mt-2 text-sm text-muted">
            Upload, organize and manage your technical
            document collection.
          </p>

        </div>

        <button
          onClick={refreshDocuments}
          disabled={loading}
          className="flex items-center gap-2 rounded-lg border border-line bg-white px-4 py-2.5 text-sm font-medium text-body shadow-sm hover:bg-slate-50 disabled:opacity-50"
        >

          <RefreshCw
            size={16}
            className={loading ? 'animate-spin' : ''}
          />

          Refresh

        </button>

      </div>

      {/* Success notification */}

      {successMessage && (
        <div
          role="status"
          className="flex items-center gap-3 rounded-xl border border-emerald-200 bg-emerald-50 p-4 text-sm text-success"
        >

          <CheckCircle2
            size={20}
            className="shrink-0"
          />

          <p className="flex-1 break-all">
            {successMessage}
          </p>

          <button
            onClick={() => setSuccessMessage(null)}
            aria-label="Dismiss notification"
          >
            <X size={17} />
          </button>

        </div>
      )}

      {/* Error notification */}

      {error && (
        <div
          role="alert"
          className="flex items-start gap-3 rounded-xl border border-red-200 bg-red-50 p-4 text-sm text-danger"
        >

          <AlertCircle
            size={20}
            className="shrink-0"
          />

          {error}

        </div>
      )}

      {/* Document statistics */}

      <section className="grid gap-4 sm:grid-cols-2 xl:grid-cols-3">

        <StatCard
          title="Total Documents"
          value={
            loading
              ? '...'
              : error
                ? '—'
                : statistics.totalDocuments
          }
          description="Documents in your knowledge base"
          icon={Files}
          variant="blue"
        />

        <StatCard
          title="Indexed Pages"
          value={
            loading
              ? '...'
              : error
                ? '—'
                : statistics.totalPages
          }
          description="Pages containing extracted text"
          icon={FileText}
          variant="green"
        />

        <StatCard
          title="Text Chunks"
          value={
            loading
              ? '...'
              : error
                ? '—'
                : statistics.totalChunks
          }
          description="Searchable document segments"
          icon={Database}
          variant="purple"
        />

      </section>

      {/* Upload section */}

      <DocumentUpload
        onUploadComplete={handleUploadComplete}
      />

      {/* Document library */}

      <section className="overflow-hidden rounded-xl border border-line bg-white shadow-sm">

        <div className="flex flex-wrap items-center justify-between gap-4 p-6">

          <div>

            <h2 className="text-lg font-semibold text-heading">
              Document library
            </h2>

            <p className="mt-1 text-xs text-muted">
              {loading
                ? 'Loading documents...'
                : error
                  ? 'Document list unavailable'
                  : `${documents.length} indexed documents`}
            </p>

          </div>

          <div className="relative w-full sm:w-72">

            <Search
              size={17}
              className="absolute left-3 top-1/2 -translate-y-1/2 text-muted"
            />

            <input
              type="search"
              aria-label="Search documents"
              value={searchQuery}
              onChange={(event) =>
                setSearchQuery(event.target.value)
              }
              placeholder="Search documents..."
              className="w-full rounded-lg border border-line bg-background py-2.5 pl-10 pr-4 text-sm text-heading outline-none transition-colors placeholder:text-muted focus:border-primary focus:ring-2 focus:ring-blue-100"
            />

          </div>

        </div>

        {loading ? (
          <div className="flex min-h-56 flex-col items-center justify-center">

            <LoaderCircle
              size={30}
              className="animate-spin text-primary"
            />

            <p className="mt-3 text-sm text-muted">
              Loading document library...
            </p>

          </div>
        ) : error ? (
          <div className="flex min-h-56 flex-col items-center justify-center p-6 text-center">

            <AlertCircle
              size={30}
              className="text-danger"
            />

            <p className="mt-3 text-sm text-muted">
              Unable to load your documents.
            </p>

            <button
              onClick={refreshDocuments}
              className="mt-4 rounded-lg border border-line px-4 py-2 text-sm font-medium text-primary hover:bg-blue-50"
            >
              Try again
            </button>

          </div>
        ) : (
          <DocumentTable
            documents={filteredDocuments}
            hasSearch={searchQuery.trim().length > 0}
            onView={setSelectedDocument}
            onDelete={setDocumentToDelete}
          />
        )}

        {!loading && !error && (
          <footer className="border-t border-line px-6 py-4 text-xs text-muted">
            Showing {filteredDocuments.length} of{' '}
            {documents.length} documents
          </footer>
        )}

      </section>

      {/* Document details panel */}

      {selectedDocument && (
        <DocumentDetails
          documentId={selectedDocument.document_id}
          onClose={() => setSelectedDocument(null)}
        />
      )}

      {/* Delete confirmation */}

      {documentToDelete && (
        <DeleteDocumentModal
          document={documentToDelete}
          onClose={() => setDocumentToDelete(null)}
          onDeleted={handleDeleted}
        />
      )}

    </div>
  )
}
