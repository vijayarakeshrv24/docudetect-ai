
import { useMemo, useState, useEffect, useRef } from 'react'

import {
  ChevronDown,
  LibraryBig,
  FileText,
  Search,
  Globe,
  ListChecks,
  LoaderCircle,
  AlertCircle,
  RefreshCw,
  Files,
} from 'lucide-react'

import type {
  DocumentRecord,
} from '../../types/document'

import type {
  DocumentSelectionMode,
} from '../../types/ask'

interface DocumentSelectorProps {
  documents: DocumentRecord[]
  mode: DocumentSelectionMode
  selectedIds: string[]
  selectedCount: number
  loading: boolean
  error: string | null

  onModeChange: (
    mode: DocumentSelectionMode
  ) => void

  onToggle: (documentId: string) => void
  onSelectAll: () => void
  onClear: () => void
  onRefresh: () => void
}

export default function DocumentSelector({
  documents,
  mode,
  selectedIds,
  selectedCount,
  loading,
  error,
  onModeChange,
  onToggle,
  onSelectAll,
  onClear,
  onRefresh,
}: DocumentSelectorProps) {
  const [search, setSearch] = useState('')
  const [open, setOpen] = useState(false)
  const root = useRef<HTMLDivElement>(null)
  const trigger = useRef<HTMLButtonElement>(null)
  useEffect(() => {
    if (!open) return
    function outside(event: PointerEvent) {
      if (!root.current?.contains(event.target as Node)) setOpen(false)
    }
    function escape(event: KeyboardEvent) {
      if (event.key === 'Escape') { setOpen(false); trigger.current?.focus() }
    }
    document.addEventListener('pointerdown', outside)
    document.addEventListener('keydown', escape)
    return () => {
      document.removeEventListener('pointerdown', outside)
      document.removeEventListener('keydown', escape)
    }
  }, [open])

  const filteredDocuments = useMemo(() => {
    const query = search.trim().toLowerCase()

    return documents.filter(
      (document) =>
        document.filename
          .toLowerCase()
          .includes(query)
    )
  }, [documents, search])

  const disabled = loading || Boolean(error)

  return (
    <div ref={root} className="relative min-w-0">
      <button ref={trigger} type="button" aria-expanded={open} onClick={() => setOpen(v => !v)} className="flex max-w-full items-center gap-2 rounded-lg border border-line bg-white px-3 py-2 text-xs font-medium text-body hover:bg-slate-50">
        <LibraryBig size={16} className="shrink-0 text-primary" />
        {loading ? 'Loading documents…' : error ? 'Sources unavailable' : mode === 'all' ? `All documents (${selectedCount})` : `${selectedCount} selected`}
        <ChevronDown size={14} className="shrink-0" />
      </button>
      {open && <section aria-label="Research sources" className="absolute bottom-full left-0 z-40 mb-2 max-h-[min(65dvh,480px)] w-[min(340px,calc(100vw-72px))] overflow-y-auto rounded-xl border border-line bg-white shadow-xl">

      {/* Panel header */}

      <div className="border-b border-line p-3">

        <div className="flex items-center justify-between">

          <div className="flex items-center gap-3">

            <div className="rounded-lg bg-primary-light p-2.5">

              <LibraryBig
                size={21}
                className="text-primary"
              />

            </div>

            <div>

              <h2 className="text-sm font-semibold text-heading">
                Research sources
              </h2>

              <p className="mt-1 text-xs text-muted">
                Choose your knowledge scope
              </p>

            </div>

          </div>

          <button type="button"
            onClick={onRefresh}
            disabled={loading}
            aria-label="Refresh research sources"
            title="Refresh documents"
            className="rounded-lg p-2 text-muted hover:bg-slate-100 disabled:opacity-50"
          >

            <RefreshCw
              size={16}
              className={
                loading ? 'animate-spin' : ''
              }
            />

          </button>

        </div>

      </div>

      {/* Selection mode */}

      <div className="space-y-3 p-3">

        <p className="text-xs font-semibold text-muted">
          SEARCH MODE
        </p>

        <label
          className={`
            flex cursor-pointer items-start gap-3
            rounded-lg border p-3 transition-colors
            ${
              mode === 'all'
                ? 'border-blue-200 bg-primary-light'
                : 'border-line hover:bg-slate-50'
            }
          `}
        >

          <input
            type="radio"
            name="document-selection-mode"
            checked={mode === 'all'}
            onChange={() => onModeChange('all')}
            className="mt-1 accent-blue-600"
          />

          <Globe
            size={18}
            className="mt-0.5 shrink-0 text-primary"
          />

          <div>

            <p className="text-sm font-medium text-heading">
              All documents
            </p>

            <p className="mt-1 text-xs leading-relaxed text-muted">
              Search the entire knowledge base.
            </p>

          </div>

        </label>

        <label
          className={`
            flex cursor-pointer items-start gap-3
            rounded-lg border p-3 transition-colors
            ${
              mode === 'selected'
                ? 'border-blue-200 bg-primary-light'
                : 'border-line hover:bg-slate-50'
            }
          `}
        >

          <input
            type="radio"
            name="document-selection-mode"
            checked={mode === 'selected'}
            onChange={() =>
              onModeChange('selected')
            }
            className="mt-1 accent-blue-600"
          />

          <ListChecks
            size={18}
            className="mt-0.5 shrink-0 text-primary"
          />

          <div>

            <p className="text-sm font-medium text-heading">
              Selected documents
            </p>

            <p className="mt-1 text-xs leading-relaxed text-muted">
              Search only the documents you choose.
            </p>

          </div>

        </label>

      </div>

      {/* Document search */}

      <div className="border-t border-line p-3">

        <div className="relative">

          <Search
            size={16}
            className="absolute left-3 top-1/2 -translate-y-1/2 text-muted"
          />

          <input
            type="search"
            aria-label="Find research documents"
            value={search}
            onChange={(event) =>
              setSearch(event.target.value)
            }
            placeholder="Find documents..."
            className="w-full rounded-lg border border-line bg-background py-2.5 pl-9 pr-3 text-sm outline-none focus:border-primary focus:ring-2 focus:ring-blue-100"
          />

        </div>

        {mode === 'selected' && (
          <div className="mt-4 flex items-center justify-between">

            <button type="button"
              onClick={onSelectAll}
              disabled={
                disabled ||
                documents.length === 0
              }
              className="text-xs font-medium text-primary hover:underline disabled:opacity-50"
            >
              Select all
            </button>

            <button type="button"
              onClick={onClear}
              disabled={disabled}
              className="text-xs font-medium text-muted hover:text-danger disabled:opacity-50"
            >
              Clear selection
            </button>

          </div>
        )}

        {/* Loading state */}

        {loading && (
          <div className="flex flex-col items-center py-4">

            <LoaderCircle
              size={25}
              className="animate-spin text-primary"
            />

            <p className="mt-3 text-xs text-muted">
              Loading documents...
            </p>

          </div>
        )}

        {/* Error state */}

        {!loading && error && (
          <div className="mt-4 rounded-lg border border-red-200 bg-red-50 p-3">

            <div className="flex items-start gap-2 text-danger">

              <AlertCircle
                size={17}
                className="shrink-0"
              />

              <p className="text-xs">
                {error}
              </p>

            </div>

            <button type="button"
              onClick={onRefresh}
              className="mt-3 text-xs font-medium text-primary"
            >
              Try again
            </button>

          </div>
        )}

        {/* Empty state */}

        {!loading &&
          !error &&
          filteredDocuments.length === 0 && (
            <div className="flex flex-col items-center py-4 text-center">

              <Files
                size={28}
                className="text-muted"
              />

              <p className="mt-3 text-sm font-medium text-heading">
                {documents.length === 0
                  ? 'No documents available'
                  : 'No matching documents'}
              </p>

              <p className="mt-1 text-xs text-muted">
                {documents.length === 0
                  ? 'Upload a PDF to get started.'
                  : 'Try another filename.'}
              </p>

            </div>
          )}

        {/* Document list */}

        {!loading && !error && (
          <div className="mt-4 max-h-[200px] space-y-2 overflow-y-auto pr-1">

            {filteredDocuments.map(
              (document) => {
                const checked =
                  mode === 'all' ||
                  selectedIds.includes(
                    document.document_id
                  )

                return (
                  <label
                    key={document.document_id}
                    className={`
                      flex items-start gap-3
                      rounded-lg border p-3
                      transition-colors
                      ${
                        checked
                          ? 'border-blue-200 bg-blue-50/60'
                          : 'border-line hover:bg-slate-50'
                      }
                      ${
                        mode === 'all'
                          ? 'cursor-default'
                          : 'cursor-pointer'
                      }
                    `}
                  >

                    <input
                      type="checkbox"
                      checked={checked}
                      disabled={mode === 'all'}
                      onChange={() =>
                        onToggle(
                          document.document_id
                        )
                      }
                      className="mt-1 accent-blue-600"
                    />

                    <FileText
                      size={19}
                      className="mt-0.5 shrink-0 text-red-500"
                    />

                    <div className="min-w-0 flex-1">

                      <p className="break-all text-xs font-medium leading-relaxed text-heading">
                        {document.filename}
                      </p>

                      <p className="mt-1 text-[11px] text-muted">
                        {document.total_pages} pages
                        {' · '}
                        {document.total_chunks} chunks
                      </p>

                    </div>

                  </label>
                )
              }
            )}

          </div>
        )}

      </div>

      {/* Selection summary */}

      <footer className="border-t border-line bg-background p-4">

        <p className="text-xs font-medium text-primary">
          {loading || error
            ? 'Research sources unavailable'
            : `${selectedCount} of ${documents.length} documents selected`}
        </p>

        <p className="mt-1 text-[11px] leading-relaxed text-muted">
          {mode === 'all'
            ? 'All available documents will be searched.'
            : 'Retrieval will be restricted to your selection.'}
        </p>

      </footer>

      <div className="sticky bottom-0 border-t border-line bg-white p-3 text-right"><button type="button" onClick={() => { setOpen(false); trigger.current?.focus() }} className="rounded-lg bg-primary px-4 py-2 text-xs text-white">Done</button></div>
    </section>}
    </div>
  )
}
