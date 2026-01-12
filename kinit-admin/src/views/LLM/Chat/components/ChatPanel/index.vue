<template>
  <div class="chat-panel">
    <!-- 对话头部 -->
    <div v-if="app" class="chat-header">
      <div class="header-content">
        <div class="app-badge">
          <Icon :icon="app.icon || 'mdi:robot'" :size="20" />
          <span class="app-name">{{ app.name }}</span>
        </div>
        <div class="header-actions">
          <ElButton text size="small" @click="handleAppSettings">
            <Icon icon="mdi:cog" :size="16" />
            <span>设置</span>
          </ElButton>
        </div>
      </div>
    </div>

    <!-- 消息列表 -->
    <ElScrollbar ref="scrollContainer" class="message-list" @scroll="handleScroll">
      <div class="message-container">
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
              <div class="message-content user-content">
                <div class="message-text">{{ msg.content }}</div>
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
              <div class="message-content assistant-content">
                <div class="message-text" v-html="formatMarkdown(msg.content)"></div>
                <div v-if="isStreaming && index === messages.length - 1" class="typing-indicator">
                  <span></span>
                  <span></span>
                  <span></span>
                </div>
              </div>
              <div class="message-time" v-if="msg.create_datetime">
                {{ formatTime(msg.create_datetime) }}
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
import { ElMessage, ElScrollbar, ElInput, ElButton } from 'element-plus'
import { Icon } from '@/components/Icon'
import { useTagsViewStoreWithOut } from '@/store/modules/tagsView'
import { chatApi, getConversationApi, type ChatMessage as ApiChatMessage } from '@/api/llm/chat'
import type { AppForm } from '@/api/llm/app'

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

interface ChatMessage {
  id?: string | number
  uuid?: string
  role: 'user' | 'assistant' | 'system' | 'tool'
  content: string
  create_datetime?: string
  status?: string
  error?: string
}

const messages = ref<ChatMessage[]>([])
const inputMessage = ref('')
const isSending = ref(false)
const isStreaming = ref(false)
const isLoadingMessages = ref(false)
const scrollContainer = ref<any>(null)
const inputRef = ref<any>(null)

// 检查是否已配置模型
const hasConfiguredModel = computed(() => {
  if (!props.app?.config) return false
  const config = props.app.config
  // 检查是否配置了模型供应商和模型ID
  return !!(config.model_provider && config.model_id)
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

// 简单的 Markdown 格式化（基础版）
const formatMarkdown = (text: string) => {
  if (!text) return ''
  // 转义 HTML
  let html = text.replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;')

  // 代码块
  html = html.replace(/```([\s\S]*?)```/g, '<pre><code>$1</code></pre>')
  // 行内代码
  html = html.replace(/`([^`]+)`/g, '<code>$1</code>')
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

// 输入框聚焦
const handleInputFocus = () => {
  scrollToBottom()
}

// 处理滚动
const handleScroll = () => {
  // 可以在这里添加滚动到底部自动加载历史消息的逻辑
}

// 加载对话消息
const loadMessages = async () => {
  if (!props.conversationId) {
    messages.value = []
    return
  }

  isLoadingMessages.value = true
  try {
    const res = await getConversationApi(Number(props.conversationId))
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
      scrollToBottom()
    }
  } catch (error: any) {
    console.error('加载消息失败:', error)
    ElMessage.error(error.message || '加载消息失败')
  } finally {
    isLoadingMessages.value = false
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
  scrollToBottom()

  // 发送到后端
  isSending.value = true
  isStreaming.value = true

  try {
    const res = await chatApi({
      conversation_id: Number(props.conversationId),
      app_id: props.appId,
      message: messageText,
      stream: false
    })

    if (res.code === 200 && res.data) {
      // 添加 AI 回复
      const assistantMessage: ChatMessage = {
        id: res.data.message_id,
        role: 'assistant',
        content: res.data.content || '抱歉，没有收到回复',
        create_datetime: new Date().toISOString(),
        status: 'normal'
      }
      messages.value.push(assistantMessage)
      scrollToBottom()
    } else {
      throw new Error(res.message || '发送失败')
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

// 滚动到底部
const scrollToBottom = () => {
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

// 监听消息变化，自动滚动
watch(
  () => messages.value.length,
  () => {
    scrollToBottom()
  }
)

// 监听 conversationId 变化，加载消息
watch(
  () => props.conversationId,
  (newId) => {
    if (newId) {
      loadMessages()
    } else {
      messages.value = []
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

  // 对话头部
  .chat-header {
    padding: 12px 24px;
    background: var(--el-bg-color);
    border-bottom: 1px solid var(--el-border-color-lighter);
    z-index: 10;

    .header-content {
      max-width: 900px;
      margin: 0 auto;
      display: flex;
      justify-content: space-between;
      align-items: center;
    }

    .app-badge {
      display: flex;
      align-items: center;
      gap: 8px;
      padding: 6px 12px;
      background: var(--el-fill-color-light);
      border-radius: 8px;
      transition: all 0.2s ease;

      &:hover {
        background: var(--el-fill-color);
      }

      .app-name {
        font-size: 14px;
        font-weight: 600;
        color: var(--el-text-color-primary);
      }
    }

    .header-actions {
      display: flex;
      align-items: center;
      gap: 8px;

      :deep(.el-button) {
        display: flex;
        align-items: center;
        gap: 4px;
        padding: 6px 12px;
        font-size: 13px;
      }
    }
  }

  .message-list {
    flex: 1;
    overflow-y: auto;
    background: #fafafa;

    :deep(.el-scrollbar__wrap) {
      overflow-x: hidden;
    }

    .message-container {
      padding: 24px 0;
      max-width: 900px;
      margin: 0 auto;
      min-height: 100%;

      // 空状态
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

            :deep(pre) {
              background: rgba(0, 0, 0, 0.05);
              padding: 12px;
              border-radius: 8px;
              overflow-x: auto;
              margin: 8px 0;

              code {
                background: transparent;
                padding: 0;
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
        }

        .message-time {
          margin-top: 6px;
          font-size: 12px;
          color: var(--el-text-color-placeholder);
          padding: 0 4px;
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
