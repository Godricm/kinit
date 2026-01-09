import request from '@/config/axios'

export interface PromptForm {
  id?: number
  app_id: number
  name: string
  content: string
  variables?: string[]
  is_system?: boolean
}

export interface PromptTestRequest {
  content: string
  variables: Record<string, any>
}

export interface PromptTestResponse {
  rendered_content: string
  variables: string[]
  missing_variables: string[]
}

// 获取提示词模板列表
export const getPromptListApi = (params: any): Promise<IResponse> => {
  return request.get({ url: '/llm/prompts', params })
}

// 创建提示词模板
export const addPromptApi = (data: PromptForm): Promise<IResponse> => {
  return request.post({ url: '/llm/prompts', data })
}

// 删除提示词模板
export const delPromptApi = (data: { ids: number[] }): Promise<IResponse> => {
  return request.delete({ url: '/llm/prompts', data })
}

// 更新提示词模板
export const putPromptApi = (data: PromptForm): Promise<IResponse> => {
  return request.put({ url: `/llm/prompts/${data.id}`, data })
}

// 获取提示词模板详情
export const getPromptApi = (dataId: number): Promise<IResponse> => {
  return request.get({ url: `/llm/prompts/${dataId}` })
}

// 测试 Prompt 变量解析
export const testPromptApi = (data: PromptTestRequest): Promise<IResponse<PromptTestResponse>> => {
  return request.post({ url: '/llm/prompts/test', data })
}

// 渲染提示词模板
export const renderPromptApi = (
  dataId: number,
  variables: Record<string, any>
): Promise<IResponse> => {
  return request.post({ url: `/llm/prompts/${dataId}/render`, data: variables })
}

