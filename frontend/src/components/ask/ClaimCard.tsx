
import {
  useState,
} from 'react'

import {
  CheckCircle2,
  AlertCircle,
  XCircle,
  GitCompareArrows,
  Link2Off,
  ChevronDown,
  ChevronUp,
  BrainCircuit,
} from 'lucide-react'

import type {
  ClaimDetail,
  EvidenceEvaluation,
  ClaimStatus,
} from '../../types/grounding'

import type {
  CitationSource,
} from '../../types/ask'

interface ClaimCardProps {
  claim: ClaimDetail

  index: number

  sources: CitationSource[]

  onCitationClick: (
    sourceId: number
  ) => void
}

const statusConfig = {
  supported: {
    label: 'Supported',

    icon: CheckCircle2,

    style:
      'bg-emerald-50 text-emerald-700 border-emerald-100',
  },

  insufficient_evidence: {
    label: 'Insufficient evidence',

    icon: AlertCircle,

    style:
      'bg-amber-50 text-amber-700 border-amber-100',
  },

  contradicted: {
    label: 'Contradicted',

    icon: XCircle,

    style:
      'bg-red-50 text-red-700 border-red-100',
  },

  conflicting: {
    label: 'Conflicting evidence',

    icon: GitCompareArrows,

    style:
      'bg-violet-50 text-violet-700 border-violet-100',
  },

  uncited: {
    label: 'Uncited',

    icon: Link2Off,

    style:
      'bg-slate-100 text-slate-600 border-slate-200',
  },
}

function ProbabilityBar({
  label,
  value,
  color,
}: {
  label: string

  value?: number | null

  color: string
}) {
  const available =
    typeof value === 'number' &&
    Number.isFinite(value) &&
    value >= 0 &&
    value <= 1

  const percentage =
    available ? value * 100 : 0

  return (
    <div className="space-y-2">

      <div className="flex items-center justify-between gap-2 text-xs">

        <span className="text-muted">
          {label}
        </span>

        <span className="font-medium text-heading">
          {available
            ? `${percentage.toFixed(1)}%`
            : 'N/A'}
        </span>

      </div>

      <div className="h-1.5 overflow-hidden rounded-full bg-slate-200">

        <div
          className={`h-full rounded-full ${color}`}
          style={{
            width: `${percentage}%`,
          }}
        />

      </div>

    </div>
  )
}

export default function ClaimCard({
  claim,
  index,
  sources,
  onCitationClick,
}: ClaimCardProps) {
  const [expanded, setExpanded] =
    useState(false)

  const config =
    statusConfig[
      claim.status as ClaimStatus
    ] ?? statusConfig.insufficient_evidence

  const Icon = config.icon

  const evaluations: { label: string; evaluation: EvidenceEvaluation }[] = [
    ...(claim.source_evaluations ?? []).map(source => ({ label: `Source ${source.source_id} — representative evaluation`, evaluation: source })),
    ...(claim.combined_evaluation ? [{ label: `Combined sources ${claim.combined_evaluation.source_ids.join(', ')}`, evaluation: claim.combined_evaluation }] : []),
  ]
  if (!evaluations.length && claim.evaluation) {
    evaluations.push({ label: 'Recorded evaluation', evaluation: claim.evaluation })
  }

  const sourceIds = [
    ...new Set(claim.source_ids ?? []),
  ]

  return (
    <article className="rounded-xl border border-line bg-white p-4">

      <div className="flex flex-wrap items-center justify-between gap-2">

        <span className="text-[11px] font-medium text-muted">
          CLAIM {index + 1}
        </span>

        <span
          className={`inline-flex items-center gap-1.5 rounded-md border px-2 py-1 text-[10px] font-semibold ${config.style}`}
        >

          <Icon size={13} />

          {config.label}

        </span>

      </div>

      <p className="mt-3 break-words text-sm leading-relaxed text-body">
        {claim.claim}
      </p>

      <div className="mt-4 flex flex-wrap items-center gap-2">

        {sourceIds.length === 0 ? (
          <span className="text-xs text-muted">
            No valid source references
          </span>
        ) : (
          sourceIds.map((sourceId) => {
            const source = sources.find(
              (item) =>
                item.source_id === sourceId
            )

            return (
              <button
                key={sourceId}
                type="button"
                disabled={!source}
                onClick={() =>
                  onCitationClick(sourceId)
                }
                title={
                  source
                    ? `${source.filename} — Page ${source.page_number}`
                    : 'Source unavailable'
                }
                className="rounded-md border border-blue-100 bg-primary-light px-2 py-1 text-[11px] font-medium text-primary hover:bg-blue-100 disabled:border-line disabled:bg-slate-100 disabled:text-muted"
              >

                {source
                  ? `Source ${sourceId}`
                  : `Unavailable source ${sourceId}`}

              </button>
            )
          })
        )}

        {claim.citation_scope && (
          <span className="text-[10px] text-muted">Citation scope: {claim.citation_scope}</span>
        )}
        {claim.verification_method && (
          <span className="rounded-md bg-slate-100 px-2 py-1 text-[10px] text-muted">

            {claim.verification_method ===
            'combined'
              ? 'Combined evidence'
              : 'Individual evidence'}

          </span>
        )}

      </div>

      <button
        type="button"
        aria-expanded={expanded}
        onClick={() =>
          setExpanded((previous) => !previous)
        }
        className="mt-4 flex w-full items-center justify-between border-t border-line pt-3 text-left text-xs font-medium text-muted hover:text-primary"
      >

        <span className="flex items-center gap-2">

          <BrainCircuit size={15} />

          Verification details

        </span>

        {expanded
          ? <ChevronUp size={15} />
          : <ChevronDown size={15} />}

      </button>

      {expanded && (
        <div className="mt-4 space-y-4 rounded-lg bg-background p-4">

          {evaluations.length ? evaluations.map(({ label, evaluation }, i) => (
            <div key={i} className="space-y-3 border-b border-line pb-3">
              <p className="text-xs font-semibold text-heading">{label}</p>
              <p className="text-xs text-muted">{statusConfig[evaluation.status]?.label ?? evaluation.status}</p>

              {evaluation.reason && (
                <p className="text-xs leading-relaxed text-body">
                  {evaluation.reason}
                </p>
              )}

              <ProbabilityBar
                label="Evidence relevance"
                value={
                  evaluation.relevance_score
                }
                color="bg-blue-500"
              />

              <ProbabilityBar
                label="Entailment"
                value={
                  evaluation.entailment_score
                }
                color="bg-emerald-500"
              />

              <ProbabilityBar
                label="Neutral"
                value={
                  evaluation.neutral_score
                }
                color="bg-amber-500"
              />

              <ProbabilityBar
                label="Contradiction"
                value={
                  evaluation.contradiction_score
                }
                color="bg-red-500"
              />

              {typeof evaluation.nli_executed
                === 'boolean' && (
                <p className="text-[11px] text-muted">
                  NLI evaluation recorded:
                  {' '}
                  {evaluation.nli_executed
                    ? 'Yes'
                    : 'No'}
                </p>
              )}

            </div>
          )) : (
            <p className="text-xs leading-relaxed text-muted">
              Detailed model scores are not
              available for this claim.
            </p>
          )}

          <p className="border-t border-line pt-3 text-[11px] leading-relaxed text-muted">
            Model scores are evidence
            classification signals, not
            guaranteed probabilities of
            factual correctness.
          </p>

        </div>
      )}

    </article>
  )
}
