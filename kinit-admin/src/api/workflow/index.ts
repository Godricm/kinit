/**
 * 工作流 API
 */
import request from '@/config/axios'

// ========== 工作流管理 ==========

/**
 * 获取工作流列表
 */
export const getWorkflowListApi = (params: { status?: string; page?: number; limit?: number }) => {
  return request.get({ url: '/workflow/list', params })
}

/**
 * 创建工作流
 */
export const createWorkflowApi = (data: {
  name: string
  description?: string
  icon?: string
  draft_graph?: Record<string, any>
}) => {
  return request.post({ url: '/workflow', data })
}

/**
 * 获取工作流详情
 */
export const getWorkflowApi = (workflowId: number) => {
  return request.get({ url: `/workflow/${workflowId}` })
}

/**
 * 更新工作流
 */
export const updateWorkflowApi = (
  workflowId: number,
  data: {
    name?: string
    description?: string
    icon?: string
    draft_graph?: Record<string, any>
  }
) => {
  return request.put({ url: `/workflow/${workflowId}`, data })
}

/**
 * 保存草稿
 */
export const saveDraftApi = (workflowId: number, draft_graph: Record<string, any>) => {
  return request.put({ url: `/workflow/${workflowId}/draft`, data: draft_graph })
}

/**
 * 发布工作流
 */
export const publishWorkflowApi = (workflowId: number, change_message?: string) => {
  return request.post({ url: `/workflow/${workflowId}/publish`, data: { change_message } })
}

/**
 * 删除工作流
 */
export const deleteWorkflowApi = (workflowId: number) => {
  return request.delete({ url: `/workflow/${workflowId}` })
}

/**
 * 获取版本历史
 */
export const getWorkflowVersionsApi = (
  workflowId: number,
  params?: { page?: number; limit?: number }
) => {
  return request.get({ url: `/workflow/${workflowId}/versions`, params })
}

/**
 * 获取特定版本
 */
export const getWorkflowVersionApi = (workflowId: number, version: number) => {
  return request.get({ url: `/workflow/${workflowId}/versions/${version}` })
}

/**
 * 回滚到指定版本
 */
export const restoreWorkflowVersionApi = (workflowId: number, version: number) => {
  return request.post({ url: `/workflow/${workflowId}/versions/${version}/restore` })
}

// ========== 工作流执行 ==========

/**
 * 执行工作流
 */
export const runWorkflowApi = (workflowId: number, inputs?: Record<string, any>) => {
  return request.post({ url: `/workflow/${workflowId}/run`, data: { inputs } })
}

/**
 * 流式执行工作流（返回 fetch Response 用于 SSE）
 */
export const runWorkflowStreamApi = async (
  workflowId: number,
  inputs?: Record<string, any>
): Promise<Response> => {
  const token = localStorage.getItem('token') || ''
  return fetch(`/api/workflow/${workflowId}/run/stream`, {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
      Authorization: `Bearer ${token}`
    },
    body: JSON.stringify({ inputs })
  })
}

/**
 * 获取执行记录
 */
export const getWorkflowRunApi = (runId: string) => {
  return request.get({ url: `/workflow/run/${runId}` })
}

/**
 * 停止执行
 */
export const stopWorkflowRunApi = (runId: string) => {
  return request.post({ url: `/workflow/run/${runId}/stop` })
}

/**
 * 获取执行历史
 */
export const getWorkflowRunsApi = (
  workflowId: number,
  params?: { status?: string; page?: number; limit?: number }
) => {
  return request.get({ url: `/workflow/${workflowId}/runs`, params })
}

// ========== 类型定义 ==========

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
  viewport?: { x: number; y: number; zoom: number }
}

export interface Workflow {
  id: number
  uuid: string
  name: string
  description?: string
  icon?: string
  status: 'draft' | 'published' | 'archived'
  current_version: number
  draft_graph?: WorkflowGraph
  environment_vars?: Record<string, any>
  features?: Record<string, any>
  created_by: number
  create_datetime: string
  update_datetime: string
}

export interface WorkflowVersion {
  id: number
  version: number
  graph: WorkflowGraph
  change_message?: string
  is_current: boolean
  created_by: number
  created_at: string
}

export interface WorkflowRun {
  id: number
  uuid: string
  workflow_id: number
  workflow_version: number
  status: 'pending' | 'running' | 'succeeded' | 'failed' | 'stopped'
  inputs?: Record<string, any>
  outputs?: Record<string, any>
  error?: string
  elapsed_time?: number
  total_tokens: number
  total_steps: number
  trigger_type: string
  started_at?: string
  finished_at?: string
}

