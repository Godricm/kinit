<template>
  <div class="chat-panel">
    <!-- 消息列表 -->
    <ElScrollbar ref="scrollContainer" class="message-list" @scroll="handleScroll">
      <div class="message-container">
        <!-- 加载更多历史消息 -->
        <div v-if="hasMoreMessages && !isLoadingMessages" class="load-more-area">
          <div v-if="isLoadingMore" class="loading-more">
            <Icon icon="mdi:loading" :size="18" class="loading-icon" />
            <span>加载历史消息...</span>
          </div>
          <div v-else class="load-more-hint">
            <span>↑ 向上滚动加载更多</span>
          </div>
        </div>

        <!-- 加载中状态 -->
        <div v-if="isLoadingMessages" class="loading-messages">
          <div class="loading-content">
            <Icon icon="mdi:loading" :size="24" class="loading-icon" />
            <span>加载消息中...</span>
          </div>
        </div>

        <!-- 空状态 -->
        <div v-else-if="messages.length === 0 && !isSending" class="empty-messages">
          <div class="empty-icon">
            <Icon icon="mdi:chat-outline" :size="80" />
          </div>
          <h3 class="empty-title">开始新的对话</h3>
          <p class="empty-desc">输入消息开始与 AI 助手对话</p>
          <div v-if="app?.config?.opening_statement" class="opening-statement">
            <div class="statement-content">{{ app.config.opening_statement }}</div>
          </div>
        </div>

        <!-- 消息列表 -->
        <div
          v-for="(msg, index) in messages"
          :key="msg.id || `msg-${index}`"
          class="message-wrapper"
        >
          <!-- 用户消息 -->
          <div v-if="msg.role === 'user'" class="message user-message">
            <div class="message-avatar user-avatar">
              <Icon icon="mdi:account-circle" :size="32" />
            </div>
            <div class="message-content-wrapper">
              <!-- 编辑模式 -->
              <div v-if="editingMessageId === msg.id" class="message-edit-mode">
                <ElInput
                  v-model="editingContent"
                  type="textarea"
                  :autosize="{ minRows: 2, maxRows: 10 }"
                  placeholder="编辑消息..."
                  class="edit-textarea"
                />
                <div class="edit-actions">
                  <ElButton size="small" @click="cancelEdit">取消</ElButton>
                  <ElButton size="small" type="primary" @click="saveEdit(msg)">保存</ElButton>
                </div>
              </div>
              <!-- 正常显示模式 -->
              <div v-else class="message-content user-content">
                <div class="message-text">{{ msg.content }}</div>
                <div class="message-actions">
                  <ElButton
                    text
                    size="small"
                    class="action-btn"
                    @click="handleCopy(msg.content)"
                    title="复制"
                  >
                    <Icon icon="mdi:content-copy" :size="16" />
                  </ElButton>
                  <ElButton
                    text
                    size="small"
                    class="action-btn"
                    @click="handleEdit(msg)"
                    title="编辑"
                  >
                    <Icon icon="mdi:pencil" :size="16" />
                  </ElButton>
                  <ElButton
                    text
                    size="small"
                    class="action-btn delete-btn"
                    @click="handleDelete(msg)"
                    title="删除"
                  >
                    <Icon icon="mdi:delete" :size="16" />
                  </ElButton>
                </div>
              </div>
              <div class="message-time" v-if="msg.create_datetime">
                {{ formatTime(msg.create_datetime) }}
              </div>
            </div>
          </div>

          <!-- AI 消息 -->
          <div v-else-if="msg.role === 'assistant'" class="message assistant-message">
            <div class="message-avatar assistant-avatar">
              <Icon :icon="app?.icon || 'mdi:robot'" :size="32" />
            </div>
            <div class="message-content-wrapper">
              <!-- Agent 思考链 -->
              <AgentThought
                v-if="msg.thoughts && msg.thoughts.length > 0"
                :thoughts="msg.thoughts"
                :collapsed="true"
              />
              <div class="message-content assistant-content">
                <div class="message-text" v-html="formatMarkdown(msg.content)"></div>
                <div v-if="isStreaming && index === messages.length - 1" class="typing-indicator">
                  <span></span>
                  <span></span>
                  <span></span>
                </div>
                <div class="message-actions">
                  <ElButton
                    text
                    size="small"
                    class="action-btn"
                    @click="handleCopy(msg.content)"
                    title="复制"
                  >
                    <Icon icon="mdi:content-copy" :size="16" />
                  </ElButton>
                  <ElButton
                    text
                    size="small"
                    class="action-btn delete-btn"
                    @click="handleDelete(msg)"
                    title="删除"
                  >
                    <Icon icon="mdi:delete" :size="16" />
                  </ElButton>
                </div>
              </div>
              <div class="message-time" v-if="msg.create_datetime">
                {{ formatTime(msg.create_datetime) }}
              </div>
              <!-- RAG 引用来源 -->
              <div v-if="msg.sources && msg.sources.length > 0" class="rag-sources">
                <div class="sources-header" @click="toggleSources(msg.id)">
                  <Icon icon="mdi:file-document-outline" :size="14" />
                  <span>参考来源 ({{ msg.sources.length }})</span>
                  <Icon
                    :icon="msg.id !== undefined && expandedSources[msg.id] ? 'mdi:chevron-up' : 'mdi:chevron-down'"
                    :size="16"
                  />
                </div>
                <div v-show="msg.id !== undefined && expandedSources[msg.id]" class="sources-list">
                  <div v-for="(source, sIdx) in msg.sources" :key="sIdx" class="source-item">
                    <div class="source-meta">
                      <span class="source-dataset">{{ source.dataset_name }}</span>
                      <span class="source-divider">/</span>
                      <span class="source-doc">{{ source.document_name }}</span>
                      <span class="source-score">
                        相似度: {{ (source.score * 100).toFixed(1) }}%
                      </span>
                    </div>
                    <div class="source-content">{{ source.content }}...</div>
                  </div>
                </div>
              </div>
            </div>
          </div>
        </div>

        <!-- 加载中状态 -->
        <div v-if="isSending && messages.length > 0" class="message-wrapper">
          <div class="message assistant-message">
            <div class="message-avatar assistant-avatar">
              <Icon :icon="app?.icon || 'mdi:robot'" :size="32" />
            </div>
            <div class="message-content-wrapper">
              <div class="message-content assistant-content">
                <div class="typing-indicator">
                  <span></span>
                  <span></span>
                  <span></span>
                </div>
              </div>
            </div>
          </div>
        </div>
      </div>
    </ElScrollbar>

    <!-- 消息输入区 -->
    <div class="message-input-area">
      <!-- 未配置模型供应商提示 -->
      <div v-if="!hasConfiguredModel" class="no-model-warning">
        <div class="warning-content">
          <Icon icon="mdi:alert-circle-outline" :size="20" />
          <span>此应用尚未配置模型供应商，请前往</span>
          <ElButton link type="primary" @click="handleAppSettings">应用设置</ElButton>
          <span>进行配置</span>
        </div>
      </div>

      <!-- 输入框 -->
      <div v-else class="input-container">
        <div class="input-box" :class="{ 'input-disabled': isSending || isStreaming }">
          <ElInput
            ref="inputRef"
            v-model="inputMessage"
            type="textarea"
            :placeholder="isStreaming ? '正在生成中...' : '输入消息...'"
            :autosize="{ minRows: 1, maxRows: 6 }"
            :disabled="isSending || isStreaming"
            class="chat-input"
            @keydown="handleKeyDown"
            @focus="handleInputFocus"
          />
          <div class="input-actions">
            <ElButton
              type="primary"
              :disabled="!inputMessage.trim() || isSending || isStreaming"
              :loading="isSending"
              class="send-button"
              @click="sendMessage"
            >
              <template v-if="!isSending">
                <Icon icon="mdi:send" :size="18" />
              </template>
              <span v-if="!isSending">发送</span>
            </ElButton>
          </div>
        </div>
        <div class="input-footer">
          <span class="input-hint">
            <Icon icon="mdi:keyboard" :size="14" />
            Ctrl/Cmd + Enter 快速发送
          </span>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, computed, nextTick, watch, onMounted } from 'vue'
import { useRouter, useRoute } from 'vue-router'
import { ElMessage, ElMessageBox, ElScrollbar, ElInput, ElButton } from 'element-plus'
import { Icon } from '@/components/Icon'
import { useTagsViewStoreWithOut } from '@/store/modules/tagsView'
import {
  chatJsonApi,
  chatStreamApi,
  getConversationApi,
  updateMessageApi,
  deleteMessageApi,
  type ChatMessage as ApiChatMessage
} from '@/api/llm/chat'
import type { AppForm } from '@/api/llm/app'
import AgentThought from './AgentThought.vue'
import { useClipboard } from '@vueuse/core'
import hljs from 'highlight.js'
import 'highlight.js/styles/github-dark.css'

interface Props {
  appId: number
  conversationId: string
  app: AppForm | null
}

const props = defineProps<Props>()
const router = useRouter()
const route = useRoute()
const tagsViewStore = useTagsViewStoreWithOut()

// 应用设置
const handleAppSettings = () => {
  router.push(`/llm/app/${props.appId}/edit`)
}

interface RagSource {
  dataset_name: string
  document_name: string
  score: number
  content: string
}

interface AgentThoughtItem {
  thought_id: string
  position: number
  thought: string
  tool_name?: string
  tool_input?: Record<string, any>
  observation?: string
  step_type: string
  iteration: number
  latency_ms: number
}

interface ChatMessage {
  id?: string | number
  uuid?: string
  role: 'user' | 'assistant' | 'system' | 'tool'
  content: string
  create_datetime?: string
  status?: string
  error?: string
  sources?: RagSource[] // RAG 引用来源
  thoughts?: AgentThoughtItem[] // Agent 思考链
}

const messages = ref<ChatMessage[]>([])
const inputMessage = ref('')
const isSending = ref(false)
const isStreaming = ref(false)
const isLoadingMessages = ref(false)
const isLoadingMore = ref(false) // 加载更多消息中
const hasMoreMessages = ref(false) // 是否有更多历史消息
const scrollContainer = ref<any>(null)
const expandedSources = ref<Record<string | number, boolean>>({}) // RAG 引用来源展开状态
const MESSAGE_PAGE_SIZE = 20 // 每页消息数量

// 切换引用来源展开状态
const toggleSources = (messageId: string | number | undefined) => {
  if (messageId === undefined) return
  expandedSources.value[messageId] = !expandedSources.value[messageId]
}
const inputRef = ref<any>(null)

// 编辑功能相关
const editingMessageId = ref<string | number | null>(null)
const editingContent = ref('')

// 剪贴板功能
const { copy: copyToClipboard } = useClipboard()

// 检查是否已配置模型
const hasConfiguredModel = computed(() => {
  if (!props.app?.config) return false
  const config = props.app.config
  // 检查是否配置了模型供应商和模型ID
  return !!(config.provider_id && config.model_id)
})

// 格式化时间
const formatTime = (dateString?: string) => {
  if (!dateString) return ''
  const date = new Date(dateString)
  const now = new Date()
  const diff = now.getTime() - date.getTime()
  const minutes = Math.floor(diff / 60000)

  if (minutes < 1) return '刚刚'
  if (minutes < 60) return `${minutes}分钟前`
  if (minutes < 1440) return `${Math.floor(minutes / 60)}小时前`

  return date.toLocaleString('zh-CN', {
    month: 'short',
    day: 'numeric',
    hour: '2-digit',
    minute: '2-digit'
  })
}

// 简单的 Markdown 格式化（使用 highlight.js）
const formatMarkdown = (text: string) => {
  if (!text) return ''
  // 转义 HTML
  let html = text.replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;')

  // 代码块（带语言标识）
  html = html.replace(/```(\w+)?\n([\s\S]*?)```/g, (_match, language, code) => {
    const lang = language || 'plaintext'
    let highlightedCode = code
    try {
      if (hljs.getLanguage(lang)) {
        highlightedCode = hljs.highlight(code, { language: lang }).value
      } else {
        highlightedCode = hljs.highlightAuto(code).value
      }
    } catch (e) {
      console.error('代码高亮失败:', e)
      highlightedCode = code.replace(/</g, '&lt;').replace(/>/g, '&gt;')
    }
    return `<div class="code-block-wrapper">
      <div class="code-block-header">
        <span class="code-language">${lang}</span>
        <button class="copy-code-btn" onclick="copyCode(this)" data-code="${code
          .replace(/"/g, '&quot;')
          .replace(/'/g, '&#39;')}">
          <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
            <rect x="9" y="9" width="13" height="13" rx="2" ry="2"></rect>
            <path d="M5 15H4a2 2 0 0 1-2-2V4a2 2 0 0 1 2-2h9a2 2 0 0 1 2 2v1"></path>
          </svg>
          <span>复制</span>
        </button>
      </div>
      <pre><code class="hljs language-${lang}">${highlightedCode}</code></pre>
    </div>`
  })

  // 行内代码
  html = html.replace(/`([^`]+)`/g, '<code class="inline-code">$1</code>')
  // 粗体
  html = html.replace(/\*\*(.+?)\*\*/g, '<strong>$1</strong>')
  // 斜体
  html = html.replace(/\*(.+?)\*/g, '<em>$1</em>')
  // 链接
  html = html.replace(/\[([^\]]+)\]\(([^)]+)\)/g, '<a href="$2" target="_blank">$1</a>')
  // 换行
  html = html.replace(/\n/g, '<br>')

  return html
}

// 复制代码块（全局函数）
if (typeof window !== 'undefined') {
  ;(window as any).copyCode = async function (btn: HTMLButtonElement) {
    const code = btn.getAttribute('data-code') || ''
    const decodedCode = code.replace(/&quot;/g, '"').replace(/&#39;/g, "'")

    try {
      await navigator.clipboard.writeText(decodedCode)
      const originalText = btn.innerHTML
      btn.innerHTML = `<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
        <polyline points="20 6 9 17 4 12"></polyline>
      </svg>
      <span>已复制</span>`
      btn.classList.add('copied')

      setTimeout(() => {
        btn.innerHTML = originalText
        btn.classList.remove('copied')
      }, 2000)
    } catch (error) {
      console.error('复制失败:', error)
    }
  }
}

// 处理键盘事件
const handleKeyDown = (e: KeyboardEvent) => {
  // Ctrl/Cmd + Enter 发送
  if ((e.ctrlKey || e.metaKey) && e.key === 'Enter') {
    e.preventDefault()
    sendMessage()
  }
  // Enter 发送（Shift + Enter 换行）
  else if (e.key === 'Enter' && !e.shiftKey && !e.ctrlKey && !e.metaKey) {
    // 默认行为是换行，这里不做处理，让用户使用 Shift+Enter 换行
  }
}

// 滚动状态管理
const userScrolledUp = ref(false) // 用户是否向上滚动过
const SCROLL_THRESHOLD = 150 // 距离底部多少px内算作底部

// 检查是否在底部附近
const isNearBottom = (): boolean => {
  if (!scrollContainer.value) return true
  const scrollbarRef = scrollContainer.value.$refs?.wrapRef as HTMLElement
  if (!scrollbarRef) return true

  const distanceToBottom =
    scrollbarRef.scrollHeight - scrollbarRef.clientHeight - scrollbarRef.scrollTop
  return distanceToBottom <= SCROLL_THRESHOLD
}

// 输入框聚焦
const handleInputFocus = () => {
  // 聚焦时如果不在底部，滚动到底部
  if (!isNearBottom()) {
    scrollToBottom()
  }
}

// 处理滚动
const handleScroll = () => {
  // 检测用户是否在底部附近
  if (isNearBottom()) {
    // 用户在底部附近，恢复自动滚动
    userScrolledUp.value = false
  } else {
    // 用户向上滚动查看历史，标记为用户手动滚动
    userScrolledUp.value = true
  }

  // 检测是否滚动到顶部，加载更多历史消息
  const scrollbar = scrollContainer.value?.$refs?.wrapRef as HTMLElement
  if (scrollbar && scrollbar.scrollTop < 100 && hasMoreMessages.value && !isLoadingMore.value) {
    loadMoreMessages()
  }
}

// 复制消息
const handleCopy = async (content: string) => {
  try {
    await copyToClipboard(content)
    ElMessage.success('已复制到剪贴板')
  } catch (error) {
    ElMessage.error('复制失败')
  }
}

// 编辑消息
const handleEdit = (msg: ChatMessage) => {
  editingMessageId.value = msg.id || null
  editingContent.value = msg.content
}

// 取消编辑
const cancelEdit = () => {
  editingMessageId.value = null
  editingContent.value = ''
}

// 保存编辑
const saveEdit = async (msg: ChatMessage) => {
  if (!editingContent.value.trim()) {
    ElMessage.warning('消息内容不能为空')
    return
  }

  if (!msg.id) {
    ElMessage.warning('消息ID不存在，无法编辑')
    return
  }

  try {
    await updateMessageApi(msg.id, { content: editingContent.value })

    // 更新本地状态
    const messageIndex = messages.value.findIndex((m) => m.id === msg.id)
    if (messageIndex !== -1) {
      messages.value[messageIndex].content = editingContent.value
    }

    ElMessage.success('消息已更新')
    cancelEdit()
  } catch (error: any) {
    ElMessage.error(error.message || '更新消息失败')
  }
}

// 删除消息
const handleDelete = async (msg: ChatMessage) => {
  if (!msg.id) {
    ElMessage.warning('消息ID不存在，无法删除')
    return
  }

  try {
    await ElMessageBox.confirm('确定要删除这条消息吗？', '确认删除', {
      confirmButtonText: '删除',
      cancelButtonText: '取消',
      type: 'warning'
    })

    await deleteMessageApi(msg.id)

    // 删除本地状态
    const messageIndex = messages.value.findIndex((m) => m.id === msg.id)
    if (messageIndex !== -1) {
      messages.value.splice(messageIndex, 1)
    }

    ElMessage.success('消息已删除')
  } catch (error) {
    // 用户取消删除
    if (error !== 'cancel') {
      ElMessage.error('删除消息失败')
    }
  }
}

// 加载对话消息（初始加载最新消息）
const loadMessages = async () => {
  if (!props.conversationId) {
    messages.value = []
    hasMoreMessages.value = false
    return
  }

  isLoadingMessages.value = true
  try {
    const res = await getConversationApi(Number(props.conversationId), {
      limit: MESSAGE_PAGE_SIZE
    })
    if (res.code === 200 && res.data) {
      // 转换消息格式
      const conversationMessages = res.data.messages || []
      messages.value = conversationMessages.map((msg: ApiChatMessage) => ({
        id: msg.id,
        uuid: msg.uuid,
        role: msg.role,
        content: msg.content || '',
        create_datetime: msg.create_datetime,
        status: msg.status,
        error: msg.error
      }))
      hasMoreMessages.value = res.data.has_more_messages || false
      // 加载消息后重置滚动状态并强制滚动到底部
      userScrolledUp.value = false
      scrollToBottom(true)
    }
  } catch (error: any) {
    console.error('加载消息失败:', error)
    ElMessage.error(error.message || '加载消息失败')
  } finally {
    isLoadingMessages.value = false
  }
}

// 加载更多历史消息（向上滚动时触发）
const loadMoreMessages = async () => {
  if (!props.conversationId || isLoadingMore.value || !hasMoreMessages.value) {
    return
  }

  // 获取当前最早消息的 ID
  const firstMessage = messages.value[0]
  if (!firstMessage?.id) {
    return
  }

  isLoadingMore.value = true
  try {
    // 记录当前滚动位置
    const scrollbar = scrollContainer.value?.$refs?.wrapRef as HTMLElement
    const oldScrollHeight = scrollbar?.scrollHeight || 0

    const res = await getConversationApi(Number(props.conversationId), {
      limit: MESSAGE_PAGE_SIZE,
      before_id: Number(firstMessage.id)
    })

    if (res.code === 200 && res.data) {
      const olderMessages = (res.data.messages || []).map((msg: ApiChatMessage) => ({
        id: msg.id,
        uuid: msg.uuid,
        role: msg.role,
        content: msg.content || '',
        create_datetime: msg.create_datetime,
        status: msg.status,
        error: msg.error
      }))

      // 将旧消息插入到列表开头
      messages.value = [...olderMessages, ...messages.value]
      hasMoreMessages.value = res.data.has_more_messages || false

      // 保持滚动位置（防止跳动）
      nextTick(() => {
        if (scrollbar) {
          const newScrollHeight = scrollbar.scrollHeight
          scrollbar.scrollTop = newScrollHeight - oldScrollHeight
        }
      })
    }
  } catch (error: any) {
    console.error('加载更多消息失败:', error)
  } finally {
    isLoadingMore.value = false
  }
}

// 发送消息
const sendMessage = async () => {
  if (!inputMessage.value.trim() || isSending.value || isStreaming.value) {
    return
  }

  if (!props.conversationId) {
    ElMessage.warning('请先创建对话')
    return
  }

  const messageText = inputMessage.value.trim()
  inputMessage.value = ''

  // 添加用户消息到界面（立即显示）
  const userMessage: ChatMessage = {
    role: 'user',
    content: messageText,
    create_datetime: new Date().toISOString()
  }
  messages.value.push(userMessage)
  // 发送消息时强制滚动到底部
  userScrolledUp.value = false
  scrollToBottom(true)

  // 发送到后端
  isSending.value = true
  isStreaming.value = true

  try {
    // 检查应用模式：agent 模式使用 Agent API
    const appMode = props.app?.mode || 'chat'
    const responseMode = props.app?.config?.response_mode || 'json'
    console.log('[Chat] 应用模式:', appMode, '响应模式:', responseMode, '应用配置:', props.app?.config)

    if (appMode === 'agent') {
      // Agent 模式
      console.log('[Chat] 使用Agent模式发送消息')
      await sendAgentMessage(messageText)
      return
    }

    if (responseMode === 'sse') {
      // SSE流式响应
      console.log('[Chat] 使用SSE模式发送消息')
      const response = await chatStreamApi({
        conversation_id: Number(props.conversationId),
        app_id: props.appId,
        message: messageText
      })
      console.log('[Chat] SSE响应状态:', response.status, response.ok)

      if (!response.ok) {
        throw new Error('请求失败')
      }

      // 创建助手消息占位
      const assistantMessage: ChatMessage = {
        role: 'assistant',
        content: '',
        create_datetime: new Date().toISOString(),
        status: 'normal'
      }
      messages.value.push(assistantMessage)
      const assistantIndex = messages.value.length - 1

      // 读取SSE流 - 标准SSE解析方式
      const reader = response.body?.getReader()
      const decoder = new TextDecoder()

      if (!reader) {
        throw new Error('无法创建流读取器')
      }

      let buffer = ''

      try {
        while (true) {
          const { done, value } = await reader.read()

          if (done) {
            // 处理剩余的buffer
            if (buffer.trim()) {
              const events = buffer.split('\n\n')
              for (const event of events) {
                if (!event.trim()) continue
                const lines = event.split('\n')
                for (const line of lines) {
                  if (line.startsWith('data: ')) {
                    try {
                      const data = JSON.parse(line.slice(6).trim())
                      if (data.event === 'message' && data.data?.content) {
                        messages.value[assistantIndex].content += data.data.content
                      }
                    } catch (e) {
                      // 忽略
                    }
                  }
                }
              }
            }
            break
          }

          // 解码并累积到buffer
          buffer += decoder.decode(value, { stream: true })

          // SSE事件以\n\n分隔，处理完整的事件
          let eventEnd
          while ((eventEnd = buffer.indexOf('\n\n')) >= 0) {
            const eventText = buffer.substring(0, eventEnd)
            buffer = buffer.substring(eventEnd + 2)

            if (!eventText.trim()) continue

            // 解析事件：查找data:行
            const lines = eventText.split('\n')
            for (const line of lines) {
              if (line.startsWith('data: ')) {
                try {
                  const jsonStr = line.slice(6).trim()
                  if (!jsonStr) continue

                  const data = JSON.parse(jsonStr)

                  if (data.event === 'message' && data.data?.content) {
                    // 直接追加内容,不需要重新赋值整个数组
                    messages.value[assistantIndex].content += data.data.content
                    // 使用 requestAnimationFrame 批量更新UI
                    requestAnimationFrame(() => {
                      scrollToBottom()
                    })
                  } else if (data.event === 'message_end') {
                    if (data.message_id) {
                      messages.value[assistantIndex].uuid = data.message_id
                    }
                  } else if (data.event === 'done') {
                    // 完成
                  } else if (data.event === 'error') {
                    throw new Error(data.data?.error || '未知错误')
                  }
                } catch (e) {
                  if (!(e instanceof SyntaxError)) {
                    console.error('[SSE] 处理错误:', e)
                  }
                }
              }
            }
          }
        }
      } finally {
        isStreaming.value = false
        reader.releaseLock()
      }
    } else {
      // JSON格式响应
      const res = await chatJsonApi({
        conversation_id: Number(props.conversationId),
        app_id: props.appId,
        message: messageText
      })

      if (res.code === 200 && res.data) {
        // 添加 AI 回复
        const assistantMessage: ChatMessage = {
          id: res.data.message_id,
          role: 'assistant',
          content: res.data.content || '抱歉，没有收到回复',
          create_datetime: new Date().toISOString(),
          status: 'normal',
          sources: res.data.sources || [] // RAG 引用来源
        }
        messages.value.push(assistantMessage)
        // 收到回复时强制滚动到底部
        userScrolledUp.value = false
        scrollToBottom(true)
      } else {
        throw new Error(res.message || '发送失败')
      }
    }
  } catch (error: any) {
    console.error('发送消息失败:', error)
    ElMessage.error(error.message || '发送消息失败，请稍后重试')

    // 移除用户消息（如果发送失败）
    const lastUserIndex = messages.value.findIndex(
      (msg, index) => msg.role === 'user' && index === messages.value.length - 2
    )
    if (lastUserIndex !== -1) {
      messages.value.splice(lastUserIndex, 1)
    }
  } finally {
    isSending.value = false
    isStreaming.value = false

    // 重新聚焦输入框
    nextTick(() => {
      inputRef.value?.focus()
    })
  }
}

// Agent 模式消息发送
const sendAgentMessage = async (messageText: string) => {
  try {
    const agentType = props.app?.config?.agent_type || 'react'
    const toolIds = props.app?.config?.tool_ids || []
    
    // 发送到 Agent API
    const response = await fetch('/api/llm/agent/chat', {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
        'Authorization': `Bearer ${localStorage.getItem('token') || ''}`
      },
      body: JSON.stringify({
        conversation_id: Number(props.conversationId),
        app_id: props.appId,
        message: messageText,
        agent_type: agentType,
        tool_ids: toolIds
      })
    })
    
    if (!response.ok) {
      throw new Error('Agent请求失败')
    }
    
    // 创建助手消息占位
    const assistantMessage: ChatMessage = {
      role: 'assistant',
      content: '',
      create_datetime: new Date().toISOString(),
      status: 'normal',
      thoughts: []
    }
    messages.value.push(assistantMessage)
    const assistantIndex = messages.value.length - 1
    
    // 读取 SSE 流
    const reader = response.body?.getReader()
    const decoder = new TextDecoder()
    
    if (!reader) {
      throw new Error('无法创建流读取器')
    }
    
    let buffer = ''
    
    try {
      while (true) {
        const { done, value } = await reader.read()
        
        if (done) break
        
        buffer += decoder.decode(value, { stream: true })
        
        let eventEnd
        while ((eventEnd = buffer.indexOf('\n\n')) >= 0) {
          const eventText = buffer.substring(0, eventEnd)
          buffer = buffer.substring(eventEnd + 2)
          
          if (!eventText.trim()) continue
          
          const lines = eventText.split('\n')
          for (const line of lines) {
            if (line.startsWith('data: ')) {
              try {
                const data = JSON.parse(line.slice(6).trim())
                
                if (data.event === 'agent_thought') {
                  // 收到思考链事件
                  const thought: AgentThoughtItem = {
                    thought_id: data.data.thought_id || `thought-${Date.now()}`,
                    position: data.data.position || 0,
                    thought: data.data.thought || '',
                    tool_name: data.data.tool_name,
                    tool_input: data.data.tool_input,
                    observation: data.data.observation,
                    step_type: data.data.step_type || 'thought',
                    iteration: data.data.iteration || 1,
                    latency_ms: data.data.latency_ms || 0
                  }
                  if (!messages.value[assistantIndex].thoughts) {
                    messages.value[assistantIndex].thoughts = []
                  }
                  messages.value[assistantIndex].thoughts!.push(thought)
                } else if (data.event === 'message') {
                  // 流式内容
                  if (data.data?.content) {
                    messages.value[assistantIndex].content += data.data.content
                    requestAnimationFrame(() => {
                      scrollToBottom()
                    })
                  }
                } else if (data.event === 'message_end') {
                  if (data.message_id) {
                    messages.value[assistantIndex].uuid = data.message_id
                  }
                } else if (data.event === 'error') {
                  throw new Error(data.data?.error || 'Agent执行错误')
                }
              } catch (e) {
                if (!(e instanceof SyntaxError)) {
                  console.error('[Agent SSE] 处理错误:', e)
                }
              }
            }
          }
        }
      }
    } finally {
      reader.releaseLock()
    }
  } catch (error: any) {
    console.error('[Agent] 消息发送失败:', error)
    ElMessage.error(`Agent执行失败: ${error.message || '未知错误'}`)
    
    // 移除用户消息
    const lastUserIndex = messages.value.findIndex(
      (msg, index) => msg.role === 'user' && index === messages.value.length - 2
    )
    if (lastUserIndex !== -1) {
      messages.value.splice(lastUserIndex, 1)
    }
  } finally {
    isSending.value = false
    isStreaming.value = false
    
    nextTick(() => {
      inputRef.value?.focus()
    })
  }
}

// 滚动到底部
const scrollToBottom = (force = false) => {
  // 如果用户向上滚动过且不是强制滚动，则不自动滚动
  if (userScrolledUp.value && !force) {
    return
  }

  nextTick(() => {
    if (scrollContainer.value) {
      const scrollbarRef = scrollContainer.value.$refs?.wrapRef as HTMLElement
      if (scrollbarRef) {
        scrollbarRef.scrollTo({
          top: scrollbarRef.scrollHeight,
          behavior: 'smooth'
        })
      }
    }
  })
}

// 监听消息变化，智能自动滚动
watch(
  () => messages.value.length,
  () => {
    // 只有在用户没有向上滚动时才自动滚动
    scrollToBottom()
  }
)

// 监听消息内容变化（流式更新时）
watch(
  () => messages.value,
  () => {
    // 流式更新时，如果用户在底部，自动滚动
    if (isNearBottom() || !userScrolledUp.value) {
      scrollToBottom()
    }
  },
  { deep: true }
)

// 监听 conversationId 变化，加载消息
watch(
  () => props.conversationId,
  (newId) => {
    if (newId) {
      // 切换对话时重置滚动状态
      userScrolledUp.value = false
      loadMessages()
    } else {
      messages.value = []
      userScrolledUp.value = false
    }
  },
  { immediate: true }
)

// 组件挂载后聚焦输入框
onMounted(() => {
  if (props.conversationId) {
    loadMessages()
  }
  nextTick(() => {
    inputRef.value?.focus()
  })
})

// 更新页面标题和标签页标题
watch(
  () => props.app,
  (newApp) => {
    if (newApp) {
      const title = `${newApp.name} - 对话`
      // 更新浏览器标签页标题
      document.title = title
      // 更新标签页视图标题
      tagsViewStore.setTitle(title, route.path)
    }
  },
  { immediate: true }
)
</script>

<style scoped lang="less">
.chat-panel {
  flex: 1;
  display: flex;
  flex-direction: column;
  overflow: hidden;
  background: #f5f5f5;
  position: relative;

  .message-list {
    flex: 1;
    overflow: hidden;
    background: #fafafa;
    min-height: 0; // 确保 flex 子元素可以收缩

    :deep(.el-scrollbar) {
      height: 100%;
    }

    :deep(.el-scrollbar__wrap) {
      overflow-x: hidden;
      overflow-y: auto;
      height: 100%;
    }

    .message-container {
      padding: 24px 0;
      max-width: 900px;
      margin: 0 auto;

      // 空状态
      // 加载更多历史消息区域
      .load-more-area {
        display: flex;
        align-items: center;
        justify-content: center;
        padding: 12px 24px;

        .loading-more,
        .load-more-hint {
          display: flex;
          align-items: center;
          gap: 8px;
          font-size: 12px;
          color: var(--el-text-color-placeholder);

          .loading-icon {
            animation: rotate 1s linear infinite;
          }
        }

        .load-more-hint {
          cursor: default;
          opacity: 0.6;
        }
      }

      .loading-messages {
        display: flex;
        align-items: center;
        justify-content: center;
        padding: 60px 24px;

        .loading-content {
          display: flex;
          align-items: center;
          gap: 12px;
          color: var(--el-text-color-secondary);
          font-size: 14px;

          .loading-icon {
            animation: rotate 1s linear infinite;
          }
        }
      }

      .empty-messages {
        display: flex;
        flex-direction: column;
        align-items: center;
        justify-content: center;
        padding: 80px 24px;
        text-align: center;

        .empty-icon {
          color: var(--el-color-primary);
          opacity: 0.6;
          margin-bottom: 24px;
        }

        .empty-title {
          margin: 0 0 8px 0;
          font-size: 20px;
          font-weight: 600;
          color: var(--el-text-color-primary);
        }

        .empty-desc {
          margin: 0 0 32px 0;
          font-size: 14px;
          color: var(--el-text-color-secondary);
        }

        .opening-statement {
          max-width: 600px;
          margin-top: 24px;
          padding: 20px 24px;
          background: var(--el-bg-color);
          border-radius: 12px;
          border: 1px solid var(--el-border-color-lighter);

          .statement-content {
            font-size: 14px;
            line-height: 1.8;
            color: var(--el-text-color-regular);
            white-space: pre-wrap;
          }
        }
      }

      // 消息项
      .message-wrapper {
        margin-bottom: 32px;
        padding: 0 24px;

        &:last-child {
          margin-bottom: 16px;
        }
      }

      .message {
        display: flex;
        gap: 12px;
        align-items: flex-start;

        &.user-message {
          flex-direction: row-reverse;

          .message-content-wrapper {
            align-items: flex-end;
          }

          .user-content {
            background: var(--el-color-primary);
            color: #ffffff;
            border-radius: 18px 18px 4px 18px;
          }

          .user-avatar {
            color: var(--el-color-primary);
          }
        }

        &.assistant-message {
          .message-content-wrapper {
            align-items: flex-start;
          }

          .assistant-content {
            background: #ffffff;
            border: 1px solid var(--el-border-color-lighter);
            border-radius: 18px 18px 18px 4px;
          }

          .assistant-avatar {
            color: var(--el-color-primary);
          }
        }

        .message-avatar {
          flex-shrink: 0;
          width: 32px;
          height: 32px;
          display: flex;
          align-items: center;
          justify-content: center;
          border-radius: 50%;
          background: var(--el-fill-color-light);
        }

        .message-content-wrapper {
          flex: 1;
          display: flex;
          flex-direction: column;
          max-width: 75%;
          min-width: 0;
        }

        .message-content {
          padding: 12px 16px;
          word-wrap: break-word;
          position: relative;

          .message-text {
            font-size: 15px;
            line-height: 1.7;
            color: inherit;

            :deep(code) {
              background: rgba(0, 0, 0, 0.1);
              padding: 2px 6px;
              border-radius: 4px;
              font-family: 'Monaco', 'Menlo', 'Ubuntu Mono', monospace;
              font-size: 0.9em;
            }

            :deep(.inline-code) {
              background: rgba(0, 0, 0, 0.08);
              padding: 2px 6px;
              border-radius: 4px;
              font-family: 'Monaco', 'Menlo', 'Ubuntu Mono', monospace;
              font-size: 0.9em;
              color: #c7254e;
            }

            // 代码块容器
            :deep(.code-block-wrapper) {
              margin: 12px 0;
              border-radius: 8px;
              overflow: hidden;
              background: #1e1e1e;
              border: 1px solid rgba(0, 0, 0, 0.1);

              .code-block-header {
                display: flex;
                justify-content: space-between;
                align-items: center;
                padding: 8px 12px;
                background: #2d2d2d;
                border-bottom: 1px solid rgba(255, 255, 255, 0.1);

                .code-language {
                  font-size: 12px;
                  color: #888;
                  text-transform: uppercase;
                  font-weight: 600;
                }

                .copy-code-btn {
                  display: flex;
                  align-items: center;
                  gap: 4px;
                  padding: 4px 8px;
                  background: rgba(255, 255, 255, 0.1);
                  border: none;
                  border-radius: 4px;
                  color: #ddd;
                  font-size: 12px;
                  cursor: pointer;
                  transition: all 0.2s;

                  &:hover {
                    background: rgba(255, 255, 255, 0.15);
                    color: #fff;
                  }

                  &.copied {
                    background: rgba(76, 175, 80, 0.3);
                    color: #4caf50;
                  }

                  svg {
                    flex-shrink: 0;
                  }
                }
              }
            }

            :deep(pre) {
              background: #1e1e1e;
              padding: 12px;
              border-radius: 0;
              overflow-x: auto;
              margin: 0;

              code {
                background: transparent;
                padding: 0;
                color: #d4d4d4;
                font-family: 'Monaco', 'Menlo', 'Ubuntu Mono', 'Courier New', monospace;
                font-size: 13px;
                line-height: 1.6;
                display: block;

                &.hljs {
                  background: transparent;
                }
              }
            }

            :deep(a) {
              color: var(--el-color-primary);
              text-decoration: none;

              &:hover {
                text-decoration: underline;
              }
            }

            :deep(strong) {
              font-weight: 600;
            }

            :deep(em) {
              font-style: italic;
            }
          }

          // 打字指示器
          .typing-indicator {
            display: flex;
            gap: 4px;
            padding: 8px 0;

            span {
              width: 8px;
              height: 8px;
              border-radius: 50%;
              background: var(--el-text-color-secondary);
              animation: typing 1.4s infinite ease-in-out;

              &:nth-child(1) {
                animation-delay: 0s;
              }

              &:nth-child(2) {
                animation-delay: 0.2s;
              }

              &:nth-child(3) {
                animation-delay: 0.4s;
              }
            }
          }

          // 消息操作按钮
          .message-actions {
            display: flex;
            gap: 4px;
            margin-top: 8px;
            opacity: 0;
            transition: opacity 0.2s;

            .action-btn {
              padding: 4px 8px;
              height: 28px;
              border-radius: 6px;

              &:hover {
                background: var(--el-fill-color-light);
              }

              &.delete-btn:hover {
                color: var(--el-color-danger);
              }
            }
          }
        }

        // 悬浮时显示操作按钮
        .message:hover .message-actions {
          opacity: 1;
        }

        // 编辑模式
        .message-edit-mode {
          width: 100%;
          padding: 12px;
          background: var(--el-bg-color);
          border: 1px solid var(--el-border-color);
          border-radius: 12px;

          .edit-textarea {
            margin-bottom: 12px;

            :deep(.el-textarea__inner) {
              border-radius: 8px;
            }
          }

          .edit-actions {
            display: flex;
            justify-content: flex-end;
            gap: 8px;
          }
        }

        .message-time {
          margin-top: 6px;
          font-size: 12px;
          color: var(--el-text-color-placeholder);
          padding: 0 4px;
        }

        // RAG 引用来源样式
        .rag-sources {
          margin-top: 12px;
          border: 1px solid var(--el-border-color-lighter);
          border-radius: 8px;
          overflow: hidden;
          background: var(--el-fill-color-lighter);

          .sources-header {
            display: flex;
            align-items: center;
            gap: 6px;
            padding: 8px 12px;
            cursor: pointer;
            font-size: 13px;
            color: var(--el-text-color-secondary);
            transition: background-color 0.2s;

            &:hover {
              background: var(--el-fill-color);
            }

            span {
              flex: 1;
            }
          }

          .sources-list {
            border-top: 1px solid var(--el-border-color-lighter);

            .source-item {
              padding: 10px 12px;
              border-bottom: 1px solid var(--el-border-color-extra-light);

              &:last-child {
                border-bottom: none;
              }

              .source-meta {
                display: flex;
                align-items: center;
                gap: 4px;
                font-size: 12px;
                margin-bottom: 6px;

                .source-dataset {
                  color: var(--el-color-primary);
                  font-weight: 500;
                }

                .source-divider {
                  color: var(--el-text-color-placeholder);
                }

                .source-doc {
                  color: var(--el-text-color-secondary);
                }

                .source-score {
                  margin-left: auto;
                  color: var(--el-color-success);
                  font-size: 11px;
                  background: var(--el-color-success-light-9);
                  padding: 2px 6px;
                  border-radius: 4px;
                }
              }

              .source-content {
                font-size: 12px;
                color: var(--el-text-color-regular);
                line-height: 1.5;
                overflow: hidden;
                text-overflow: ellipsis;
                display: -webkit-box;
                -webkit-line-clamp: 2;
                -webkit-box-orient: vertical;
              }
            }
          }
        }
      }
    }
  }

  // 输入区域
  .message-input-area {
    padding: 16px 24px 24px;
    background: var(--el-bg-color);
    border-top: 1px solid var(--el-border-color-lighter);

    // 未配置模型提示
    .no-model-warning {
      max-width: 900px;
      margin: 0 auto;
      padding: 16px 20px;
      background: var(--el-color-warning-light-9);
      border: 1px solid var(--el-color-warning-light-7);
      border-radius: 12px;
      text-align: center;

      .warning-content {
        display: flex;
        align-items: center;
        justify-content: center;
        gap: 8px;
        color: var(--el-color-warning-dark-2);
        font-size: 14px;
        flex-wrap: wrap;

        .icon {
          flex-shrink: 0;
        }

        :deep(.el-button) {
          padding: 0 4px;
          font-size: 14px;
          font-weight: 500;
        }
      }
    }

    .input-container {
      max-width: 900px;
      margin: 0 auto;
    }

    .input-box {
      position: relative;
      background: var(--el-bg-color);
      border: 1px solid var(--el-border-color);
      border-radius: 12px;
      padding: 12px 16px;
      transition: all 0.2s ease;

      &:hover {
        border-color: var(--el-color-primary-light-7);
      }

      &:focus-within {
        border-color: var(--el-color-primary);
        box-shadow: 0 0 0 2px var(--el-color-primary-light-9);
      }

      &.input-disabled {
        opacity: 0.6;
        cursor: not-allowed;
      }

      :deep(.el-textarea__inner) {
        border: none;
        box-shadow: none;
        padding: 0;
        resize: none;
        font-size: 15px;
        line-height: 1.6;
        background: transparent;

        &:focus {
          box-shadow: none;
        }

        &::placeholder {
          color: var(--el-text-color-placeholder);
        }
      }

      .input-actions {
        display: flex;
        justify-content: flex-end;
        margin-top: 8px;
        padding-top: 8px;
        border-top: 1px solid var(--el-border-color-lighter);

        .send-button {
          display: flex;
          align-items: center;
          gap: 6px;
          padding: 8px 20px;
          border-radius: 8px;
          font-weight: 500;

          &:disabled {
            opacity: 0.5;
          }
        }
      }
    }

    .input-footer {
      display: flex;
      justify-content: center;
      margin-top: 8px;

      .input-hint {
        display: flex;
        align-items: center;
        gap: 4px;
        font-size: 12px;
        color: var(--el-text-color-placeholder);

        .icon {
          opacity: 0.6;
        }
      }
    }
  }
}

// 打字动画
@keyframes typing {
  0%,
  60%,
  100% {
    transform: translateY(0);
    opacity: 0.7;
  }

  30% {
    transform: translateY(-10px);
    opacity: 1;
  }
}

// 旋转动画
@keyframes rotate {
  from {
    transform: rotate(0deg);
  }
  to {
    transform: rotate(360deg);
  }
}

// 响应式设计
@media (max-width: 768px) {
  .chat-panel {
    .message-list .message-container {
      padding: 16px 0;

      .message-wrapper {
        padding: 0 16px;
      }

      .message .message-content-wrapper {
        max-width: 85%;
      }
    }

    .message-input-area {
      padding: 12px 16px 16px;
    }
  }
}
</style>
