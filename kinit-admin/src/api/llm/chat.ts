import request from '@/config/axios'

export interface ChatMessage {
  role: 'user' | 'assistant' | 'system'
  content: string
  id?: number
  create_datetime?: string
}

export interface ChatRequest {
  conversation_id?: number
  app_id: number
  message: string
  system_prompt?: string
  stream?: boolean
  temperature?: number
  max_tokens?: number
}

export interface ChatResponse {
  conversation_id: number
  message_id: number
  content: string
  finish_reason: string
  token_count?: number
}

export interface Conversation {
  id: number
  app_id: number
  user_id: number
  title: string
  last_message_id: number | null
  create_datetime: string
  update_datetime: string
  messages?: ChatMessage[]
}

// 发送聊天消息（非流式）
export const chatApi = (data: ChatRequest): Promise<IResponse<ChatResponse>> => {
  return request.post({ url: '/llm/chat', data: { ...data, stream: false } })
}

// 创建对话
export const createConversationApi = (
  data: { app_id: number; title: string }
): Promise<IResponse<Conversation>> => {
  return request.post({ url: '/llm/conversations', data })
}

// 获取对话列表
export const getConversationListApi = (params: any): Promise<IResponse<Conversation[]>> => {
  return request.get({ url: '/llm/conversations', params })
}

// 获取对话详情
export const getConversationApi = (dataId: number): Promise<IResponse<Conversation>> => {
  return request.get({ url: `/llm/conversations/${dataId}` })
}

// 删除对话
export const delConversationApi = (data: { ids: number[] }): Promise<IResponse> => {
  return request.delete({ url: '/llm/conversations', data })
}
