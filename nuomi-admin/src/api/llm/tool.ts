/**
 * 工具管理 API
 */
import request from '@/config/axios'

// 工具类型
export interface Tool {
  id: number
  name: string
  label: string
  description: string
  icon?: string
  type: 'builtin' | 'custom' | 'api'
  category: string
  parameters: Record<string, any>
  runtime_config: Record<string, any>
  is_builtin: boolean
  is_enabled: boolean
  created_by?: number
  create_datetime?: string
  update_datetime?: string
}

// 工具简单信息
export interface ToolSimple {
  id: number
  name: string
  label: string
  description: string
  icon?: string
  category: string
  is_builtin: boolean
  is_enabled: boolean
}

// 创建工具参数
export interface ToolCreate {
  name: string
  label: string
  description: string
  icon?: string
  type?: string
  category?: string
  parameters?: Record<string, any>
  runtime_config?: Record<string, any>
  is_enabled?: boolean
}

// 更新工具参数
export interface ToolUpdate {
  label?: string
  description?: string
  icon?: string
  category?: string
  parameters?: Record<string, any>
  runtime_config?: Record<string, any>
  is_enabled?: boolean
}

// 工具测试请求
export interface ToolTestRequest {
  tool_name: string
  parameters: Record<string, any>
}

// 工具测试响应
export interface ToolTestResponse {
  success: boolean
  output: string
  data?: Record<string, any>
  error?: string
  latency_ms: number
}

// 工具定义（用于LLM）
export interface ToolDefinition {
  name: string
  label: string
  description: string
  category: string
  parameters: Record<string, any>
}

// 工具分类
export interface ToolCategory {
  value: string
  label: string
}

// ==================== API 函数 ====================

/**
 * 获取工具列表
 */
export const getToolsApi = (params?: {
  category?: string
  tool_type?: string
  is_enabled?: boolean
  page?: number
  limit?: number
}): Promise<IResponse<Tool[]>> => {
  return request.get({ url: '/llm/tools', params })
}

/**
 * 获取工具详情
 */
export const getToolApi = (id: number): Promise<IResponse<Tool>> => {
  return request.get({ url: `/llm/tools/${id}` })
}

/**
 * 创建工具
 */
export const createToolApi = (data: ToolCreate) => {
  return request.post({ url: '/llm/tools', data })
}

/**
 * 更新工具
 */
export const updateToolApi = (id: number, data: ToolUpdate) => {
  return request.put({ url: `/llm/tools/${id}`, data })
}

/**
 * 删除工具
 */
export const deleteToolApi = (id: number) => {
  return request.delete({ url: `/llm/tools/${id}` })
}

/**
 * 测试工具
 */
export const testToolApi = (data: ToolTestRequest): Promise<IResponse<ToolTestResponse>> => {
  return request.post({ url: '/llm/tools/test', data })
}

/**
 * 获取所有工具定义
 */
export const getToolDefinitionsApi = (): Promise<IResponse<ToolDefinition[]>> => {
  return request.get({ url: '/llm/tools/definitions/all' })
}

/**
 * 获取OpenAI Function格式
 */
export const getOpenAIFunctionsApi = () => {
  return request.get({ url: '/llm/tools/openai-functions' })
}

/**
 * 获取工具分类
 */
export const getToolCategoriesApi = (): Promise<IResponse<ToolCategory[]>> => {
  return request.get({ url: '/llm/tools/categories' })
}

// ==================== 应用工具关联 API ====================

/**
 * 获取应用的工具列表
 */
export const getAppToolsApi = (appId: number) => {
  return request.get({ url: `/llm/apps/${appId}/tools` })
}

/**
 * 为应用添加工具
 */
export const addAppToolApi = (appId: number, data: {
  tool_id: number
  config_override?: Record<string, any>
  priority?: number
}) => {
  return request.post({ url: `/llm/apps/${appId}/tools`, data })
}

/**
 * 更新应用工具配置
 */
export const updateAppToolApi = (appId: number, toolId: number, data: {
  config_override?: Record<string, any>
  is_enabled?: boolean
  priority?: number
}) => {
  return request.put({ url: `/llm/apps/${appId}/tools/${toolId}`, data })
}

/**
 * 从应用移除工具
 */
export const removeAppToolApi = (appId: number, toolId: number) => {
  return request.delete({ url: `/llm/apps/${appId}/tools/${toolId}` })
}

/**
 * 批量设置应用工具
 */
export const batchSetAppToolsApi = (appId: number, toolIds: number[]) => {
  return request.post({ url: `/llm/apps/${appId}/tools/batch`, data: { tool_ids: toolIds } })
}

