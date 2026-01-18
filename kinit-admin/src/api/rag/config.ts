import request from '@/config/axios'

// ==================== RAG配置API ====================

/**
 * 获取可用的Embedding提供商列表
 */
export const getEmbeddingProvidersApi = () => {
  return request.get({ url: '/rag/embedding/providers' })
}

/**
 * 获取可用的分块策略列表
 */
export const getChunkStrategiesApi = () => {
  return request.get({ url: '/rag/chunk/strategies' })
}

/**
 * 获取可用的检索策略列表
 */
export const getRetrievalStrategiesApi = () => {
  return request.get({ url: '/rag/retrieval/strategies' })
}

// ==================== 类型定义 ====================

export interface EmbeddingProvider {
  value: string
  label: string
  description: string
  requires_api_key: boolean
  default_model: string
}

export interface ChunkStrategy {
  value: string
  label: string
  description: string
  recommended?: boolean
}

export interface RetrievalStrategy {
  value: string
  label: string
  description: string
  recommended?: boolean
}
