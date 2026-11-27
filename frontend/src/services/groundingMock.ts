
import type {
  ClaimDetail,
  GroundingReport,
} from '../types/grounding'

function buildReport(
  claims: ClaimDetail[]
): GroundingReport {
  const total = claims.length

  const supported = claims.filter(
    (claim) =>
      claim.status === 'supported'
  ).length

  const insufficient = claims.filter(
    (claim) =>
      claim.status ===
      'insufficient_evidence'
  ).length

  const contradicted = claims.filter(
    (claim) =>
      claim.status === 'contradicted'
  ).length

  const conflicting = claims.filter(
    (claim) =>
      claim.status === 'conflicting'
  ).length

  const uncited = claims.filter(
    (claim) =>
      claim.status === 'uncited'
  ).length

  const combined = claims.filter(
    (claim) =>
      claim.verification_method ===
      'combined'
  )

  return {
    status:
      total === 0
        ? 'not_applicable'
        : supported === total
          ? 'grounded'
          : supported > 0
            ? 'partially_grounded'
            : 'not_verified',

    total_claims: total,

    supported_claims: supported,

    insufficient_evidence_claims:
      insufficient,

    contradicted_claims: contradicted,

    conflicting_claims: conflicting,

    uncited_claims: uncited,

    grounding_score:
      total > 0
        ? supported / total
        : null,

    citation_coverage:
      total > 0
        ? (total - uncited) / total
        : null,

    combined_evidence_checks:
      combined.length,

    combined_supported_claims:
      combined.filter(
        (claim) =>
          claim.status === 'supported'
      ).length,

    claim_details: claims,
  }
}

export function createMockGrounding(
  question: string
): GroundingReport {
  const normalizedQuestion =
    question.trim().toLowerCase()

  if (
    normalizedQuestion ===
    'test no evidence'
  ) {
    return buildReport([])
  }

  if (
    normalizedQuestion ===
    'test grounding failure'
  ) {
    return {
      status: 'validation_failed',

      grounding_score: null,

      citation_coverage: null,

      message:
        'Simulated grounding validation failure.',
    }
  }

  // Synthetic verification results.
  // No NLI model is executed here.

  const claims: ClaimDetail[] = [
    {
      claim:
        'The example system contains presentation, application and data storage layers.',

      source_ids: [1],

      status: 'supported',

      verification_method: 'individual',

      evaluation: {
        status: 'supported',

        relevance_score: 0.92,

        entailment_score: 0.96,

        neutral_score: 0.03,

        contradiction_score: 0.01,

        nli_executed: true,

        reason:
          'Demo: The cited excerpt describes all three layers.',
      },
    },

    {
      claim:
        'The example application uses React for frontend development.',

      source_ids: [2],

      status: 'supported',

      verification_method: 'individual',

      evaluation: {
        status: 'supported',

        relevance_score: 0.94,

        entailment_score: 0.98,

        neutral_score: 0.01,

        contradiction_score: 0.01,

        nli_executed: true,

        reason:
          'Demo: The excerpt explicitly mentions React.',
      },
    },

    {
      claim:
        'The example application uses FastAPI for backend services.',

      source_ids: [2],

      status: 'supported',

      verification_method: 'individual',
    },

    {
      claim:
        'The example application uses PostgreSQL for data storage.',

      source_ids: [2],

      status: 'supported',

      verification_method: 'individual',
    },

    {
      claim:
        'The application receives incoming requests.',

      source_ids: [3],

      status: 'supported',

      verification_method: 'individual',
    },

    {
      claim:
        'Requests are validated by the backend.',

      source_ids: [3],

      status: 'supported',

      verification_method: 'individual',
    },

    {
      claim:
        'The backend returns structured JSON responses.',

      source_ids: [3],

      status: 'supported',

      verification_method: 'individual',
    },

    {
      claim:
        'The example combines a layered architecture with REST API communication.',

      source_ids: [1, 3],

      status: 'supported',

      verification_method: 'combined',
    },
  ]

  if (
    normalizedQuestion ===
    'test missing excerpt'
  ) {
    for (const claim of claims) {
      if (claim.source_ids.includes(2)) {
        claim.status =
          'insufficient_evidence'

        claim.evaluation = undefined
      }
    }
  }

  if (
    normalizedQuestion ===
    'test invalid citation'
  ) {
    claims.push({
      claim:
        'Invalid reference test.',

      source_ids: [],

      status: 'uncited',
    })
  }

  if (
    normalizedQuestion ===
    'test mixed grounding'
  ) {
    claims.push(
      {
        claim:
          'The application supports automated backups.',

        source_ids: [2],

        status: 'insufficient_evidence',

        verification_method: 'individual',

        evaluation: {
          status: 'insufficient_evidence',

          relevance_score: 0.61,

          entailment_score: 0.12,

          neutral_score: 0.83,

          contradiction_score: 0.05,

          nli_executed: true,

          reason:
            'Demo: The excerpt does not establish automated backup support.',
        },
      },

      {
        claim:
          'The application uses MongoDB as its primary database.',

        source_ids: [2],

        status: 'contradicted',

        verification_method: 'individual',

        evaluation: {
          status: 'contradicted',

          relevance_score: 0.89,

          entailment_score: 0.03,

          neutral_score: 0.04,

          contradiction_score: 0.93,

          nli_executed: true,

          reason:
            'Demo contradiction fixture for interface testing.',
        },
      },

      {
        claim:
          'The example system has a single architectural layer.',

        source_ids: [1, 3],

        status: 'conflicting',

        verification_method: 'individual',

        evaluation: {
          status: 'conflicting',

          reason:
            'Synthetic conflicting classification for testing the interface.',
        },
      },

      {
        claim:
          'The application supports one million concurrent users.',

        source_ids: [],

        status: 'uncited',
      }
    )
  }

  return buildReport(claims)
}
