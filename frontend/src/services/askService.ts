import api from './api'
import axios from 'axios'
import type { AskRequest, AskResponse, AnswerResult } from '../types/ask'
import type { ClaimStatus, RawGroundingReport, GroundingReport } from '../types/grounding'

function normalizeStatus(status: ClaimStatus | 'conflicting_evidence'): ClaimStatus {
  return status === 'conflicting_evidence' ? 'conflicting' : status
}

export function normalizeGrounding(report: RawGroundingReport): GroundingReport {
  return {
    ...report,
    claim_details: report.claim_details?.map(claim => ({
      ...claim,
      status: normalizeStatus(claim.status),
      source_evaluations: claim.source_evaluations?.map(source => ({
        ...source,
        status: normalizeStatus(source.status),
        full_evaluation: source.full_evaluation ? {
          ...source.full_evaluation,
          status: normalizeStatus(source.full_evaluation.status),
        } : undefined,
        focused_evaluations: source.focused_evaluations?.map(passage => ({
          ...passage, status: normalizeStatus(passage.status),
        })),
      })),
      combined_evaluation: claim.combined_evaluation ? {
        ...claim.combined_evaluation,
        status: normalizeStatus(claim.combined_evaluation.status),
      } : undefined,
    })),
  }
}

export async function askQuestion(request: AskRequest, documentNames: string[]): Promise<AnswerResult> {
  const question = request.question.trim()
  if (!question) throw new Error('Please enter a research question.')
  if (!documentNames.length || request.document_ids?.length === 0) {
    throw new Error('Select at least one document.')
  }
  const startedAt = performance.now()
  const { data } = await api.post<AskResponse>('/api/ask/', { ...request, question })
  if (typeof data.answer !== 'string' || !Array.isArray(data.sources)) {
    throw new Error('Unexpected answer response from the backend.')
  }
  return {
    answer: data.answer,
    responseTimeMs: Math.round(performance.now() - startedAt),
    mode: 'live',
    sources: data.sources,
    totalSources: data.total_sources,
    totalRetrievedSources: data.total_retrieved_sources,
    grounding: data.grounding ? normalizeGrounding(data.grounding) : undefined,
  }
}

export function getAskError(error: unknown): string {
  if (axios.isAxiosError(error)) {
    const status = error.response?.status
    const detail = error.response?.data?.detail
    if (status === 429) {
      const retry = error.response?.headers['retry-after']
      const seconds = typeof retry === 'string' && /^\d+$/.test(retry) ? Number(retry) : null
      return 'AI service rate limit reached. ' + (seconds !== null && Number.isFinite(seconds)
        ? `Retry after about ${Math.max(1, Math.ceil(seconds / 60))} minute(s).`
        : 'Please try again later.')
    }
    if (typeof detail === 'string') return detail
    if (detail && typeof detail.message === 'string') return detail.message
    if (error.code === 'ECONNABORTED' || error.code === 'ETIMEDOUT') return 'Request timed out. The backend may still be processing it. Wait before retrying.'
    if (!error.response) return 'Unable to reach the backend. Check that FastAPI is running.'
    return `Request failed (HTTP ${status}). Please try again later.`
  }
  return error instanceof Error ? error.message : 'Unexpected answer generation error.'
}
