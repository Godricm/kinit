import request from '@/config/axios'

export interface AppConfig {
  provider_id?: number
  model_id?: string
  temperature?: number
  max_tokens?: number
  [key: string]: any
}

export interface AppForm {
  id?: number
  name: string
  description?: string
  icon?: string
  mode: string
  config?: AppConfig
  status?: string
  is_public?: boolean
}

// LLMApp 类型别名（兼容旧代码）
export type LLMApp = AppForm

// 获取应用列表
export const getAppListApi = (params: any): Promise<IResponse> => {
  return request.get({ url: '/llm/apps', params })
}

// 创建应用
export const addAppApi = (data: AppForm): Promise<IResponse> => {
  return request.post({ url: '/llm/apps', data })
}

// 删除应用
export const delAppApi = (data: { ids: number[] }): Promise<IResponse> => {
  return request.delete({ url: '/llm/apps', data })
}

// 更新应用
export const putAppApi = (data: Partial<AppForm> & { id: number }): Promise<IResponse> => {
  return request.put({ url: `/llm/apps/${data.id}`, data })
}

// 获取应用详情
export const getAppApi = (dataId: number): Promise<IResponse> => {
  return request.get({ url: `/llm/apps/${dataId}` })
}

// 发布应用
export const publishAppApi = (dataId: number): Promise<IResponse> => {
  return request.post({ url: `/llm/apps/${dataId}/publish` })
}

// 归档应用
export const archiveAppApi = (dataId: number): Promise<IResponse> => {
  return request.post({ url: `/llm/apps/${dataId}/archive` })
}
