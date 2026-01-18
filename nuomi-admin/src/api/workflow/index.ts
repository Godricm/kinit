import request from '@/config/axios'

// ==================== 类型定义 ====================

export interface WorkflowNode {
  id: string
  type: string
  position: { x: number; y: number }
  data: Record<string, any>
}

export interface WorkflowEdge {
  id: string
  source: string
  target: string
  sourceHandle?: string
  targetHandle?: string
}

export interface WorkflowGraph {
  nodes: WorkflowNode[]
  edges: WorkflowEdge[]
}

export interface Workflow {
  id: number
  name: string
  description?: string
  status: 'draft' | 'published' | 'archived'
  current_version?: string
  draft_graph?: WorkflowGraph
  published_graph?: WorkflowGraph
  features?: Record<string, any>
  environment_vars?: Record<string, string>
  created_at: string
  updated_at: string
}

export interface WorkflowVersion {
  id: number
  workflow_id: number
  version: string
  graph: WorkflowGraph
  changelog?: string
  created_at: string
}

export interface WorkflowRun {
  id: number
  workflow_id: number
  workflow_version?: string
  status: 'pending' | 'running' | 'succeeded' | 'failed' | 'cancelled'
  inputs?: Record<string, any>
  outputs?: Record<string, any>
  error_message?: string
  started_at?: string
  finished_at?: string
  created_at: string
}

export interface WorkflowRunNode {
  id: number
  run_id: number
  node_id: string
  node_type: string
  status: 'pending' | 'running' | 'succeeded' | 'failed' | 'skipped'
  inputs?: Record<string, any>
  outputs?: Record<string, any>
  error_message?: string
  started_at?: string
  finished_at?: string
  elapsed_ms?: number
}

// ==================== 工作流管理 ====================

/**
 * 获取工作流列表
 */
export const getWorkflowsApi = (params?: {
  page?: number
  limit?: number
  status?: string
  name?: string
}) => {
  return request.get<IResponse<Workflow[]>>({
    url: '/workflow',
    params
  })
}

/**
 * 获取工作流详情
 */
export const getWorkflowApi = (id: number) => {
  return request.get<IResponse<Workflow>>({
    url: `/workflow/${id}`
  })
}

/**
 * 创建工作流
 */
export const createWorkflowApi = (data: {
  name: string
  description?: string
  draft_graph?: WorkflowGraph
}) => {
  return request.post<IResponse<Workflow>>({
    url: '/workflow',
    data
  })
}

/**
 * 更新工作流草稿
 */
export const updateWorkflowDraftApi = (
  id: number,
  data: {
    name?: string
    description?: string
    draft_graph?: WorkflowGraph
    features?: Record<string, any>
    environment_vars?: Record<string, string>
  }
) => {
  return request.put<IResponse<Workflow>>({
    url: `/workflow/${id}/draft`,
    data
  })
}

/**
 * 发布工作流
 */
export const publishWorkflowApi = (id: number, changelog?: string) => {
  return request.post<IResponse<{ version: string }>>({
    url: `/workflow/${id}/publish`,
    data: { changelog }
  })
}

/**
 * 删除工作流
 */
export const deleteWorkflowApi = (id: number) => {
  return request.delete<IResponse<null>>({
    url: `/workflow/${id}`
  })
}

/**
 * 归档工作流
 */
export const archiveWorkflowApi = (id: number) => {
  return request.post<IResponse<null>>({
    url: `/workflow/${id}/archive`
  })
}

// ==================== 版本管理 ====================

/**
 * 获取工作流版本历史
 */
export const getWorkflowVersionsApi = (workflowId: number) => {
  return request.get<IResponse<WorkflowVersion[]>>({
    url: `/workflow/${workflowId}/versions`
  })
}

/**
 * 获取指定版本
 */
export const getWorkflowVersionApi = (workflowId: number, version: string) => {
  return request.get<IResponse<WorkflowVersion>>({
    url: `/workflow/${workflowId}/versions/${version}`
  })
}

/**
 * 回滚到指定版本
 */
export const rollbackWorkflowApi = (workflowId: number, version: string) => {
  return request.post<IResponse<{ version: string }>>({
    url: `/workflow/${workflowId}/rollback`,
    data: { version }
  })
}

// ==================== 工作流执行 ====================

/**
 * 运行工作流
 */
export const runWorkflowApi = (
  id: number,
  data: {
    inputs?: Record<string, any>
    version?: string
  }
) => {
  return request.post<IResponse<{ run_id: number }>>({
    url: `/workflow/${id}/run`,
    data
  })
}

/**
 * 流式运行工作流
 */
export const runWorkflowStreamApi = async (
  id: number,
  data: {
    inputs?: Record<string, any>
    version?: string
  }
): Promise<Response> => {
  const baseURL = import.meta.env.VITE_API_BASE_PATH || '/api'
  const response = await fetch(`${baseURL}/workflow/${id}/run/stream`, {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
      Authorization: `Bearer ${localStorage.getItem('token') || ''}`
    },
    body: JSON.stringify(data)
  })
  return response
}

/**
 * 获取运行状态
 */
export const getWorkflowRunApi = (runId: number) => {
  return request.get<IResponse<WorkflowRun>>({
    url: `/workflow/run/${runId}`
  })
}

/**
 * 获取运行历史
 */
export const getWorkflowRunsApi = (
  workflowId: number,
  params?: {
    page?: number
    limit?: number
    status?: string
  }
) => {
  return request.get<IResponse<WorkflowRun[]>>({
    url: `/workflow/${workflowId}/runs`,
    params
  })
}

/**
 * 获取运行节点详情
 */
export const getWorkflowRunNodesApi = (runId: number) => {
  return request.get<IResponse<WorkflowRunNode[]>>({
    url: `/workflow/run/${runId}/nodes`
  })
}

/**
 * 取消运行
 */
export const cancelWorkflowRunApi = (runId: number) => {
  return request.post<IResponse<null>>({
    url: `/workflow/run/${runId}/cancel`
  })
}

// ==================== 调试功能 ====================

export interface DebugState {
  mode: string
  paused: boolean
  current_node: string | null
  breakpoints: Array<{
    node_id: string
    condition: string | null
    enabled: boolean
    hit_count: number
  }>
  step_mode: boolean
  history_count: number
}

export interface VariableSnapshot {
  node_id: string
  timestamp: string
  variables: Record<string, Record<string, any>>
}

/**
 * 启动调试运行
 */
export const startDebugRunApi = (
  workflowId: number,
  data: {
    inputs?: Record<string, any>
    breakpoints?: string[]
    mode?: 'debug' | 'step'
  }
) => {
  return request.post<IResponse<{ run_id: string; mode: string }>>({
    url: `/workflow/${workflowId}/debug/start`,
    data
  })
}

/**
 * 执行调试（流式）
 */
export const executeDebugRunApi = async (runId: string): Promise<Response> => {
  const baseURL = import.meta.env.VITE_API_BASE_PATH || '/api'
  const response = await fetch(`${baseURL}/workflow/debug/${runId}/execute`, {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
      Authorization: `Bearer ${localStorage.getItem('token') || ''}`
    }
  })
  return response
}

/**
 * 发送调试命令
 */
export const sendDebugCommandApi = (
  runId: string,
  command: 'continue' | 'step_over' | 'stop' | 'inspect',
  params?: Record<string, any>
) => {
  return request.post<IResponse<{ command: string; result: any; state: DebugState }>>({
    url: `/workflow/debug/${runId}/command`,
    data: { command, params }
  })
}

/**
 * 获取调试状态
 */
export const getDebugStateApi = (runId: string) => {
  return request.get<IResponse<DebugState>>({
    url: `/workflow/debug/${runId}/state`
  })
}

/**
 * 添加断点
 */
export const addBreakpointApi = (runId: string, nodeId: string, condition?: string) => {
  return request.post<IResponse<{ node_id: string; enabled: boolean }>>({
    url: `/workflow/debug/${runId}/breakpoint`,
    data: { node_id: nodeId, condition }
  })
}

/**
 * 删除断点
 */
export const removeBreakpointApi = (runId: string, nodeId: string) => {
  return request.delete<IResponse<{ removed: boolean }>>({
    url: `/workflow/debug/${runId}/breakpoint/${nodeId}`
  })
}

/**
 * 获取变量快照
 */
export const getVariableSnapshotsApi = (runId: string, limit?: number) => {
  return request.get<IResponse<{ snapshots: VariableSnapshot[]; count: number }>>({
    url: `/workflow/debug/${runId}/variables`,
    params: { limit }
  })
}

/**
 * 获取执行历史
 */
export const getDebugHistoryApi = (runId: string, limit?: number) => {
  return request.get<IResponse<{ history: any[]; count: number }>>({
    url: `/workflow/debug/${runId}/history`,
    params: { limit }
  })
}

/**
 * 获取所有调试会话
 */
export const listDebugSessionsApi = () => {
  return request.get<IResponse<{ sessions: any[]; count: number }>>({
    url: '/workflow/debug/sessions'
  })
}

// ==================== 触发器管理 ====================

export interface WorkflowTrigger {
  id: number
  workflow_id: number
  name: string
  description?: string
  trigger_type: 'schedule' | 'webhook' | 'event'
  status: 'active' | 'paused' | 'disabled'
  config: Record<string, any>
  cron_expression?: string
  timezone?: string
  webhook_path?: string
  webhook_secret?: string
  default_inputs: Record<string, any>
  next_trigger_at?: string
  last_triggered_at?: string
  trigger_count: number
  success_count: number
  failure_count: number
}

/**
 * 创建触发器
 */
export const createTriggerApi = (
  workflowId: number,
  data: {
    name: string
    trigger_type: string
    config?: Record<string, any>
    default_inputs?: Record<string, any>
  }
) => {
  return request.post<IResponse<WorkflowTrigger>>({
    url: `/workflow/workflows/${workflowId}/triggers`,
    data
  })
}

/**
 * 获取工作流触发器列表
 */
export const getTriggersApi = (workflowId: number) => {
  return request.get<IResponse<WorkflowTrigger[]>>({
    url: `/workflow/workflows/${workflowId}/triggers`
  })
}

/**
 * 获取触发器详情
 */
export const getTriggerApi = (triggerId: number) => {
  return request.get<IResponse<WorkflowTrigger>>({
    url: `/workflow/triggers/${triggerId}`
  })
}

/**
 * 更新触发器
 */
export const updateTriggerApi = (triggerId: number, data: Partial<WorkflowTrigger>) => {
  return request.put<IResponse<null>>({
    url: `/workflow/triggers/${triggerId}`,
    data
  })
}

/**
 * 删除触发器
 */
export const deleteTriggerApi = (triggerId: number) => {
  return request.delete<IResponse<null>>({
    url: `/workflow/triggers/${triggerId}`
  })
}

/**
 * 暂停触发器
 */
export const pauseTriggerApi = (triggerId: number) => {
  return request.post<IResponse<null>>({
    url: `/workflow/triggers/${triggerId}/pause`
  })
}

/**
 * 恢复触发器
 */
export const resumeTriggerApi = (triggerId: number) => {
  return request.post<IResponse<null>>({
    url: `/workflow/triggers/${triggerId}/resume`
  })
}

/**
 * 测试触发器
 */
export const testTriggerApi = (triggerId: number, inputs?: Record<string, any>) => {
  return request.post<IResponse<{ run_id: string }>>({
    url: `/workflow/triggers/${triggerId}/test`,
    data: inputs
  })
}

// ==================== 模板市场 ====================

export interface WorkflowTemplate {
  id: number
  name: string
  description?: string
  category: string
  tags: string[]
  graph: any
  icon?: string
  cover_image?: string
  readme?: string
  version: string
  is_public: boolean
  is_official: boolean
  is_featured: boolean
  use_count: number
  like_count: number
  rating: number
  rating_count: number
  created_at?: string
}

/**
 * 搜索模板
 */
export const searchTemplatesApi = (params?: {
  keyword?: string
  category?: string
  is_official?: boolean
  is_featured?: boolean
  order_by?: string
  page?: number
  limit?: number
}) => {
  return request.get<IResponse<{ items: WorkflowTemplate[]; total: number }>>({
    url: '/workflow/templates',
    params
  })
}

/**
 * 获取推荐模板
 */
export const getFeaturedTemplatesApi = (limit?: number) => {
  return request.get<IResponse<WorkflowTemplate[]>>({
    url: '/workflow/templates/featured',
    params: { limit }
  })
}

/**
 * 获取模板分类
 */
export const getTemplateCategoriesApi = () => {
  return request.get<IResponse<Array<{ category: string; count: number; label: string }>>>({
    url: '/workflow/templates/categories'
  })
}

/**
 * 获取模板详情
 */
export const getTemplateApi = (templateId: number) => {
  return request.get<IResponse<WorkflowTemplate>>({
    url: `/workflow/templates/${templateId}`
  })
}

/**
 * 创建模板
 */
export const createTemplateApi = (data: {
  name: string
  description?: string
  category?: string
  tags?: string[]
  graph: any
  is_public?: boolean
}) => {
  return request.post<IResponse<{ id: number }>>({
    url: '/workflow/templates',
    data
  })
}

/**
 * 从工作流创建模板
 */
export const createTemplateFromWorkflowApi = (data: {
  workflow_id: number
  name: string
  description?: string
  category?: string
  tags?: string[]
  is_public?: boolean
}) => {
  return request.post<IResponse<{ id: number }>>({
    url: '/workflow/templates/from-workflow',
    data
  })
}

/**
 * 使用模板创建工作流
 */
export const useTemplateApi = (templateId: number, workflowName: string) => {
  return request.post<IResponse<{ workflow_id: number }>>({
    url: `/workflow/templates/${templateId}/use`,
    data: { workflow_name: workflowName }
  })
}

/**
 * 删除模板
 */
export const deleteTemplateApi = (templateId: number) => {
  return request.delete<IResponse<null>>({
    url: `/workflow/templates/${templateId}`
  })
}

/**
 * 点赞模板
 */
export const likeTemplateApi = (templateId: number) => {
  return request.post<IResponse<{ is_liked: boolean }>>({
    url: `/workflow/templates/${templateId}/like`
  })
}

/**
 * 添加评论
 */
export const addTemplateReviewApi = (templateId: number, rating: number, content?: string) => {
  return request.post<IResponse<{ id: number }>>({
    url: `/workflow/templates/${templateId}/review`,
    data: { rating, content }
  })
}
