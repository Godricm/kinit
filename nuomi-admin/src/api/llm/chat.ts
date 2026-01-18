import request from '@/config/axios'
import { useAuthStoreWithOut } from '@/store/modules/auth'

// ==================== v2.0 新增类型定义 ====================

export type MessageRole = 'user' | 'assistant' | 'system' | 'tool'
export type ConversationMode = 'chat' | 'agent' | 'workflow' | 'completion'
export type FeedbackRating = 'like' | 'dislike'

// 消息接口
export interface ChatMessage {
  role: MessageRole
  content: string
  id?: number
  uuid?: string
  create_datetime?: string
  // v2.0 新增字段
  feedback_rating?: FeedbackRating | null
  feedback_content?: string | null
  agent_based?: number
  status?: string
  error?: string
  message_tokens?: number
  answer_tokens?: number
  total_price?: number
}

// 聊天请求
export interface ChatRequest {
  conversation_id?: number
  app_id: number
  message: string
  system_prompt?: string
  stream?: boolean
  temperature?: number
  max_tokens?: number
}

// 聊天响应
export interface ChatResponse {
  conversation_id: number
  message_id: number
  content: string
  finish_reason: string
  token_count?: number
  // v2.0 新增
  conversation_uuid?: string
  message_uuid?: string
  usage?: {
    prompt_tokens: number
    completion_tokens: number
    total_tokens: number
    latency_ms?: number
  }
  // RAG 引用来源
  sources?: Array<{
    dataset_name: string
    document_name: string
    score: number
    content: string
  }>
}

// 对话接口（v2.0 升级）
export interface Conversation {
  id: number
  uuid: string
  app_id: number
  user_id: number
  title: string
  last_message_id: number | null
  create_datetime: string
  update_datetime: string
  messages?: ChatMessage[]
  // v2.0 新增字段
  mode?: ConversationMode
  from_source?: string
  model_provider?: string
  model_id?: string
  summary?: string
  dialogue_count?: number
  is_pinned?: number
  status?: string
}

// Agent 思考链
export interface AgentThought {
  id: number
  message_id: string
  position: number
  thought?: string
  tool?: string
  tool_input?: any
  observation?: string
  tool_invoke_latency?: number
  prompt_tokens?: number
  completion_tokens?: number
  create_datetime?: string
}

// 消息反馈
export interface MessageFeedback {
  rating: FeedbackRating
  content?: string
}

// 消息注释
export interface MessageAnnotation {
  id?: number
  message_id?: string
  question?: string
  content: string
  hit_count?: number
  account_id?: number
  create_datetime?: string
}

// SSE 事件类型（v2.0）
export enum SSEEventType {
  MESSAGE = 'message',
  MESSAGE_END = 'message_end',
  MESSAGE_REPLACE = 'message_replace',
  AGENT_THOUGHT = 'agent_thought',
  AGENT_MESSAGE = 'agent_message',
  TOOL_CALL = 'tool_call',
  TOOL_CALL_END = 'tool_call_end',
  ERROR = 'error',
  PING = 'ping',
  DONE = 'done',
  RETRIEVER_RESOURCES = 'retriever_resources',
  MESSAGE_FILE = 'message_file',
  TOKEN_USAGE = 'token_usage'
}

// SSE 事件数据
export interface SSEEvent {
  event: SSEEventType
  data: any
  conversation_id?: string
  message_id?: string
  created_at?: number
}

// ==================== API 接口 ====================

// 发送聊天消息（JSON格式）
export const chatJsonApi = (data: ChatRequest): Promise<IResponse<ChatResponse>> => {
  return request.post({ url: '/llm/chat', data })
}

// 发送聊天消息（SSE流式）
export const chatStreamApi = (data: ChatRequest): Promise<Response> => {
  const authStore = useAuthStoreWithOut()
  const token = authStore.getToken

  return fetch(`${import.meta.env.VITE_API_BASE_URL || ''}/api/llm/chat/stream`, {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
      Authorization: token
    },
    body: JSON.stringify(data)
  })
}

// 兼容旧版本（默认使用JSON）
export const chatApi = chatJsonApi

// 创建对话（v2.0 升级）
export const createConversationApi = (data: {
  app_id: number
  title: string
  mode?: ConversationMode
  from_source?: string
  model_provider?: string
  model_id?: string
}): Promise<IResponse<Conversation>> => {
  return request.post({ url: '/llm/conversations', data })
}

// 获取对话列表
export const getConversationListApi = (params: any): Promise<IResponse<Conversation[]>> => {
  return request.get({ url: '/llm/conversations', params })
}

// 获取对话详情（包含消息列表，支持分页）
export const getConversationApi = (
  dataId: number,
  params?: { limit?: number; before_id?: number }
): Promise<IResponse<Conversation & { has_more_messages?: boolean }>> => {
  return request.get({ url: `/llm/conversations/${dataId}`, params })
}

// 获取对话消息列表
export const getConversationMessagesApi = (
  conversationId: number
): Promise<IResponse<ChatMessage[]>> => {
  return request.get({ url: `/llm/conversations/${conversationId}` })
}

// 删除对话
export const delConversationApi = (data: { ids: number[] }): Promise<IResponse> => {
  return request.delete({ url: '/llm/conversations', data })
}

// 重命名对话
export const renameConversationApi = (
  conversationId: number,
  title: string
): Promise<IResponse> => {
  return request.put({
    url: `/llm/conversations/${conversationId}`,
    data: { title }
  })
}

// ==================== v2.0 新增 API ====================

// 置顶/取消置顶对话
export const pinConversationApi = (
  conversationId: number,
  isPinned: boolean
): Promise<IResponse> => {
  return request.put({
    url: `/llm/conversations/${conversationId}/pin`,
    data: { is_pinned: isPinned }
  })
}

// 添加消息反馈
export const addMessageFeedbackApi = (
  messageId: number,
  feedback: MessageFeedback
): Promise<IResponse> => {
  return request.post({ url: `/llm/messages/${messageId}/feedback`, data: feedback })
}

// 添加消息注释
export const addMessageAnnotationApi = (
  messageId: number,
  annotation: MessageAnnotation
): Promise<IResponse<MessageAnnotation>> => {
  return request.post({ url: `/llm/messages/${messageId}/annotation`, data: annotation })
}

// 获取应用的注释列表
export const getAnnotationsApi = (params: {
  app_id: number
  limit?: number
  offset?: number
}): Promise<IResponse<MessageAnnotation[]>> => {
  return request.get({ url: '/llm/annotations', params })
}

// 删除注释
export const deleteAnnotationApi = (annotationId: number): Promise<IResponse> => {
  return request.delete({ url: `/llm/annotations/${annotationId}` })
}

// ==================== 消息操作 API ====================

// 更新消息内容
export const updateMessageApi = (
  messageId: number | string,
  data: { content: string }
): Promise<IResponse> => {
  return request.put({ url: `/llm/messages/${messageId}`, data })
}

// 删除消息
export const deleteMessageApi = (messageId: number | string): Promise<IResponse> => {
  return request.delete({ url: `/llm/messages/${messageId}` })
}
