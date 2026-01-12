import { ref, onUnmounted, Ref } from 'vue'
import { useAuthStoreWithOut } from '@/store/modules/auth'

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

export interface SSEMessage {
  event: string
  data: string
}

export interface SSEOptions {
  onMessage?: (message: SSEMessage) => void
  onError?: (error: Event) => void
  onOpen?: () => void
  onClose?: () => void
}

/**
 * SSE 流式响应 Hook
 * 注意：EventSource 不支持自定义 headers，所以需要将 token 放在 URL 参数中
 * 或者使用 fetch + ReadableStream 的方式
 */
export function useSSE(url: string, options: SSEOptions = {}) {
  const eventSource: Ref<EventSource | null> = ref(null)
  const isConnected = ref(false)
  const error = ref<Error | null>(null)

  const connect = () => {
    try {
      // EventSource 不支持自定义 headers，需要通过 URL 参数传递 token
      // 或者使用 fetch API + ReadableStream
      const authStore = useAuthStoreWithOut()
      const token = authStore.getToken

      // 构建带 token 的 URL（如果后端支持从 query 参数读取 token）
      let finalUrl = url
      if (token && !url.includes('token=')) {
        const separator = url.includes('?') ? '&' : '?'
        finalUrl = `${url}${separator}token=${encodeURIComponent(token)}`
      }

      const es = new EventSource(finalUrl)
      eventSource.value = es

      es.onopen = () => {
        isConnected.value = true
        options.onOpen?.()
      }

      es.onmessage = (event: MessageEvent) => {
        try {
          const data = JSON.parse(event.data)
          options.onMessage?.({
            event: 'message',
            data: event.data
          })
        } catch (e) {
          options.onMessage?.({
            event: 'message',
            data: event.data
          })
        }
      }

      // 监听自定义事件（v2.0 新增事件类型）
      Object.values(SSEEventType).forEach((eventType) => {
        es.addEventListener(eventType, (event: MessageEvent) => {
          options.onMessage?.({
            event: eventType,
            data: event.data
          })
        })
      })

      es.onerror = (event: Event) => {
        options.onError?.(event)
        error.value = new Error('SSE connection error')
      }
    } catch (err) {
      error.value = err as Error
      options.onError?.(err as Event)
    }
  }

  const disconnect = () => {
    if (eventSource.value) {
      eventSource.value.close()
      eventSource.value = null
      isConnected.value = false
      options.onClose?.()
    }
  }

  onUnmounted(() => {
    disconnect()
  })

  return {
    connect,
    disconnect,
    isConnected,
    error
  }
}

/**
 * 使用 Fetch API 实现 SSE（支持自定义 headers）v2.0 升级版
 * 这是一个更灵活的方案，支持 Bearer token 和所有新事件类型
 */
export async function* fetchSSE(url: string, options: RequestInit = {}) {
  const authStore = useAuthStoreWithOut()
  const token = authStore.getToken
  const tokenKey = authStore.getTokenKey || 'Authorization'

  const headers = new Headers(options.headers)
  if (token && !headers.has(tokenKey)) {
    headers.set(tokenKey, token)
  }
  headers.set('Accept', 'text/event-stream')
  headers.set('Content-Type', 'application/json')

  // 获取 base URL，与 axios 保持一致
  const baseURL = '/api'
  const finalUrl = url.startsWith('http') ? url : `${baseURL}${url}`

  const response = await fetch(finalUrl, {
    ...options,
    method: options.method || 'POST',
    headers
  })

  if (!response.ok) {
    const errorText = await response.text()
    throw new Error(`HTTP error! status: ${response.status}, message: ${errorText}`)
  }

  const reader = response.body?.getReader()
  const decoder = new TextDecoder()

  if (!reader) {
    throw new Error('No reader available')
  }

  let buffer = ''
  let currentEvent = SSEEventType.MESSAGE

  try {
    while (true) {
      const { done, value } = await reader.read()

      if (done) {
        break
      }

      buffer += decoder.decode(value, { stream: true })
      const lines = buffer.split('\n')
      buffer = lines.pop() || ''

      for (const line of lines) {
        const trimmedLine = line.trim()

        if (trimmedLine.startsWith('event: ')) {
          currentEvent = trimmedLine.slice(7).trim() as SSEEventType
        } else if (trimmedLine.startsWith('data: ')) {
          const data = trimmedLine.slice(6)
          if (data === '[DONE]') {
            return
          }
          yield { type: currentEvent, value: data }
        } else if (trimmedLine === '') {
          // 空行表示事件结束，重置 event 类型
          currentEvent = SSEEventType.MESSAGE
          continue
        }
      }
    }

    // 处理剩余的 buffer
    if (buffer.trim()) {
      const trimmedLine = buffer.trim()
      if (trimmedLine.startsWith('data: ')) {
        const data = trimmedLine.slice(6)
        yield { type: currentEvent, value: data }
      }
    }
  } finally {
    reader.releaseLock()
  }
}

/**
 * 解析 SSE 事件数据
 * v2.0 新增：支持所有新事件类型的解析
 */
export function parseSSEEvent(type: string, data: string): any {
  try {
    const parsed = JSON.parse(data)

    switch (type) {
      case SSEEventType.MESSAGE:
        return {
          type: 'message',
          content: parsed.data?.content || parsed.content || '',
          conversation_id: parsed.conversation_id,
          message_id: parsed.message_id
        }

      case SSEEventType.MESSAGE_END:
        return {
          type: 'message_end',
          usage: parsed.data?.usage || parsed.usage,
          conversation_id: parsed.conversation_id,
          message_id: parsed.message_id
        }

      case SSEEventType.AGENT_THOUGHT:
        return {
          type: 'agent_thought',
          thought: parsed.data?.thought,
          position: parsed.data?.position,
          tool: parsed.data?.tool,
          tool_input: parsed.data?.tool_input,
          observation: parsed.data?.observation
        }

      case SSEEventType.TOOL_CALL:
        return {
          type: 'tool_call',
          tool_name: parsed.data?.tool_name,
          tool_input: parsed.data?.tool_input
        }

      case SSEEventType.TOOL_CALL_END:
        return {
          type: 'tool_call_end',
          tool_name: parsed.data?.tool_name,
          tool_output: parsed.data?.tool_output,
          latency: parsed.data?.latency
        }

      case SSEEventType.TOKEN_USAGE:
        return {
          type: 'token_usage',
          prompt_tokens: parsed.data?.prompt_tokens,
          completion_tokens: parsed.data?.completion_tokens,
          total_tokens: parsed.data?.total_tokens
        }

      case SSEEventType.ERROR:
        return {
          type: 'error',
          error: parsed.data?.error || parsed.error,
          error_code: parsed.data?.error_code
        }

      case SSEEventType.DONE:
        return {
          type: 'done',
          conversation_id: parsed.conversation_id,
          message_id: parsed.message_id
        }

      default:
        return {
          type,
          data: parsed.data || parsed
        }
    }
  } catch (e) {
    console.error('Failed to parse SSE event:', e)
    return {
      type,
      raw: data
    }
  }
}
