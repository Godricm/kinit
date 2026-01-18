import request from '@/config/axios'

export interface ProviderConfig {
  api_key?: string
  base_url?: string
  organization_id?: string
}

export interface ProviderForm {
  id?: number
  name: string
  type: string
  icon?: string
  description?: string
  config?: ProviderConfig
  is_valid?: boolean
}

// 获取提供商列表
export const getProviderListApi = (params: any): Promise<IResponse> => {
  return request.get({ url: '/llm/providers', params })
}

// 创建提供商
export const addProviderApi = (data: ProviderForm): Promise<IResponse> => {
  return request.post({ url: '/llm/providers', data })
}

// 删除提供商
export const delProviderApi = (data: { ids: number[] }): Promise<IResponse> => {
  return request.delete({ url: '/llm/providers', data })
}

// 更新提供商
export const putProviderApi = (data: ProviderForm): Promise<IResponse> => {
  return request.put({ url: `/llm/providers/${data.id}`, data })
}

// 获取提供商详情
export const getProviderApi = (dataId: number): Promise<IResponse> => {
  return request.get({ url: `/llm/providers/${dataId}` })
}

// 测试提供商连接
export const testProviderConnectionApi = (dataId: number): Promise<IResponse> => {
  return request.post({ url: `/llm/providers/${dataId}/test` })
}

// 测试提供商配置（不保存）
export const testProviderConfigApi = (data: {
  provider_type: string
  config: ProviderConfig
}): Promise<IResponse> => {
  return request.post({ url: '/llm/providers/test', data })
}

// 获取提供商及其模型列表
export const getProvidersAndModelsApi = (): Promise<IResponse> => {
  return request.get({ url: '/llm/providers/models' })
}
