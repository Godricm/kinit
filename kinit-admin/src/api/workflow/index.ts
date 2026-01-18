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
