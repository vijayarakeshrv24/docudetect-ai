
import type {
  GroundingReport,
  RawGroundingReport,
} from './grounding'

export type DocumentSelectionMode =
  | 'all'
  | 'selected'

export interface DocumentSelection {
  mode: DocumentSelectionMode
  selectedIds: string[]
}

export interface ResearchScopeStats {
  totalDocuments: number
  totalPages: number
  totalChunks: number
}

export interface AskRequest {
  question: string
  top_k: number
  document_ids: string[] | null
}

export type ConversationStatus =
  | 'loading'
  | 'success'
  | 'error'

export interface CitationSource {
  source_id: number

  citation: string

  filename: string

  page_number: number

  document_id: string

  chunk_id: number

  evidence?: string
}

export interface AnswerResult {
  answer: string

  responseTimeMs: number

  mode: 'mock' | 'live'

  sources: CitationSource[]

  totalSources: number

  totalRetrievedSources: number

  grounding?: GroundingReport
}

export interface ConversationTurn {
  id: string

  request: AskRequest

  documentNames: string[]

  createdAt: string

  status: ConversationStatus

  result?: AnswerResult

  error?: string
}

export interface AskResponse {
  message: string
  question: string
  answer: string
  selected_document_ids: string[]
  total_sources: number
  total_retrieved_sources: number
  sources: CitationSource[]
  grounding?: RawGroundingReport
}
