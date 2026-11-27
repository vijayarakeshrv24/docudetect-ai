
import {
  useEffect,
  useRef,
  useState,
} from 'react'

import {
  X,
  FileText,
  FileSearch,
  Copy,
  Check,
  AlertCircle,
  ChevronLeft,
  ChevronRight,
} from 'lucide-react'

import type {
  CitationSource,
} from '../../types/ask'

interface EvidencePanelProps {
  source: CitationSource

  sources: CitationSource[]

  mode: 'mock' | 'live'

  onClose: () => void

  onSelectSource: (
    sourceId: number
  ) => void
}

export default function EvidencePanel({
  source,
  sources,
  mode,
  onClose,
  onSelectSource,
}: EvidencePanelProps) {
  const [copyStatus, setCopyStatus] =
    useState('')

  const panelRef =
    useRef<HTMLElement>(null)

  const closeRef =
    useRef<HTMLButtonElement>(null)

  const currentIndex =
    sources.findIndex(
      (item) =>
        item.source_id === source.source_id
    )

  const previousSource =
    sources[currentIndex - 1]

  const nextSource =
    sources[currentIndex + 1]

  // Keyboard navigation and focus management.

  useEffect(() => {
    const previousFocus =
      document.activeElement as HTMLElement | null

    closeRef.current?.focus()

    function handleKeyDown(
      event: KeyboardEvent
    ) {
      if (event.key === 'Escape') {
        onClose()
        return
      }

      if (event.key !== 'Tab') return

      const focusableElements =
        panelRef.current?.querySelectorAll<HTMLElement>(
          'button:not([disabled]), a[href], input:not([disabled]), [tabindex="0"]'
        )

      if (!focusableElements?.length) {
        return
      }

      const first = focusableElements[0]

      const last =
        focusableElements[
          focusableElements.length - 1
        ]

      if (
        event.shiftKey &&
        document.activeElement === first
      ) {
        event.preventDefault()
        last.focus()
      } else if (
        !event.shiftKey &&
        document.activeElement === last
      ) {
        event.preventDefault()
        first.focus()
      }
    }

    const previousOverflow =
      document.body.style.overflow

    document.body.style.overflow = 'hidden'

    window.addEventListener(
      'keydown',
      handleKeyDown
    )

    return () => {
      document.body.style.overflow =
        previousOverflow

      window.removeEventListener(
        'keydown',
        handleKeyDown
      )

      previousFocus?.focus()
    }
  }, [onClose])

  useEffect(() => {
    if (!copyStatus) return

    const timeout = window.setTimeout(
      () => setCopyStatus(''),
      2000
    )

    return () =>
      window.clearTimeout(timeout)
  }, [copyStatus])

  async function copyText(
    text: string,
    label: string
  ) {
    try {
      await navigator.clipboard.writeText(
        text
      )

      setCopyStatus(`${label} copied`)

    } catch {
      setCopyStatus('Copy failed')
    }
  }

  const reference = [
    `[Source ${source.source_id}]`,
    source.filename,
    `Page ${source.page_number}`,
    `Chunk ${source.chunk_id}`,
  ].join(' — ')

  return (
    <div className="fixed inset-0 z-[80]">

      {/* Backdrop */}

      <div
        aria-hidden="true"
        onClick={onClose}
        className="absolute inset-0 bg-slate-900/30 backdrop-blur-sm"
      />

      {/* Evidence drawer */}

      <aside
        ref={panelRef}
        role="dialog"
        aria-modal="true"
        aria-labelledby="evidence-panel-title"
        className="absolute inset-y-0 right-0 flex w-full max-w-xl flex-col bg-white shadow-2xl"
      >

        {/* Header */}

        <header className="flex items-center justify-between border-b border-line p-6">

          <div className="flex items-center gap-3">

            <div className="rounded-xl bg-primary-light p-3">

              <FileSearch
                size={23}
                className="text-primary"
              />

            </div>

            <div>

              <h2
                id="evidence-panel-title"
                className="text-lg font-semibold text-heading"
              >
                Evidence inspector
              </h2>

              <p className="mt-1 text-xs text-muted">
                Inspect supporting source information
              </p>

            </div>

          </div>

          <button
            ref={closeRef}
            type="button"
            onClick={onClose}
            aria-label="Close evidence inspector"
            className="rounded-lg p-2 text-muted hover:bg-slate-100"
          >
            <X size={22} />
          </button>

        </header>

        <div className="flex-1 space-y-6 overflow-y-auto p-6">

          {/* Demo warning */}

          {mode === 'mock' && (
            <div className="flex items-start gap-2 rounded-lg border border-amber-200 bg-amber-50 p-3 text-xs text-amber-800">

              <AlertCircle
                size={17}
                className="shrink-0"
              />

              <p>
                Synthetic demo source.
                This content was not extracted
                from your uploaded documents.
              </p>

            </div>
          )}

          {/* Document information */}

          <section className="rounded-xl border border-line bg-background p-4">

            <div className="flex items-start gap-3">

              <div className="shrink-0 rounded-lg bg-red-50 p-3">

                <FileText
                  size={26}
                  className="text-red-500"
                />

              </div>

              <div className="min-w-0">

                <p className="text-xs font-semibold text-primary">
                  SOURCE {source.source_id}
                </p>

                <h3 className="mt-2 break-all text-sm font-semibold text-heading">
                  {source.filename}
                </h3>

                <p className="mt-2 text-xs text-muted">
                  Document source reference
                </p>

              </div>

            </div>

          </section>

          {/* Metadata */}

          <section className="grid grid-cols-2 gap-3">

            <div className="rounded-xl border border-line p-4">

              <p className="text-xs text-muted">
                Page number
              </p>

              <p className="mt-2 text-2xl font-semibold text-heading">
                {source.page_number}
              </p>

            </div>

            <div className="rounded-xl border border-line p-4">

              <p className="text-xs text-muted">
                Chunk ID
              </p>

              <p className="mt-2 text-2xl font-semibold text-heading">
                {source.chunk_id}
              </p>

            </div>

          </section>

          {/* Evidence content */}

          <section>

            <div className="mb-3 flex items-center justify-between gap-3">

              <h3 className="text-sm font-semibold text-heading">
                Evidence excerpt
              </h3>

              {source.evidence && (
                <button
                  type="button"
                  onClick={() =>
                    void copyText(
                      source.evidence!,
                      'Evidence'
                    )
                  }
                  className="flex items-center gap-1.5 rounded-lg border border-line px-3 py-2 text-xs text-muted hover:bg-slate-50 hover:text-primary"
                >

                  <Copy size={14} />

                  Copy evidence

                </button>
              )}

            </div>

            {source.evidence?.trim() ? (
              <div className="whitespace-pre-wrap break-words rounded-xl border border-blue-100 bg-blue-50/50 p-5 text-sm leading-relaxed text-body">
                {source.evidence}
              </div>
            ) : (
              <div className="flex items-start gap-3 rounded-xl border border-line bg-background p-4">

                <AlertCircle
                  size={20}
                  className="shrink-0 text-muted"
                />

                <div>

                  <p className="text-sm font-medium text-heading">
                    Evidence text unavailable
                  </p>

                  <p className="mt-2 text-xs leading-relaxed text-muted">
                    This source contains citation
                    metadata only. The original
                    text excerpt has not been
                    provided by the answer service.
                  </p>

                </div>

              </div>
            )}

          </section>

          {/* Document identifier */}

          <section className="rounded-lg border border-line bg-background p-4">

            <p className="text-xs text-muted">
              Document identifier
            </p>

            <p className="mt-2 break-all font-mono text-xs text-body">
              {source.document_id}
            </p>

          </section>

          {/* Reference */}

          <section>

            <h3 className="text-sm font-semibold text-heading">
              Source reference
            </h3>

            <div className="mt-3 rounded-lg border border-line bg-background p-3">

              <p className="break-words text-xs leading-relaxed text-body">
                {reference}
              </p>

            </div>

            <button
              type="button"
              onClick={() =>
                void copyText(
                  reference,
                  'Reference'
                )
              }
              className="mt-3 flex items-center gap-2 rounded-lg border border-line px-3 py-2 text-xs font-medium text-body hover:bg-slate-50"
            >

              <Copy size={15} />

              Copy reference

            </button>

          </section>

          <p className="text-xs leading-relaxed text-muted">
            A citation identifies a source.
            It does not independently guarantee
            that the source supports every claim.
          </p>

          {copyStatus && (
            <div
              role="status"
              className="flex items-center gap-2 rounded-lg bg-background p-3 text-xs text-body"
            >

              {copyStatus === 'Copy failed'
                ? <AlertCircle size={16} />
                : <Check size={16} />}

              {copyStatus}

            </div>
          )}

        </div>

        {/* Source navigation */}

        <footer className="flex items-center justify-between gap-3 border-t border-line p-5">

          <button
            type="button"
            disabled={!previousSource}
            onClick={() => {
              if (previousSource) {
                setCopyStatus('')

                onSelectSource(
                  previousSource.source_id
                )
              }
            }}
            className="flex items-center gap-1 rounded-lg border border-line px-3 py-2 text-xs font-medium text-body hover:bg-slate-50 disabled:opacity-40"
          >

            <ChevronLeft size={16} />

            Previous

          </button>

          <span className="text-xs text-muted">
            {currentIndex + 1} of {sources.length}
          </span>

          <button
            type="button"
            disabled={!nextSource}
            onClick={() => {
              if (nextSource) {
                setCopyStatus('')

                onSelectSource(
                  nextSource.source_id
                )
              }
            }}
            className="flex items-center gap-1 rounded-lg border border-line px-3 py-2 text-xs font-medium text-body hover:bg-slate-50 disabled:opacity-40"
          >

            Next

            <ChevronRight size={16} />

          </button>

        </footer>

      </aside>

    </div>
  )
}
