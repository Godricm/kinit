<template>
  <div :class="['conversation-sidebar', { collapsed }]">
    <!-- 侧边栏头部 -->
    <div class="sidebar-header">
      <h3 v-if="!collapsed" class="sidebar-title">对话列表</h3>
      <ElButton
        type="primary"
        :icon="collapsed ? 'Plus' : ''"
        :circle="collapsed"
        @click="handleNewConversation"
      >
        <template v-if="!collapsed">
          <Icon icon="mdi:plus" />
          新建对话
        </template>
      </ElButton>
    </div>

    <!-- 搜索框 -->
    <div v-if="!collapsed" class="sidebar-search">
      <ElInput v-model="searchKeyword" placeholder="搜索对话..." clearable>
        <template #prefix>
          <Icon icon="mdi:magnify" />
        </template>
      </ElInput>
    </div>

    <!-- 对话列表 -->
    <div v-loading="loading" class="sidebar-content">
      <ElScrollbar>
        <div v-if="!collapsed" class="conversation-list">
          <!-- 分组显示 -->
          <div v-for="group in groupedConversations" :key="group.label" class="conv-group">
            <div class="group-label">{{ group.label }}</div>
            <ConversationItem
              v-for="conv in group.conversations"
              :key="conv.id"
              :conversation="conv"
              :active="currentConversationId === conv.id"
              @click="handleSelect(conv.id)"
              @delete="handleDelete(conv.id)"
              @rename="(newTitle) => handleRename(conv.id!, newTitle)"
            />
          </div>

          <!-- 空状态 -->
          <ElEmpty
            v-if="filteredConversations.length === 0"
            description="暂无对话"
            :image-size="80"
          />
        </div>

        <!-- 折叠时只显示图标 -->
        <div v-else class="conversation-list-collapsed">
          <div
            v-for="conv in conversations.slice(0, 10)"
            :key="conv.id"
            :class="['conv-icon', { active: currentConversationId === conv.id }]"
            @click="handleSelect(conv.id!)"
          >
            <Icon icon="mdi:message-text" />
          </div>
        </div>
      </ElScrollbar>
    </div>

    <!-- 折叠/展开按钮 -->
    <div class="sidebar-footer">
      <ElButton text @click="toggleCollapse">
        <Icon :icon="collapsed ? 'mdi:chevron-right' : 'mdi:chevron-left'" />
      </ElButton>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, computed } from 'vue'
import { ElButton, ElInput, ElEmpty, ElScrollbar } from 'element-plus'
import dayjs from 'dayjs'
import type { Conversation } from '@/api/llm/chat'
import ConversationItem from './ConversationItem.vue'

interface Props {
  appId: number
  currentConversationId: number | null
  conversations: Conversation[]
  loading?: boolean
  collapsed?: boolean
}

const props = withDefaults(defineProps<Props>(), {
  loading: false,
  collapsed: false
})

const emit = defineEmits<{
  'update:collapsed': [value: boolean]
  select: [conversationId: number]
  new: []
  delete: [conversationId: number]
  rename: [conversationId: number, newTitle: string]
}>()

const searchKeyword = ref('')

// 过滤对话列表
const filteredConversations = computed(() => {
  if (!searchKeyword.value) {
    return props.conversations
  }

  const keyword = searchKeyword.value.toLowerCase()
  return props.conversations.filter((conv) => {
    return conv.title?.toLowerCase().includes(keyword)
  })
})

// 分组对话列表
const groupedConversations = computed(() => {
  const groups = [
    { label: '今天', conversations: [] as Conversation[] },
    { label: '昨天', conversations: [] as Conversation[] },
    { label: '本周', conversations: [] as Conversation[] },
    { label: '更早', conversations: [] as Conversation[] }
  ]

  const now = dayjs()
  const today = now.startOf('day')
  const yesterday = today.subtract(1, 'day')
  const thisWeek = now.startOf('week')

  filteredConversations.value.forEach((conv) => {
    const convTime = dayjs(conv.update_datetime)

    if (convTime.isAfter(today)) {
      groups[0].conversations.push(conv)
    } else if (convTime.isAfter(yesterday)) {
      groups[1].conversations.push(conv)
    } else if (convTime.isAfter(thisWeek)) {
      groups[2].conversations.push(conv)
    } else {
      groups[3].conversations.push(conv)
    }
  })

  // 只返回有内容的分组
  return groups.filter((group) => group.conversations.length > 0)
})

const toggleCollapse = () => {
  emit('update:collapsed', !props.collapsed)
}

const handleNewConversation = () => {
  emit('new')
}

const handleSelect = (conversationId: number) => {
  emit('select', conversationId)
}

const handleDelete = (conversationId: number) => {
  emit('delete', conversationId)
}

const handleRename = (conversationId: number, newTitle: string) => {
  emit('rename', conversationId, newTitle)
}
</script>

<style scoped lang="less">
.conversation-sidebar {
  width: 320px;
  display: flex;
  flex-direction: column;
  border-right: 1px solid var(--el-border-color);
  background: var(--el-fill-color-blank);
  transition: width 0.3s ease;

  &.collapsed {
    width: 60px;
  }

  .sidebar-header {
    padding: 16px;
    border-bottom: 1px solid var(--el-border-color-lighter);

    .sidebar-title {
      margin: 0 0 12px 0;
      font-size: 16px;
      font-weight: 600;
      color: var(--el-text-color-primary);
    }
  }

  .sidebar-search {
    padding: 12px 16px;
    border-bottom: 1px solid var(--el-border-color-lighter);
  }

  .sidebar-content {
    flex: 1;
    overflow: hidden;

    .conversation-list {
      padding: 12px 8px;

      .conv-group {
        margin-bottom: 16px;

        &:last-child {
          margin-bottom: 0;
        }

        .group-label {
          padding: 8px 12px;
          font-size: 12px;
          font-weight: 600;
          color: var(--el-text-color-secondary);
          text-transform: uppercase;
          letter-spacing: 0.5px;
        }
      }
    }

    .conversation-list-collapsed {
      padding: 12px 8px;

      .conv-icon {
        width: 44px;
        height: 44px;
        display: flex;
        align-items: center;
        justify-content: center;
        margin-bottom: 8px;
        border-radius: 8px;
        cursor: pointer;
        transition: all 0.2s;
        color: var(--el-text-color-secondary);

        &:hover {
          background: var(--el-fill-color);
          color: var(--el-color-primary);
        }

        &.active {
          background: var(--el-color-primary-light-9);
          color: var(--el-color-primary);
        }
      }
    }
  }

  .sidebar-footer {
    padding: 12px;
    border-top: 1px solid var(--el-border-color-lighter);
    text-align: center;
  }
}
</style>
