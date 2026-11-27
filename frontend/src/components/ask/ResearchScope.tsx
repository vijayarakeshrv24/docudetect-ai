
import {
  Files,
  FileText,
  Database,
  ShieldCheck,
  AlertCircle,
} from 'lucide-react'

import type {
  DocumentSelectionMode,
  ResearchScopeStats,
} from '../../types/ask'

interface ResearchScopeProps {
  mode: DocumentSelectionMode
  statistics: ResearchScopeStats
  isValid: boolean
  loading: boolean
  error: string | null
}

export default function ResearchScope({
  mode,
  statistics,
  isValid,
  loading,
  error,
}: ResearchScopeProps) {
  const metrics = [
    {
      label: 'Documents',
      value: statistics.totalDocuments,
      icon: Files,
      style: 'bg-blue-50 text-blue-600',
    },
    {
      label: 'Indexed pages',
      value: statistics.totalPages,
      icon: FileText,
      style: 'bg-emerald-50 text-emerald-600',
    },
    {
      label: 'Text chunks',
      value: statistics.totalChunks,
      icon: Database,
      style: 'bg-violet-50 text-violet-600',
    },
  ]

  return (
    <section className="rounded-xl border border-line bg-white p-5 shadow-sm">

      <div className="flex flex-wrap items-center justify-between gap-3">

        <div>

          <h2 className="text-sm font-semibold text-heading">
            Research scope
          </h2>

          <p className="mt-1 text-xs text-muted">
            Documents available for retrieval
          </p>

        </div>

        <span className="rounded-full border border-blue-100 bg-primary-light px-3 py-1.5 text-xs font-medium text-primary">

          {mode === 'all'
            ? 'All documents'
            : 'Custom selection'}

        </span>

      </div>

      {/* Scope metrics */}

      <div className="mt-5 grid grid-cols-1 gap-3 sm:grid-cols-3">

        {metrics.map((metric) => {
          const Icon = metric.icon

          return (
            <div
              key={metric.label}
              className="rounded-lg border border-line bg-background p-4"
            >

              <div
                className={`mb-3 inline-flex rounded-lg p-2 ${metric.style}`}
              >

                <Icon size={18} />

              </div>

              <p className="text-xs text-muted">
                {metric.label}
              </p>

              <p className="mt-2 text-2xl font-semibold text-heading">
                {loading
                  ? '...'
                  : error
                    ? '—'
                    : metric.value.toLocaleString()}
              </p>

            </div>
          )
        })}

      </div>

      {/* Selection status */}

      {!loading && !error && (
        <div
          className={`
            mt-4 flex items-start gap-2
            rounded-lg border p-3 text-xs
            ${
              isValid
                ? 'border-emerald-100 bg-emerald-50 text-success'
                : 'border-amber-200 bg-amber-50 text-warning'
            }
          `}
        >

          {isValid ? (
            <ShieldCheck
              size={18}
              className="shrink-0"
            />
          ) : (
            <AlertCircle
              size={18}
              className="shrink-0"
            />
          )}

          <p className="leading-relaxed">

            {isValid
              ? 'Research scope is ready. Retrieval will be restricted to the configured document scope.'
              : 'Select at least one available document before asking a question.'}

          </p>

        </div>
      )}

    </section>
  )
}
