
import {
  useState,
} from 'react'

import {
  ShieldCheck,
  ChevronDown,
  ChevronUp,
  AlertCircle,
  FileSearch,
  Layers,
} from 'lucide-react'

import GroundingScore from './GroundingScore'

import ClaimCard from './ClaimCard'

import type {
  GroundingReport,
  ClaimStatus,
} from '../../types/grounding'

import type {
  CitationSource,
} from '../../types/ask'

interface GroundingPanelProps {
  report: GroundingReport

  sources: CitationSource[]

  mode: 'mock' | 'live'

  onCitationClick: (
    sourceId: number
  ) => void
}

type ClaimFilter =
  | 'all'
  | ClaimStatus

const reportLabels = {
  grounded: 'All extracted claims supported',

  partially_grounded:
    'Partially grounded',

  not_verified:
    'No supported claims verified',

  not_applicable:
    'Verification not applicable',

  validation_failed:
    'Verification unavailable',
}

export default function GroundingPanel({
  report,
  sources,
  mode,
  onCitationClick,
}: GroundingPanelProps) {
  const [expanded, setExpanded] =
    useState(false)

  const [filter, setFilter] =
    useState<ClaimFilter>('all')

  const total = report.total_claims ?? 0

  const supported =
    report.supported_claims ?? 0

  const insufficient =
    report.insufficient_evidence_claims ?? 0

  const contradicted =
    report.contradicted_claims ?? 0

  const conflicting =
    report.conflicting_claims ?? 0

  const uncited =
    report.uncited_claims ?? 0

  const claims =
    report.claim_details ?? []

  const distribution = [
    {
      label: 'Supported',

      status: 'supported' as const,

      count: supported,

      color: '#059669',
    },
    {
      label: 'Insufficient evidence',

      status:
        'insufficient_evidence' as const,

      count: insufficient,

      color: '#d97706',
    },
    {
      label: 'Contradicted',

      status: 'contradicted' as const,

      count: contradicted,

      color: '#dc2626',
    },
    {
      label: 'Conflicting evidence',

      status: 'conflicting' as const,

      count: conflicting,

      color: '#7c3aed',
    },
    {
      label: 'Uncited',

      status: 'uncited' as const,

      count: uncited,

      color: '#94a3b8',
    },
  ]

  const distributionTotal =
    distribution.reduce(
      (sum, item) => sum + item.count,
      0
    )

  const distributionValid =
    total > 0 &&
    distributionTotal === total &&
    distribution.every(
      (item) =>
        Number.isInteger(item.count) &&
        item.count >= 0
    )

  const filteredClaims = claims
    .map((claim, index) => ({
      claim,
      index,
    }))
    .filter(
      ({ claim }) =>
        filter === 'all' ||
        claim.status === filter
    )

  const validationFailed =
    report.status === 'validation_failed'

  const notApplicable =
    report.status === 'not_applicable'

  return (
    <section className="overflow-hidden rounded-xl border border-line bg-white">

      {/* Panel header */}

      <button
        type="button"
        aria-expanded={expanded}
        onClick={() =>
          setExpanded((previous) => !previous)
        }
        className="flex w-full items-center justify-between gap-3 p-4 text-left hover:bg-slate-50"
      >

        <div className="flex items-center gap-3">

          <div className="rounded-lg bg-primary-light p-2.5">

            <ShieldCheck
              size={21}
              className="text-primary"
            />

          </div>

          <div>

            <h3 className="text-sm font-semibold text-heading">
              Grounding analysis
            </h3>

            <p className="mt-1 text-xs text-muted">
              Claim-level evidence verification
            </p>

          </div>

        </div>

        <div className="flex items-center gap-2">

          {mode === 'mock' && (
            <span className="rounded-md bg-amber-50 px-2 py-1 text-[10px] font-medium text-amber-700">
              Demo
            </span>
          )}

          {expanded
            ? <ChevronUp size={18} />
            : <ChevronDown size={18} />}

        </div>

      </button>

      {expanded && (
        <div className="space-y-5 border-t border-line p-4">

          {/* Demo notice */}

          {mode === 'mock' && (
            <p className="rounded-lg bg-amber-50 p-3 text-xs leading-relaxed text-amber-800">
              Synthetic grounding report.
              No NLI model was executed for
              this demonstration.
            </p>
          )}

          {/* Overall verification status */}

          <div className="flex items-center gap-2 rounded-lg border border-line bg-background p-3">

            <ShieldCheck
              size={17}
              className="shrink-0 text-muted"
            />

            <p className="text-xs font-medium text-body">
              {reportLabels[report.status]
                ?? 'Unknown verification status'}
            </p>

          </div>

          {/* Verification failure */}

          {validationFailed && (
            <div className="flex items-start gap-3 rounded-xl border border-amber-200 bg-amber-50 p-4">

              <AlertCircle
                size={21}
                className="shrink-0 text-warning"
              />

              <div>

                <p className="text-sm font-semibold text-heading">
                  Grounding verification unavailable
                </p>

                <p className="mt-2 text-xs leading-relaxed text-muted">
                  {report.message ||
                    'The verification process could not be completed.'}
                </p>

                <p className="mt-2 text-xs text-muted">
                  The answer and citations remain
                  available, but their grounding
                  has not been verified.
                </p>

              </div>

            </div>
          )}

          {/* No extracted claims */}

          {notApplicable && (
            <div className="flex flex-col items-center rounded-xl border border-line bg-background p-6 text-center">

              <FileSearch
                size={30}
                className="text-muted"
              />

              <p className="mt-3 text-sm font-medium text-heading">
                No verifiable claims
              </p>

              <p className="mt-2 text-xs leading-relaxed text-muted">
                This response does not contain
                extracted claims for grounding
                verification.
              </p>

            </div>
          )}

          {/* Score visualization */}

          <div className="grid gap-3 sm:grid-cols-2">

            <GroundingScore
              label="Grounding score"
              value={
                validationFailed ||
                notApplicable
                  ? null
                  : report.grounding_score
              }
              description={
                validationFailed ||
                notApplicable
                  ? 'Verification unavailable or not applicable'
                  : `${supported} of ${total} claims supported`
              }
            />

            <GroundingScore
              label="Direct citation coverage"
              value={
                validationFailed ||
                notApplicable
                  ? null
                  : report.citation_coverage
              }
              description={
                validationFailed ||
                notApplicable
                  ? 'Citation metric unavailable'
                  : `${claims.filter(claim => claim.citation_scope === 'direct' && claim.status !== 'uncited').length} of ${total} claims directly cited`
              }
              variant="green"
            />

          </div>

          {!validationFailed &&
            !notApplicable && (
              <>

                {/* Claim distribution */}

                <section className="space-y-4 rounded-xl border border-line bg-background p-4">

                  <div className="flex items-center justify-between gap-2">

                    <h4 className="text-xs font-semibold text-heading">
                      Verification breakdown
                    </h4>

                    <span className="text-xs text-muted">
                      {total} claims
                    </span>

                  </div>

                  {distributionValid ? (
                    <div className="flex h-2.5 overflow-hidden rounded-full bg-slate-200">

                      {distribution.map(
                        (item) => (
                          <div
                            key={item.status}
                            title={`${item.label}: ${item.count}`}
                            style={{
                              width:
                                `${item.count / total * 100}%`,

                              backgroundColor:
                                item.color,
                            }}
                          />
                        )
                      )}

                    </div>
                  ) : (
                    <p className="text-xs text-muted">
                      Complete distribution data
                      is unavailable.
                    </p>
                  )}

                  <div className="space-y-2">

                    {distribution.map(
                      (item) => (
                        <button
                          key={item.status}
                          type="button"
                          onClick={() =>
                            setFilter(
                              item.status
                            )
                          }
                          className="flex w-full items-center gap-2 rounded-md px-2 py-1.5 text-left hover:bg-white"
                        >

                          <span
                            className="h-2.5 w-2.5 shrink-0 rounded-full"
                            style={{
                              backgroundColor:
                                item.color,
                            }}
                          />

                          <span className="flex-1 text-xs text-body">
                            {item.label}
                          </span>

                          <span className="text-xs font-semibold text-heading">
                            {item.count}
                          </span>

                        </button>
                      )
                    )}

                  </div>

                </section>

                {/* Combined evidence */}

                <section className="rounded-xl border border-line p-4">

                  <div className="flex items-center gap-2">

                    <Layers
                      size={17}
                      className="text-primary"
                    />

                    <h4 className="text-xs font-semibold text-heading">
                      Combined evidence verification
                    </h4>

                  </div>

                  <div className="mt-4 grid grid-cols-2 gap-3">

                    <div className="rounded-lg bg-background p-3">

                      <p className="text-xs text-muted">
                        Combined checks
                      </p>

                      <p className="mt-1 text-xl font-semibold text-heading">
                        {report.combined_evidence_checks
                          ?? '—'}
                      </p>

                    </div>

                    <div className="rounded-lg bg-background p-3">

                      <p className="text-xs text-muted">
                        Supported using combined evidence
                      </p>

                      <p className="mt-1 text-xl font-semibold text-heading">
                        {report.combined_supported_claims
                          ?? '—'}
                      </p>

                    </div>

                  </div>

                </section>

                {/* Claim filtering */}

                <section className="space-y-3">

                  <div className="flex flex-wrap items-center justify-between gap-3">

                    <div>

                      <h4 className="text-sm font-semibold text-heading">
                        Claim-level verification
                      </h4>

                      <p className="mt-1 text-xs text-muted">
                        Showing {filteredClaims.length}
                        {' '}of {claims.length} available claims
                      </p>

                    </div>

                    <select
                      aria-label="Filter claims"
                      value={filter}
                      onChange={(event) =>
                        setFilter(event.target.value as ClaimFilter)
                      }
                      className="rounded-lg border border-line bg-white px-3 py-2 text-xs text-body outline-none focus:border-primary"
                    >

                      <option value="all">
                        All claims
                      </option>

                      {distribution.map(
                        (item) => (
                          <option
                            key={item.status}
                            value={item.status}
                          >
                            {item.label}
                            {' '}({item.count})
                          </option>
                        )
                      )}

                    </select>

                  </div>

                  <div className="max-h-[600px] space-y-3 overflow-y-auto pr-1">

                    {filteredClaims.map(
                      ({ claim, index }) => (
                        <ClaimCard
                          key={index}
                          claim={claim}
                          index={index}
                          sources={sources}
                          onCitationClick={
                            onCitationClick
                          }
                        />
                      )
                    )}

                    {filteredClaims.length ===
                      0 && (
                      <div className="rounded-xl border border-line bg-background p-6 text-center">

                        <FileSearch
                          size={25}
                          className="mx-auto text-muted"
                        />

                        <p className="mt-3 text-sm font-medium text-heading">
                          No matching claims
                        </p>

                        <p className="mt-1 text-xs text-muted">
                          Select another verification
                          status to explore claims.
                        </p>

                        <button
                          type="button"
                          onClick={() =>
                            setFilter('all')
                          }
                          className="mt-3 text-xs font-medium text-primary hover:underline"
                        >
                          Show all claims
                        </button>

                      </div>
                    )}

                  </div>

                </section>

              </>
            )}

          <p className="border-t border-line pt-3 text-[11px] leading-relaxed text-muted">
            Grounding scores measure estimated
            support for extracted claims using
            retrieved evidence. They are not
            independent measurements of factual
            accuracy.
          </p>

        </div>
      )}

    </section>
  )
}
