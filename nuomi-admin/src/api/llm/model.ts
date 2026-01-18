import request from '@/config/axios'

export interface ModelForm {
  id?: number
  provider_id: number
  model_id: string
  model_name: string
  model_type: string
  category?: string
  tags?: string[]
  capabilities?: Record<string, any>
  config?: Record<string, any>
  is_enabled: boolean
}

export interface Model {
  id: number
  provider_id: number
  provider_name: string
  provider_type: string
  model_id: string
  model_name: string
  model_type: string
  category?: string // 从model_type推导，仅用于展示
  tags?: string[]
  capabilities?: Record<string, any>
  is_enabled: boolean
}

export interface ModelType {
  value: string
  label: string
  description: string
  category: string
}

// 获取提供商模型列表
export const getProviderModelListApi = (providerId: number): Promise<IResponse> => {
  return request.get({ url: `/llm/providers/${providerId}/models` })
}

// 手动创建模型
export const createProviderModelApi = (providerId: number, data: ModelForm): Promise<IResponse> => {
  return request.post({ url: `/llm/providers/${providerId}/models`, data })
}

// 同步提供商模型列表
export const syncProviderModelsApi = (providerId: number): Promise<IResponse> => {
  return request.post({ url: `/llm/providers/${providerId}/models/sync` })
}

// 更新模型
export const updateModelApi = (modelId: number, data: Partial<ModelForm>): Promise<IResponse> => {
  return request.put({ url: `/llm/models/${modelId}`, data })
}

// 删除模型
export const deleteModelApi = (modelIds: number[]): Promise<IResponse> => {
  return request.delete({ url: '/llm/models', data: { ids: modelIds } })
}

// ==================== 统一模型管理API ====================

/**
 * 获取模型列表（统一接口）
 */
export const getModelListApi = (params?: {
  model_type?: string
  provider_id?: number
  category?: string // 可选，用于筛选（从model_type推导）
  only_enabled?: boolean
}): Promise<IResponse<Model[]>> => {
  return request.get({ url: '/llm/models', params })
}

/**
 * 获取所有支持的模型类型
 */
export const getModelTypesApi = (): Promise<IResponse<ModelType[]>> => {
  return request.get({ url: '/llm/models/types' })
}
