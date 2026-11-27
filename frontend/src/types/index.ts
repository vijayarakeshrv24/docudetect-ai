
export interface KnowledgeBaseStats {
  total_documents: number
  total_pages: number
  total_chunks: number
  total_vectors: number
  embedding_model: string
  embedding_dimensions: number
  vector_database: string
  collection_name: string
}

export interface KnowledgeBaseStatsResponse {
  message: string
  stats: KnowledgeBaseStats
}

export interface HealthResponse {
  status: string
}

export type BackendStatus =
  | 'checking'
  | 'online'
  | 'offline'
