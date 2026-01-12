<template>
  <div :class="['conversation-item', { active }]" @click="$emit('click')">
    <div class="conv-icon">
      <Icon icon="mdi:message-text" />
    </div>
    <div class="conv-content">
      <div class="conv-title">{{ conversation.title || '新对话' }}</div>
      <div class="conv-time">{{ formatTime(conversation.update_datetime) }}</div>
    </div>
    <div class="conv-actions" @click.stop>
      <ElDropdown trigger="click" @command="handleCommand">
        <ElButton text circle size="small">
          <Icon icon="mdi:dots-vertical" />
        </ElButton>
        <template #dropdown>
          <ElDropdownMenu>
            <ElDropdownItem command="rename">
              <Icon icon="mdi:pencil" />
              重命名
            </ElDropdownItem>
            <ElDropdownItem command="delete" divided>
              <Icon icon="mdi:delete" />
              删除
            </ElDropdownItem>
          </ElDropdownMenu>
        </template>
      </ElDropdown>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ElButton, ElDropdown, ElDropdownMenu, ElDropdownItem, ElMessageBox } from 'element-plus'
import { Icon } from '@/components/Icon'
import dayjs from 'dayjs'
import relativeTime from 'dayjs/plugin/relativeTime'
import 'dayjs/locale/zh-cn'
import type { Conversation } from '@/api/llm/chat'

dayjs.extend(relativeTime)
dayjs.locale('zh-cn')

interface Props {
  conversation: Conversation
  active?: boolean
}

const props = defineProps<Props>()
const emit = defineEmits<{
  click: []
  delete: []
  rename: [newTitle: string]
}>()

const formatTime = (time: string) => {
  return dayjs(time).fromNow()
}

const handleCommand = (command: string) => {
  switch (command) {
    case 'delete':
      emit('delete')
      break
    case 'rename':
      handleRename()
      break
  }
}

const handleRename = async () => {
  try {
    const { value } = await ElMessageBox.prompt('请输入新的对话名称', '重命名对话', {
      confirmButtonText: '确定',
      cancelButtonText: '取消',
      inputPattern: /.+/,
      inputErrorMessage: '对话名称不能为空',
      inputValue: props.conversation.title || '新对话'
    })

    if (value && value.trim()) {
      emit('rename', value.trim())
    }
  } catch {
    // 用户取消
  }
}
</script>

<style scoped lang="less">
.conversation-item {
  display: flex;
  align-items: center;
  gap: 12px;
  padding: 12px;
  margin-bottom: 4px;
  border-radius: 8px;
  cursor: pointer;
  transition: all 0.2s;

  &:hover {
    background: var(--el-fill-color);

    .conv-actions {
      opacity: 1;
    }
  }

  &.active {
    background: var(--el-color-primary-light-9);

    .conv-icon {
      color: var(--el-color-primary);
    }

    .conv-title {
      color: var(--el-color-primary);
      font-weight: 600;
    }
  }

  .conv-icon {
    flex-shrink: 0;
    width: 36px;
    height: 36px;
    display: flex;
    align-items: center;
    justify-content: center;
    background: var(--el-fill-color-light);
    border-radius: 8px;
    color: var(--el-text-color-secondary);
  }

  .conv-content {
    flex: 1;
    min-width: 0;

    .conv-title {
      font-size: 14px;
      font-weight: 500;
      color: var(--el-text-color-primary);
      overflow: hidden;
      text-overflow: ellipsis;
      white-space: nowrap;
      margin-bottom: 4px;
    }

    .conv-time {
      font-size: 12px;
      color: var(--el-text-color-secondary);
    }
  }

  .conv-actions {
    flex-shrink: 0;
    opacity: 0;
    transition: opacity 0.2s;
  }
}
</style>
