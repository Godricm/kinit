/**
 * Agent 对话 API
 */
import request from '@/config/axios'

// Agent 类型
export interface AgentType {
  value: string
  label: string
  description: string
}

// Agent 对话请求
export interface AgentChatRequest {
  app_id: number
  conversation_id?: number
  message: string
  system_prompt?: string
  agent_type?: string
  tools?: string[]
  max_iterations?: number
}

// Agent 思考记录
export interface AgentThought {
  thought_id: string
  message_id: string
  conversation_id: string
  position: number
  thought: string
  tool_name?: string
  tool_input?: Record<string, any>
  observation?: string
  step_type: string
  iteration: number
  latency_ms: number
  tokens_used: number
}

// 工具信息
export interface ToolInfo {
  name: string
  label: string
  description: string
  category: string
  parameters: Array<{
    name: string
    type: string
    description: string
    required: boolean
    default?: any
  }>
}

// ==================== API 函数 ====================

/**
 * 获取支持的 Agent 类型
 */
export const getAgentTypesApi = () => {
  return request.get<AgentType[]>({ url: '/llm/agent/types' })
}

/**
 * 获取可用的工具列表
 */
export const getAvailableToolsApi = () => {
  return request.get<ToolInfo[]>({ url: '/llm/agent/tools' })
}

/**
 * 测试工具
 */
export const testAgentToolApi = (toolName: string, parameters: Record<string, any>) => {
  return request.post({ 
    url: '/llm/agent/test-tool', 
    data: { tool_name: toolName, parameters } 
  })
}

/**
 * 获取 Agent 调用统计
 */
export const getAgentStatisticsApi = () => {
  return request.get({ url: '/llm/agent/statistics' })
}

/**
 * Agent 对话（流式）
 * 
 * 使用 EventSource 接收 SSE 事件流
 */
export const createAgentChatEventSource = (
  request: AgentChatRequest,
  _token: string
): EventSource => {
  const params = new URLSearchParams()
  params.append('app_id', String(request.app_id))
  params.append('message', request.message)
  if (request.conversation_id) {
    params.append('conversation_id', String(request.conversation_id))
  }
  if (request.system_prompt) {
    params.append('system_prompt', request.system_prompt)
  }
  if (request.agent_type) {
    params.append('agent_type', request.agent_type)
  }
  if (request.tools) {
    params.append('tools', request.tools.join(','))
  }
  if (request.max_iterations) {
    params.append('max_iterations', String(request.max_iterations))
  }
  
  // 注意：实际使用时需要用 POST 请求，这里仅作示例
  // 建议使用 fetch API 配合 ReadableStream
  const url = `/api/llm/agent/chat?${params.toString()}`
  return new EventSource(url)
}

/**
 * Agent 对话（使用 fetch）
 * 
 * 推荐方式：使用 fetch API 发送 POST 请求并读取 SSE 流
 */
export async function* agentChatStream(
  chatRequest: AgentChatRequest,
  token: string
): AsyncGenerator<{ event: string; data: any }> {
  const response = await fetch('/api/llm/agent/chat', {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
      'Authorization': `Bearer ${token}`
    },
    body: JSON.stringify(chatRequest)
  })
  
  if (!response.ok) {
    throw new Error(`HTTP error! status: ${response.status}`)
  }
  
  const reader = response.body?.getReader()
  if (!reader) {
    throw new Error('Response body is not readable')
  }
  
  const decoder = new TextDecoder()
  let buffer = ''
  
  while (true) {
    const { done, value } = await reader.read()
    if (done) break
    
    buffer += decoder.decode(value, { stream: true })
    
    // 解析 SSE 事件
    const lines = buffer.split('\n')
    buffer = lines.pop() || ''
    
    let currentEvent = ''
    let currentData = ''
    
    for (const line of lines) {
      if (line.startsWith('event: ')) {
        currentEvent = line.slice(7)
      } else if (line.startsWith('data: ')) {
        currentData = line.slice(6)
      } else if (line === '' && currentEvent && currentData) {
        try {
          yield {
            event: currentEvent,
            data: JSON.parse(currentData)
          }
        } catch (e) {
          console.error('Failed to parse SSE data:', currentData)
        }
        currentEvent = ''
        currentData = ''
      }
    }
  }
}

