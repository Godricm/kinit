<template>
  <div class="chat-app">
    <!-- 应用头部 -->
    <div class="chat-app-header">
      <div class="header-left">
        <ElButton link @click="handleBack">
          <Icon icon="mdi:menu" :size="20" />
        </ElButton>
        <ElButton link @click="handleBack">
          <Icon icon="mdi:chevron-left" :size="20" />
        </ElButton>
        <ElButton link @click="handleBack">
          <Icon icon="mdi:chevron-right" :size="20" />
        </ElButton>
        <div v-if="currentConversationTitle" class="conversation-title">
          {{ currentConversationTitle }}
        </div>
      </div>
      <div class="header-right">
        <ElButton text @click="handleAppSettings">
          <Icon icon="mdi:cog" :size="18" />
          应用设置
        </ElButton>
        <ElButton text>
          <Icon icon="mdi:cog" :size="18" />
          设置
        </ElButton>
      </div>
    </div>

    <!-- 主内容区 -->
    <div class="chat-app-body">
      <!-- 左侧：对话列表侧边栏 -->
      <ConversationSidebar
        v-model:collapsed="sidebarCollapsed"
        :app-id="appId"
        :current-conversation-id="currentConversationId"
        :loading="conversationsLoading"
        :conversations="conversations"
        @select="handleSelectConversation"
        @new="handleNewConversation"
        @delete="handleDeleteConversation"
        @rename="handleRenameConversation"
      />

      <!-- 右侧：聊天面板 -->
      <div class="chat-panel-wrapper">
        <!-- 空状态（未选择对话时） -->
        <EmptyState
          v-if="!currentConversationId"
          :app="currentApp"
          @new-conversation="handleNewConversation"
        />

        <!-- 对话内容 -->
        <ChatPanel
          v-else
          :key="currentConversationId"
          :app-id="appId"
          :conversation-id="String(currentConversationId!)"
          :app="currentApp"
        />
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, computed, watch, onMounted } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { ElMessage, ElMessageBox, ElButton, ElDivider } from 'element-plus'
import { getAppApi, type AppForm } from '@/api/llm/app'
import ConversationSidebar from './components/ConversationSidebar/index.vue'
import EmptyState from './components/EmptyState.vue'
import ChatPanel from './components/ChatPanel/index.vue'

import {
  getConversationListApi,
  createConversationApi,
  delConversationApi,
  renameConversationApi,
  type Conversation
} from '@/api/llm/chat'

const route = useRoute()
const router = useRouter()

const appId = computed(() => Number(route.params.appId))
const currentConversationId = ref<number | null>(null)

const currentApp = ref<AppForm | null>(null)
const conversations = ref<Conversation[]>([])
const sidebarCollapsed = ref(false)
const conversationsLoading = ref(false)
const creatingConversation = ref(false)

// 当前对话标题
const currentConversationTitle = computed(() => {
  if (!currentApp.value) return ''
  if (!currentConversationId.value) return `${currentApp.value.name} - 对话`

  const currentConv = conversations.value.find((conv) => conv.id === currentConversationId.value)
  return currentConv?.title || `${currentApp.value.name} - 对话`
})

// 加载应用信息
const loadApp = async () => {
  try {
    const res = await getAppApi(appId.value)
    if (res.code === 200) {
      currentApp.value = res.data
    }
  } catch (error: any) {
    ElMessage.error(error.message || '加载应用信息失败')
  }
}

// 加载对话列表
const loadConversations = async () => {
  conversationsLoading.value = true
  try {
    const res = await getConversationListApi({ app_id: appId.value })
    if (res.code === 200) {
      conversations.value = res.data || []

      // 如果没有选中对话，自动选择或创建
      if (!currentConversationId.value) {
        if (conversations.value.length > 0) {
          // 选择最新的对话
          currentConversationId.value = conversations.value[0].id!
        } else {
          // 自动创建新对话
          await handleNewConversation()
        }
      }
    }
  } catch (error: any) {
    console.error('加载对话列表失败:', error)
  } finally {
    conversationsLoading.value = false
  }
}

// 返回应用列表
const handleBack = () => {
  router.push('/llm/apps')
}

// 应用设置
const handleAppSettings = () => {
  router.push(`/llm/app/${appId.value}/edit`)
}

// 选择对话（页面内切换，不跳转路由）
const handleSelectConversation = (convId: number) => {
  currentConversationId.value = convId
}

// 新建对话
const handleNewConversation = async () => {
  if (creatingConversation.value) return

  creatingConversation.value = true
  try {
    // 创建新对话，标题为"应用名 - 对话"
    const title = currentApp.value ? `${currentApp.value.name} - 对话` : '新对话'
    const res = await createConversationApi({
      app_id: appId.value,
      title: title,
      mode: currentApp.value?.mode || 'chat',
      from_source: 'console'
    })

    if (res.code === 200 && res.data) {
      // 重新加载对话列表
      await loadConversations()
      // 选中新创建的对话
      currentConversationId.value = res.data.id!
    }
  } catch (error: any) {
    ElMessage.error(error.message || '创建对话失败')
  } finally {
    creatingConversation.value = false
  }
}

// 删除对话
const handleDeleteConversation = async (convId: number) => {
  try {
    await ElMessageBox.confirm('确定要删除这个对话吗？', '确认删除', {
      confirmButtonText: '确定',
      cancelButtonText: '取消',
      type: 'warning'
    })

    const res = await delConversationApi({ ids: [convId] })
    if (res.code === 200) {
      ElMessage.success('删除成功')

      // 如果删除的是当前对话，清空选中状态
      if (currentConversationId.value === convId) {
        currentConversationId.value = null
      }

      // 重新加载对话列表（会自动选择新的对话）
      await loadConversations()
    }
  } catch (error: any) {
    if (error !== 'cancel') {
      ElMessage.error(error.message || '删除失败')
    }
  }
}

// 重命名对话
const handleRenameConversation = async (convId: number, newTitle: string) => {
  try {
    const res = await renameConversationApi(convId, newTitle)
    if (res.code === 200) {
      ElMessage.success('重命名成功')
      // 重新加载对话列表
      await loadConversations()
    }
  } catch (error: any) {
    ElMessage.error(error.message || '重命名失败')
  }
}

// 监听 appId 变化
watch(
  appId,
  () => {
    // 切换应用时重置当前对话
    currentConversationId.value = null
    loadApp()
    loadConversations()
  },
  { immediate: true }
)
</script>

<style scoped lang="less">
.chat-app {
  position: absolute;
  top: 0;
  left: 0;
  right: 0;
  bottom: 0;
  height: 100%;
  width: 100%;
  display: flex;
  flex-direction: column;
  background: var(--el-bg-color);
  overflow: hidden;

  .chat-app-header {
    display: flex;
    justify-content: space-between;
    align-items: center;
    padding: 0 20px;
    height: 56px;
    border-bottom: 1px solid var(--el-border-color);
    background: var(--el-bg-color);
    z-index: 10;

    .header-left {
      display: flex;
      align-items: center;
      gap: 8px;

      :deep(.el-button) {
        padding: 8px;
        min-height: auto;
      }

      .conversation-title {
        font-size: 16px;
        font-weight: 600;
        color: var(--el-text-color-primary);
        margin-left: 8px;
      }
    }

    .header-right {
      display: flex;
      align-items: center;
      gap: 8px;

      :deep(.el-button) {
        padding: 8px 12px;
        font-size: 14px;
      }
    }
  }

  .chat-app-body {
    flex: 1;
    display: flex;
    overflow: hidden;

    .chat-panel-wrapper {
      flex: 1;
      display: flex;
      flex-direction: column;
      overflow: hidden;
    }
  }
}
</style>
