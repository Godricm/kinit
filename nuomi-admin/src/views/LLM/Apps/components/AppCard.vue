<template>
  <div class="app-card" @click="handleClick">
    <!-- 应用图标和状态 -->
    <div class="app-card-header">
      <div class="app-icon">
        <Icon :icon="app.icon || 'mdi:robot'" :size="48" />
      </div>
      <ElTag v-if="app.status === 'draft'" size="small" type="info">草稿</ElTag>
      <ElTag v-else-if="app.status === 'published'" size="small" type="success">已发布</ElTag>
      <ElTag v-else-if="app.status === 'archived'" size="small" type="warning">已归档</ElTag>
    </div>

    <!-- 应用信息 -->
    <div class="app-card-body">
      <h3 class="app-name">{{ app.name }}</h3>
      <p class="app-description">{{ app.description || '暂无描述' }}</p>
    </div>

    <!-- 应用模式 -->
    <div class="app-mode">
      <Icon :icon="getModeIcon(app.mode)" />
      <span>{{ getModeText(app.mode) }}</span>
    </div>

    <!-- 应用操作 -->
    <div class="app-card-actions" @click.stop>
      <BaseButton type="primary" size="small" @click="handleEnter">
        进入应用
        <Icon icon="mdi:arrow-right" />
      </BaseButton>

      <ElDropdown trigger="click" @command="handleCommand">
        <ElButton circle size="small">
          <Icon icon="mdi:dots-vertical" />
        </ElButton>
        <template #dropdown>
          <ElDropdownMenu>
            <ElDropdownItem command="edit">
              <Icon icon="mdi:pencil" />
              编辑
            </ElDropdownItem>
            <ElDropdownItem command="duplicate">
              <Icon icon="mdi:content-copy" />
              复制
            </ElDropdownItem>
            <ElDropdownItem command="settings">
              <Icon icon="mdi:cog" />
              设置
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
import { ElTag, ElButton, ElDropdown, ElDropdownMenu, ElDropdownItem } from 'element-plus'
import type { AppForm } from '@/api/llm/app'

interface Props {
  app: AppForm
}

const props = defineProps<Props>()
const emit = defineEmits<{
  enter: [appId: number]
  edit: [appId: number]
  delete: [appId: number]
}>()

const getModeIcon = (mode: string) => {
  const modeMap: Record<string, string> = {
    chat: 'mdi:message-text',
    completion: 'mdi:text-box',
    workflow: 'mdi:graph'
  }
  return modeMap[mode] || 'mdi:robot'
}

const getModeText = (mode: string) => {
  const modeMap: Record<string, string> = {
    chat: '对话型',
    completion: '文本生成',
    workflow: '工作流'
  }
  return modeMap[mode] || mode
}

const handleClick = () => {
  handleEnter()
}

const handleEnter = () => {
  emit('enter', props.app.id!)
}

const handleCommand = (command: string) => {
  switch (command) {
    case 'edit':
      emit('edit', props.app.id!)
      break
    case 'delete':
      emit('delete', props.app.id!)
      break
    case 'duplicate':
      // TODO: 实现复制功能
      break
    case 'settings':
      // TODO: 跳转到设置页
      break
  }
}
</script>

<style scoped lang="less">
.app-card {
  position: relative;
  padding: 20px;
  border: 1px solid var(--el-border-color);
  border-radius: 12px;
  background: var(--el-bg-color);
  cursor: pointer;
  transition: all 0.3s ease;

  &:hover {
    border-color: var(--el-color-primary);
    box-shadow: 0 4px 16px rgba(0, 0, 0, 0.08);
    transform: translateY(-4px);
  }

  .app-card-header {
    display: flex;
    justify-content: space-between;
    align-items: flex-start;
    margin-bottom: 16px;
  }

  .app-icon {
    width: 56px;
    height: 56px;
    display: flex;
    align-items: center;
    justify-content: center;
    background: linear-gradient(
      135deg,
      var(--el-color-primary-light-9),
      var(--el-color-primary-light-8)
    );
    border-radius: 12px;
    color: var(--el-color-primary);
  }

  .app-card-body {
    margin-bottom: 16px;
    min-height: 80px;

    .app-name {
      margin: 0 0 8px 0;
      font-size: 18px;
      font-weight: 600;
      color: var(--el-text-color-primary);
      overflow: hidden;
      text-overflow: ellipsis;
      white-space: nowrap;
    }

    .app-description {
      margin: 0;
      font-size: 14px;
      line-height: 1.6;
      color: var(--el-text-color-secondary);
      overflow: hidden;
      text-overflow: ellipsis;
      display: -webkit-box;
      -webkit-line-clamp: 2;
      -webkit-box-orient: vertical;
    }
  }

  .app-mode {
    display: flex;
    align-items: center;
    gap: 6px;
    padding: 8px 12px;
    margin-bottom: 16px;
    background: var(--el-fill-color-light);
    border-radius: 6px;
    font-size: 13px;
    color: var(--el-text-color-secondary);
  }

  .app-card-actions {
    display: flex;
    justify-content: space-between;
    align-items: center;
    padding-top: 16px;
    border-top: 1px solid var(--el-border-color-lighter);
  }
}
</style>
