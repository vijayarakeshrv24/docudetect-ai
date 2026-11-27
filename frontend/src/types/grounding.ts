
export type ClaimStatus =
  | 'supported'
  | 'insufficient_evidence'
  | 'contradicted'
  | 'conflicting'
  | 'uncited'

export type GroundingStatus =
  | 'grounded'
  | 'partially_grounded'
  | 'not_verified'
  | 'not_applicable'
  | 'validation_failed'

export interface EvidenceEvaluation {
  status: ClaimStatus

  relevance_score?: number | null

  entailment_score?: number | null

  neutral_score?: number | null

  contradiction_score?: number | null

  nli_executed?: boolean

  reason?: string
}

export interface ClaimDetail {
  claim: string

  source_ids: number[]

  citation_scope?: string

  status: ClaimStatus

  verification_method?:
    | 'individual'
    | 'combined'


  source_evaluations?: SourceEvaluation[]

  combined_evaluation?: CombinedEvaluation

  // Optional normalized UI evaluation.

  evaluation?: EvidenceEvaluation
}

export interface GroundingReport {
  status: GroundingStatus

  grounding_score: number | null

  citation_coverage?: number | null

  total_claims?: number

  supported_claims?: number

  insufficient_evidence_claims?: number

  contradicted_claims?: number

  conflicting_claims?: number

  uncited_claims?: number

  combined_evidence_checks?: number

  combined_supported_claims?: number

  claim_details?: ClaimDetail[]

  message?: string
}

export interface SourceEvaluation extends EvidenceEvaluation {
  source_id: number
  verification_claim?: string
  full_evaluation?: EvidenceEvaluation
  focused_evaluations?: (EvidenceEvaluation & { evidence: string })[]
}
export interface CombinedEvaluation extends EvidenceEvaluation {
  source_ids: number[]
}
type RawEvaluation = Omit<EvidenceEvaluation, 'status'> & {
  status: ClaimStatus | 'conflicting_evidence'
}
export interface RawSourceEvaluation extends RawEvaluation {
  source_id: number
  verification_claim?: string
  full_evaluation?: RawEvaluation
  focused_evaluations?: (RawEvaluation & { evidence: string })[]
}
export interface RawCombinedEvaluation extends RawEvaluation {
  source_ids: number[]
}
export interface RawClaimDetail extends Omit<ClaimDetail, 'status' | 'source_evaluations' | 'combined_evaluation' | 'evaluation'> {
  status: RawEvaluation['status']
  source_evaluations?: RawSourceEvaluation[]
  combined_evaluation?: RawCombinedEvaluation | null
}
export interface RawGroundingReport extends Omit<GroundingReport, 'claim_details'> {
  claim_details?: RawClaimDetail[]
}
