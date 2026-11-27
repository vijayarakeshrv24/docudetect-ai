
import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'

import {
  Files,
  FileText,
  Database,
  Layers,
  Sparkles,
  ArrowRight,
  Upload,
  Search,
  BrainCircuit,
  ShieldCheck,
  RefreshCw,
  AlertCircle,
  Cpu,
} from 'lucide-react'

import StatCard from '../components/ui/StatCard'
import api from '../services/api'

import type {
  KnowledgeBaseStats,
  KnowledgeBaseStatsResponse,
} from '../types'

const pipeline = [
  {
    title: 'Document Ingestion',
    description:
      'Extract PDF content, create text chunks and generate vector embeddings.',
    icon: Upload,
    style: 'bg-blue-50 text-blue-600',
  },
  {
    title: 'Hybrid Retrieval',
    description:
      'Combine semantic search, BM25 ranking and cross-encoder reranking.',
    icon: Search,
    style: 'bg-violet-50 text-violet-600',
  },
  {
    title: 'Answer Generation',
    description:
      'Generate context-aware answers using retrieved document evidence.',
    icon: BrainCircuit,
    style: 'bg-orange-50 text-orange-600',
  },
  {
    title: 'Grounding Verification',
    description:
      'Validate citations and evaluate individual claims against evidence.',
    icon: ShieldCheck,
    style: 'bg-emerald-50 text-emerald-600',
  },
]

export default function DashboardPage() {
  const [stats, setStats] =
    useState<KnowledgeBaseStats | null>(null)

  const [loading, setLoading] = useState(true)

  const [error, setError] =
    useState<string | null>(null)

  const [refreshKey, setRefreshKey] = useState(0)

  const [lastUpdated, setLastUpdated] =
    useState<Date | null>(null)

  useEffect(() => {
    const controller = new AbortController()

    async function fetchStats() {
      setLoading(true)
      setError(null)

      try {
        const response =
          await api.get<KnowledgeBaseStatsResponse>(
            '/api/documents/stats',
            {
              signal: controller.signal,
              timeout: 15000,
            }
          )

        if (!controller.signal.aborted) {
          setStats(response.data.stats)
          setLastUpdated(new Date())
        }
      } catch {
        if (!controller.signal.aborted) {
          setStats(null)

          setError(
            'Unable to load knowledge base statistics. Make sure the backend is running.'
          )
        }
      } finally {
        if (!controller.signal.aborted) {
          setLoading(false)
        }
      }
    }

    void fetchStats()

    return () => controller.abort()
  }, [refreshKey])

  return (
    <div className="space-y-8">

      {/* Page heading */}

      <div className="flex flex-wrap items-start justify-between gap-4">

        <div>

          <p className="mb-2 text-[11px] font-semibold tracking-[0.15em] text-primary">
            KNOWLEDGE INTELLIGENCE
          </p>

          <h1 className="text-3xl font-semibold tracking-tight text-heading">
            Research workspace
          </h1>

          <p className="mt-2 text-sm leading-relaxed text-muted">
            Transform technical documentation into
            reliable, evidence-backed insights.
          </p>

        </div>

        <div className="flex flex-col items-end gap-2">

          <button
            onClick={() =>
              setRefreshKey((value) => value + 1)
            }
            disabled={loading}
            className="flex items-center gap-2 rounded-lg border border-line bg-white px-4 py-2.5 text-sm font-medium text-body shadow-sm transition-colors hover:bg-slate-50 disabled:opacity-50"
          >
            <RefreshCw
              size={16}
              className={loading ? 'animate-spin' : ''}
            />

            Refresh
          </button>

          {lastUpdated && !error && (
            <span className="text-[11px] text-muted">
              Updated at {lastUpdated.toLocaleTimeString()}
            </span>
          )}

        </div>

      </div>

      {/* Error message */}

      {error && (
        <div
          role="alert"
          className="flex items-center gap-3 rounded-xl border border-red-200 bg-red-50 p-4 text-sm text-danger"
        >
          <AlertCircle size={20} className="shrink-0" />
          {error}
        </div>
      )}

      {/* Statistics cards */}

      <section className="grid grid-cols-1 gap-4 sm:grid-cols-2 xl:grid-cols-4">

        <StatCard
          title="Documents"
          value={
            loading
              ? '...'
              : stats?.total_documents ?? '—'
          }
          description="Indexed technical documents"
          icon={Files}
          variant="blue"
        />

        <StatCard
          title="Indexed Pages"
          value={
            loading
              ? '...'
              : stats?.total_pages ?? '—'
          }
          description="Pages with extracted content"
          icon={FileText}
          variant="green"
        />

        <StatCard
          title="Vector Embeddings"
          value={
            loading
              ? '...'
              : stats?.total_vectors ?? '—'
          }
          description="Stored knowledge vectors"
          icon={Database}
          variant="purple"
        />

        <StatCard
          title="Embedding Dimensions"
          value={
            loading
              ? '...'
              : stats?.embedding_dimensions ?? '—'
          }
          description="Semantic vector dimensions"
          icon={Layers}
          variant="orange"
        />

      </section>

      {/* Research banner */}

      <section className="relative overflow-hidden rounded-2xl border border-blue-100 bg-primary-light p-6 md:p-8">

        <div className="relative z-10 max-w-2xl">

          <div className="mb-5 inline-flex rounded-xl border border-blue-100 bg-white p-3 text-primary shadow-sm">
            <Sparkles size={26} />
          </div>

          <h2 className="text-2xl font-semibold tracking-tight text-heading">
            Start your research
          </h2>

          <p className="mt-3 max-w-lg text-sm leading-7 text-body">
            Upload technical documents, ask intelligent
            questions, compare information across
            multiple sources and explore answers
            supported by precise citations.
          </p>

          <div className="mt-6 flex flex-wrap gap-3">

            <Link
              to="/ask"
              className="inline-flex items-center gap-2 rounded-lg bg-primary px-5 py-3 text-sm font-medium text-white shadow-sm transition-colors hover:bg-primary-hover"
            >
              Ask AI
              <ArrowRight size={16} />
            </Link>

            <Link
              to="/documents"
              className="inline-flex items-center gap-2 rounded-lg border border-blue-200 bg-white px-5 py-3 text-sm font-medium text-body transition-colors hover:bg-blue-50"
            >
              <Upload size={17} />
              Upload Documents
            </Link>

          </div>

        </div>

        <BrainCircuit
          size={240}
          strokeWidth={1}
          aria-hidden="true"
          className="absolute -bottom-12 -right-8 hidden rotate-12 text-blue-200/60 md:block"
        />

      </section>

      {/* Intelligence pipeline */}

      <section>

        <h2 className="text-xl font-semibold text-heading">
          Intelligence pipeline
        </h2>

        <p className="mt-1.5 text-sm text-muted">
          How DocuDetect transforms documents into answers.
        </p>

        <div className="mt-5 grid grid-cols-1 gap-4 sm:grid-cols-2 xl:grid-cols-4">

          {pipeline.map((stage, index) => {
            const Icon = stage.icon

            return (
              <div
                key={stage.title}
                className="rounded-xl border border-line bg-white p-5 shadow-sm"
              >

                <div className="mb-5 flex items-center justify-between">

                  <div className={`rounded-xl p-3 ${stage.style}`}>
                    <Icon size={23} strokeWidth={1.8} />
                  </div>

                  <span className="text-[11px] font-semibold tracking-wider text-muted">
                    STEP 0{index + 1}
                  </span>

                </div>

                <h3 className="text-sm font-semibold text-heading">
                  {stage.title}
                </h3>

                <p className="mt-2 text-sm leading-relaxed text-muted">
                  {stage.description}
                </p>

              </div>
            )
          })}

        </div>

      </section>

      {/* System configuration */}

      <section className="rounded-xl border border-line bg-white p-6 shadow-sm">

        <div className="mb-6 flex items-center gap-3">

          <div className="rounded-lg bg-slate-100 p-2.5">
            <Cpu size={20} className="text-body" />
          </div>

          <div>

            <h2 className="font-semibold text-heading">
              System configuration
            </h2>

            <p className="mt-0.5 text-xs text-muted">
              Technologies powering the research engine
            </p>

          </div>

        </div>

        <div className="grid gap-5 sm:grid-cols-2 xl:grid-cols-4">

          {[
            {
              label: 'Embedding model',
              value:
                stats?.embedding_model ?? 'Unavailable',
            },
            {
              label: 'Vector database',
  value: stats?.vector_database ?? 'Unavailable',
            },
            {
              label: 'Configured generation model',
              value: 'GPT OSS 120B',
            },
            {
              label: 'Retrieval strategy',
              value: 'Hybrid + Reranking',
            },
          ].map((item) => (
            <div
              key={item.label}
              className="rounded-lg border border-line bg-background p-4"
            >

              <p className="text-xs text-muted">
                {item.label}
              </p>

              <p className="mt-2 break-words text-sm font-medium text-heading">
                {item.value}
              </p>

            </div>
          ))}

        </div>

      </section>

      {/* Footer */}

      <footer className="border-t border-line py-4 text-center text-xs text-muted">
        DocuDetect AI · Evidence-driven document intelligence
      </footer>

    </div>
  )
}
