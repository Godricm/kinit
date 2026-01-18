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

/**
 * 获取可用的重排序模型列表
 */
export const getRerankModelsApi = () => {
  return request.get({ url: '/rag/retrieval/rerank-models' })
}

/**
 * 获取可用的清洗预设列表
 */
export const getCleaningPresetsApi = () => {
  return request.get({ url: '/rag/chunk/cleaning-presets' })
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

export interface RerankModel {
  value: string
  label: string
  description: string
  recommended?: boolean
}

export interface CleaningPreset {
  value: string
  label: string
  description: string
  recommended?: boolean
  options: {
    remove_extra_whitespace?: boolean
    remove_html_tags?: boolean
    normalize_unicode?: boolean
    remove_urls?: boolean
    remove_emails?: boolean
    remove_phone_numbers?: boolean
    min_line_length?: number
  }
}
