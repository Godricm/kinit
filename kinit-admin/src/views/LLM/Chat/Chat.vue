<script setup lang="tsx">
import { ref, reactive, computed, onMounted, nextTick, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import {
  getConversationListApi,
  createConversationApi,
  getConversationApi,
  delConversationApi,
  chatApi,
  type ChatRequest,
  type ChatMessage,
  type Conversation
} from '@/api/llm/chat'
import { getAppListApi } from '@/api/llm/app'
import { fetchSSE } from '@/composables/useSSE'
import { ElMessage, ElScrollbar, ElLink, ElSelect, ElOption, ElButton, ElInput } from 'element-plus'
import { ContentWrap } from '@/components/ContentWrap'
import { BaseButton } from '@/components/Button'
import { useI18n } from '@/hooks/web/useI18n'
import { dateUtil } from '@/utils/dateUtil'
import { hasRoute } from '@/router'

const { t } = useI18n()
const route = useRoute()
const router = useRouter()

// 安全地导航到指定路径
const navigateToAppList = () => {
  const path = '/llm/app'
  // 检查路由是否存在，如果存在则导航，否则等待路由加载
  if (hasRoute(path)) {
    router.push(path).catch(() => {
      // 忽略导航错误（可能路由已被移除）
    })
  } else {
    // 路由可能还在加载中，尝试导航（路由守卫会处理）
    router.push(path).catch(() => {
      // 忽略导航错误
    })
  }
}

const conversations = ref<Conversation[]>([])
const currentConversation = ref<Conversation | null>(null)
const messages = ref<ChatMessage[]>([])
const appOptions = ref<Array<{ label: string; value: number }>>([])
const selectedAppId = ref<number | null>(null)
const inputMessage = ref('')
const isSending = ref(false)
const isStreaming = ref(false)
const streamingContent = ref('')
const currentStreamingMessageId = ref<number | null>(null)

// 加载应用列表
const loadApps = async () => {
  try {
    // 加载所有应用，不限制状态（可以在所有状态的应用中选择）
    const res = await getAppListApi({ page: 1, limit: 100 })
    console.log('应用列表 API 返回:', res)

    if (res && res.code === 200) {
      // 后端返回的数据格式：{ code: 200, data: [...], count: ... }
      const dataList = Array.isArray(res.data) ? res.data : []
      console.log('解析后的应用列表:', dataList)

      appOptions.value = dataList.map((app: any) => ({
        label: `${app.name}${app.status ? ` (${app.status})` : ''}`,
        value: app.id
      }))

      console.log('应用选项:', appOptions.value)

      if (appOptions.value.length === 0) {
        ElMessage.warning('暂无可用应用，请先前往"应用管理"创建应用')
      } else {
        console.log(`成功加载 ${appOptions.value.length} 个应用`)
      }
    } else {
      console.warn('加载应用列表返回异常:', res)
      ElMessage.warning('加载应用列表失败，请检查网络连接')
    }
  } catch (error: any) {
    console.error('加载应用列表失败:', error)
    ElMessage.error(error.message || '加载应用列表失败')
  }
}

// 加载对话列表
const loadConversations = async () => {
  try {
    const res = await getConversationListApi({ page: 1, limit: 50 })
    if (res && res.code === 200) {
      const dataList = Array.isArray(res.data) ? res.data : []
      conversations.value = dataList
    }
  } catch (error: any) {
    console.error('加载对话列表失败:', error)
    ElMessage.error(error.message || '加载对话列表失败')
  }
}

// 加载对话详情
const loadConversation = async (conversationId: number) => {
  try {
    const res = await getConversationApi(conversationId)
    if (res.code === 200 && res.data) {
      currentConversation.value = res.data
      messages.value = res.data.messages || []
      selectedAppId.value = res.data.app_id
      scrollToBottom()
    }
  } catch (error) {
    ElMessage.error('加载对话失败')
    console.error('加载对话详情失败:', error)
  }
}

// 发送消息
const sendMessage = async () => {
  if (!inputMessage.value.trim() || !selectedAppId.value) {
    ElMessage.warning('请选择应用并输入消息')
    return
  }

  if (isSending.value || isStreaming.value) {
    return
  }

  const userMessage: ChatMessage = {
    role: 'user',
    content: inputMessage.value,
    create_datetime: new Date().toISOString()
  }

  // 立即显示用户消息
  messages.value.push(userMessage)
  const messageText = inputMessage.value
  inputMessage.value = ''
  scrollToBottom()

  isSending.value = true
  isStreaming.value = true
  streamingContent.value = ''

  try {
    const request: ChatRequest = {
      conversation_id: currentConversation.value?.id,
      app_id: selectedAppId.value,
      message: messageText,
      stream: true
    }

    // 使用 SSE 流式响应
    const assistantMessage: ChatMessage = {
      role: 'assistant',
      content: '',
      create_datetime: new Date().toISOString()
    }
    messages.value.push(assistantMessage)
    currentStreamingMessageId.value = messages.value.length - 1
    scrollToBottom()

    // 使用 fetchSSE 处理流式响应
    try {
      for await (const chunk of fetchSSE('/llm/chat', {
        method: 'POST',
        body: JSON.stringify(request)
      })) {
        try {
          // 解析 JSON 数据
          let parsed: any = {}
          try {
            parsed = JSON.parse(chunk.value)
          } catch (parseError) {
            // 如果不是 JSON，可能是纯文本
            console.warn('Failed to parse SSE data as JSON:', chunk.value)
            continue
          }

          // 处理不同类型的 SSE 事件
          if (chunk.type === 'message' || !chunk.type || chunk.type === '') {
            // 消息内容流
            if (parsed.content !== undefined) {
              streamingContent.value += parsed.content
              if (currentStreamingMessageId.value !== null) {
                messages.value[currentStreamingMessageId.value].content = streamingContent.value
                scrollToBottom()
              }
            }
          } else if (chunk.type === 'done') {
            // 流式响应完成
            if (parsed.message_id && currentStreamingMessageId.value !== null) {
              messages.value[currentStreamingMessageId.value].id = parsed.message_id
            }

            // 更新对话信息
            if (parsed.conversation_id) {
              if (!currentConversation.value) {
                // 创建新对话
                currentConversation.value = {
                  id: parsed.conversation_id,
                  app_id: selectedAppId.value!,
                  user_id: 0,
                  title: messageText.substring(0, 50),
                  last_message_id: parsed.message_id || null,
                  create_datetime: new Date().toISOString(),
                  update_datetime: new Date().toISOString()
                } as Conversation
                await loadConversations()
              } else {
                // 更新现有对话
                currentConversation.value.id = parsed.conversation_id
                if (parsed.message_id) {
                  currentConversation.value.last_message_id = parsed.message_id
                }
              }
            }

            // 完成流式响应
            isStreaming.value = false
            streamingContent.value = ''
            currentStreamingMessageId.value = null
            break
          } else if (chunk.type === 'error') {
            // 错误响应
            throw new Error(parsed.error || parsed.message || '请求失败')
          }
        } catch (chunkError: any) {
          console.error('Error processing SSE chunk:', chunkError)
          // 如果是 done 或 error 事件，抛出错误
          if (chunk.type === 'error' || chunk.type === 'done') {
            throw chunkError
          }
          // 否则继续处理下一个 chunk
        }
      }
    } catch (sseError: any) {
      console.error('SSE stream error:', sseError)
      throw sseError
    }
  } catch (error: any) {
    ElMessage.error(error.message || '发送消息失败')
    // 移除失败的助手消息
    if (currentStreamingMessageId.value !== null) {
      messages.value.splice(currentStreamingMessageId.value, 1)
      currentStreamingMessageId.value = null
    }
  } finally {
    isSending.value = false
    isStreaming.value = false
    streamingContent.value = ''
    currentStreamingMessageId.value = null
  }
}

// 删除对话
const deleteConversation = async (conversationId: number) => {
  try {
    const res = await delConversationApi({ ids: [conversationId] })
    if (res.code === 200) {
      ElMessage.success('删除成功')
      if (currentConversation.value?.id === conversationId) {
        currentConversation.value = null
        messages.value = []
      }
      await loadConversations()
    }
  } catch (error) {
    ElMessage.error('删除失败')
  }
}

// 新建对话
const newConversation = async () => {
  // 如果已选择应用，创建新对话
  if (selectedAppId.value) {
    try {
      const res = await createConversationApi({
        app_id: selectedAppId.value,
        title: '新对话'
      })
      if (res.code === 200 && res.data) {
        // 加载新创建的对话
        await loadConversation(res.data.id)
        await loadConversations()
        ElMessage.success('已创建新对话')
        return
      } else {
        ElMessage.error(res.message || '创建对话失败')
        return
      }
    } catch (error: any) {
      console.error('创建对话失败:', error)
      ElMessage.error(error.message || '创建对话失败，请重试')
      return
    }
  }

  // 如果没有选择应用，清空状态并提示
  currentConversation.value = null
  messages.value = []
  inputMessage.value = ''
  streamingContent.value = ''
  currentStreamingMessageId.value = null
  ElMessage.info('请先选择应用，然后点击"新建对话"创建对话')
}

// 滚动到底部
const scrollContainer = ref<InstanceType<typeof ElScrollbar>>()
const scrollToBottom = () => {
  nextTick(() => {
    if (scrollContainer.value) {
      const scrollbarRef = scrollContainer.value.$refs.wrapRef as HTMLElement
      if (scrollbarRef) {
        scrollbarRef.scrollTop = scrollbarRef.scrollHeight
      }
    }
  })
}

// 格式化时间
const formatTime = (time: string) => {
  return dateUtil(time).format('YYYY-MM-DD HH:mm:ss')
}

// 初始化
onMounted(async () => {
  await loadApps()
  await loadConversations()

  // 如果有 conversation_id 参数，加载该对话
  const conversationId = route.query.conversation_id
  if (conversationId) {
    await loadConversation(Number(conversationId))
  }
})
</script>

<template>
  <ContentWrap>
    <div style="display: flex; height: calc(100vh - 180px); gap: 20px">
      <!-- 左侧：对话列表 -->
      <div
        style="width: 300px; border-right: 1px solid var(--el-border-color); padding-right: 20px"
      >
        <div style="margin-bottom: 15px">
          <div style="font-weight: 500; margin-bottom: 8px; color: var(--el-text-color-primary)">
            选择应用 <span style="color: #f56c6c">*</span>
          </div>
          <ElSelect
            v-model="selectedAppId"
            :placeholder="appOptions.length === 0 ? '暂无可用应用' : '请选择应用'"
            style="width: 100%"
            filterable
            clearable
            :disabled="appOptions.length === 0"
            no-data-text="暂无可用应用"
          >
            <ElOption
              v-for="app in appOptions"
              :key="app.value"
              :label="app.label"
              :value="app.value"
            />
          </ElSelect>
          <div
            v-if="appOptions.length === 0"
            style="margin-top: 8px; font-size: 12px; color: #909399; line-height: 1.6"
          >
            <div>⚠️ 暂无可用应用</div>
            <div style="margin-top: 4px">
              请先前往
              <ElLink
                type="primary"
                :underline="false"
                @click="navigateToAppList"
                style="font-size: 12px; cursor: pointer"
              >
                「应用管理」
              </ElLink>
              创建应用
            </div>
          </div>
        </div>

        <div
          style="
            margin-bottom: 15px;
            display: flex;
            justify-content: space-between;
            align-items: center;
          "
        >
          <h3 style="margin: 0">对话列表</h3>
          <BaseButton
            type="primary"
            size="small"
            :disabled="!selectedAppId"
            @click="newConversation"
          >
            新建对话
          </BaseButton>
        </div>

        <div style="max-height: calc(100vh - 350px); overflow-y: auto">
          <div
            v-for="conv in conversations"
            :key="conv.id"
            style="
              padding: 12px;
              margin-bottom: 8px;
              border-radius: 4px;
              cursor: pointer;
              background-color: currentConversation?.id === conv.id ? var(--el-color-primary-light-9) : transparent;
              border: 1px solid var(--el-border-color);
            "
            @click="loadConversation(conv.id)"
          >
            <div
              style="
                font-weight: 500;
                margin-bottom: 4px;
                overflow: hidden;
                text-overflow: ellipsis;
                white-space: nowrap;
              "
            >
              {{ conv.title }}
            </div>
            <div style="font-size: 12px; color: #909399">
              {{ formatTime(conv.update_datetime) }}
            </div>
            <div style="margin-top: 8px; text-align: right">
              <ElButton type="danger" size="small" text @click.stop="deleteConversation(conv.id)">
                删除
              </ElButton>
            </div>
          </div>
        </div>
      </div>

      <!-- 右侧：聊天区域 -->
      <div style="flex: 1; display: flex; flex-direction: column">
        <div v-if="!selectedAppId" style="text-align: center; padding: 40px; color: #909399">
          请先选择应用
        </div>

        <template v-else>
          <!-- 消息列表 -->
          <ElScrollbar ref="scrollContainer" style="flex: 1; margin-bottom: 20px">
            <div style="padding: 20px">
              <div
                v-for="(msg, index) in messages"
                :key="msg.id || `msg-${index}`"
                style="margin-bottom: 20px"
              >
                <div
                  :style="{
                    display: 'flex',
                    justifyContent: msg.role === 'user' ? 'flex-end' : 'flex-start',
                    marginBottom: '10px'
                  }"
                >
                  <div
                    :style="{
                      maxWidth: '70%',
                      padding: '12px 16px',
                      borderRadius: '8px',
                      backgroundColor:
                        msg.role === 'user' ? 'var(--el-color-primary)' : 'var(--el-bg-color-page)',
                      color: msg.role === 'user' ? '#fff' : 'var(--el-text-color-primary)',
                      whiteSpace: 'pre-wrap',
                      wordBreak: 'break-word'
                    }"
                  >
                    <div>{{ msg.content }}</div>
                    <div
                      :style="{
                        fontSize: '12px',
                        marginTop: '8px',
                        opacity: 0.7
                      }"
                    >
                      {{ msg.create_datetime ? formatTime(msg.create_datetime) : '' }}
                    </div>
                  </div>
                </div>
              </div>

              <div v-if="isStreaming && streamingContent" style="margin-bottom: 20px">
                <div style="display: flex; justify-content: flex-start">
                  <div
                    style="
                      max-width: 70%;
                      padding: 12px 16px;
                      border-radius: 8px;
                      background-color: var(--el-bg-color-page);
                      white-space: pre-wrap;
                      word-break: break-word;
                    "
                  >
                    {{ streamingContent }}
                    <span style="animation: blink 1s infinite">▋</span>
                  </div>
                </div>
              </div>
            </div>
          </ElScrollbar>

          <!-- 输入区域 -->
          <div style="border-top: 1px solid var(--el-border-color); padding-top: 20px">
            <div style="display: flex; gap: 10px">
              <ElInput
                v-model="inputMessage"
                type="textarea"
                :rows="3"
                placeholder="输入消息..."
                @keydown.ctrl.enter="sendMessage"
                @keydown.meta.enter="sendMessage"
              />
              <BaseButton
                type="primary"
                :loading="isSending || isStreaming"
                :disabled="!inputMessage.trim()"
                @click="sendMessage"
              >
                发送
              </BaseButton>
            </div>
            <div style="font-size: 12px; color: #909399; margin-top: 8px">
              提示：Ctrl/Cmd + Enter 快速发送
            </div>
          </div>
        </template>
      </div>
    </div>
  </ContentWrap>
</template>

<style scoped>
@keyframes blink {
  0%,
  50% {
    opacity: 1;
  }
  51%,
  100% {
    opacity: 0;
  }
}
</style>
