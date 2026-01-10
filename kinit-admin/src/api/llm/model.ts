import request from '@/config/axios'

export interface ModelForm {
  id?: number
  provider_id: number
  model_id: string
  model_name: string
  model_type: string
  capabilities?: Record<string, any>
  config?: Record<string, any>
  is_enabled: boolean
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
