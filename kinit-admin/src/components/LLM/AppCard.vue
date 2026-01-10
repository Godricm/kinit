<template>
  <div class="app-card group" :class="{ invalid: app.status === 'archived' }" @click="handleClick">
    <!-- 卡片头部 (66px) -->
    <div class="card-header">
      <div class="header-left">
        <div class="app-icon-wrapper">
          <div class="app-icon" :style="getIconStyle()">
            <img v-if="app.icon" :src="app.icon" :alt="app.name" />
            <span v-else-if="app.icon_emoji" class="icon-emoji">{{ app.icon_emoji }}</span>
            <el-icon v-else :size="24"><Grid /></el-icon>
          </div>
          <!-- 应用类型图标（右下角） -->
          <div class="app-type-icon" :class="`type-${app.mode}`">
            <el-icon :size="12"><component :is="getModeIcon(app.mode)" /></el-icon>
          </div>
        </div>
        <div class="app-info">
          <div class="app-name" :title="app.name">{{ app.name }}</div>
          <div class="app-meta">
            <span class="author">{{ app.author_name || '未知' }}</span>
            <span class="separator">·</span>
            <span class="time">{{ formatTime(app.update_datetime || app.create_datetime) }}</span>
          </div>
        </div>
      </div>
      <div class="header-right">
        <el-tag v-if="app.is_public" type="success" size="small" class="access-tag" title="公开"
          >公开</el-tag
        >
        <el-tag v-else type="info" size="small" class="access-tag" title="私有">私有</el-tag>
      </div>
    </div>

    <!-- 卡片主体 (90px) -->
    <div class="card-body">
      <div class="app-description" :title="app.description">
        {{ app.description || '暂无描述' }}
      </div>
    </div>

    <!-- 卡片底部 (42px, absolute) -->
    <div class="card-footer">
      <div class="footer-left">
        <el-tag :type="getModeTagType(app.mode)" size="small" class="mode-tag">
          {{ getModeText(app.mode) }}
        </el-tag>
        <el-tag :type="getStatusTagType(app.status)" size="small" class="status-tag">
          {{ getStatusText(app.status) }}
        </el-tag>
      </div>
      <div class="footer-right" @click.stop>
        <el-dropdown trigger="click" @command="handleCommand" @click.stop>
          <el-button link class="more-btn">
            <el-icon><MoreFilled /></el-icon>
          </el-button>
          <template #dropdown>
            <el-dropdown-menu>
              <el-dropdown-item command="edit">
                <el-icon><Edit /></el-icon>
                <span>编辑</span>
              </el-dropdown-item>
              <el-dropdown-item v-if="app.status === 'draft'" command="publish">
                <el-icon><Upload /></el-icon>
                <span>发布</span>
              </el-dropdown-item>
              <el-dropdown-item v-if="app.status === 'published'" command="archive">
                <el-icon><Box /></el-icon>
                <span>归档</span>
              </el-dropdown-item>
              <el-dropdown-item command="delete" divided>
                <el-icon><Delete /></el-icon>
                <span>删除</span>
              </el-dropdown-item>
            </el-dropdown-menu>
          </template>
        </el-dropdown>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import {
  Grid,
  MoreFilled,
  Edit,
  Delete,
  Upload,
  Box,
  ChatDotRound,
  Document,
  Connection
} from '@element-plus/icons-vue'
import { computed } from 'vue'
import { formatRelativeTime } from '@/utils/time'
import { ElTag, ElButton, ElIcon, ElDropdown, ElDropdownMenu, ElDropdownItem } from 'element-plus'

interface Props {
  app: {
    id: string | number
    name: string
    description?: string
    icon?: string
    icon_emoji?: string
    icon_background?: string
    mode: string
    status: string
    is_public: boolean
    author_name?: string
    create_datetime?: string
    update_datetime?: string
    conversation_count?: number
    user_count?: number
    [key: string]: any
  }
}

const props = defineProps<Props>()

const emit = defineEmits<{
  click: [app: Props['app']]
  edit: [app: Props['app']]
  publish: [app: Props['app']]
  archive: [app: Props['app']]
  delete: [app: Props['app']]
}>()

const handleClick = (event: Event) => {
  // 如果点击的是下拉菜单或操作按钮，不触发卡片点击事件
  const target = event.target as HTMLElement
  if (
    target.closest('.el-dropdown') ||
    target.closest('.more-btn') ||
    target.closest('.footer-right')
  ) {
    return
  }
  emit('click', props.app, event)
}

const handleCommand = (command: string) => {
  switch (command) {
    case 'edit':
      emit('edit', props.app)
      break
    case 'publish':
      emit('publish', props.app)
      break
    case 'archive':
      emit('archive', props.app)
      break
    case 'delete':
      emit('delete', props.app)
      break
  }
}

const formatTime = (time?: string): string => {
  if (!time) return '-'
  return formatRelativeTime(time)
}

const getIconStyle = () => {
  const background = props.app.icon_background || '#3b82f6'
  return {
    backgroundColor: background
  }
}

const getModeIcon = (mode: string) => {
  const iconMap: Record<string, any> = {
    chat: ChatDotRound,
    completion: Document,
    agent: ChatDotRound,
    workflow: Connection
  }
  return iconMap[mode] || Grid
}

const getModeTagType = (mode: string): string => {
  const typeMap: Record<string, 'primary' | 'success' | 'warning' | 'info' | 'danger'> = {
    chat: 'primary',
    completion: 'success',
    agent: 'warning',
    workflow: 'info'
  }
  return typeMap[mode] || 'info'
}

const getModeText = (mode: string): string => {
  const textMap: Record<string, string> = {
    chat: '对话',
    completion: '补全',
    agent: '智能体',
    workflow: '工作流'
  }
  return textMap[mode] || mode
}

const getStatusTagType = (status: string): string => {
  const typeMap: Record<string, 'primary' | 'success' | 'warning' | 'info' | 'danger'> = {
    draft: 'info',
    published: 'success',
    archived: 'warning'
  }
  return typeMap[status] || 'info'
}

const getStatusText = (status: string): string => {
  const textMap: Record<string, string> = {
    draft: '草稿',
    published: '已发布',
    archived: '已归档'
  }
  return textMap[status] || status
}
</script>

<style scoped lang="scss">
.app-card {
  position: relative;
  background: var(--card-bg, #fff);
  border: 1px solid var(--border-light, #e5e7eb);
  border-radius: 12px;
  box-shadow: 0 1px 2px 0 rgba(0, 0, 0, 0.05);
  padding: 0;
  cursor: pointer;
  transition: all 0.2s ease-in-out;
  height: 160px;
  display: flex;
  flex-direction: column;
  overflow: hidden;

  &:hover {
    box-shadow:
      0 10px 15px -3px rgba(0, 0, 0, 0.1),
      0 4px 6px -2px rgba(0, 0, 0, 0.05);
    transform: translateY(-1px);
  }

  &.invalid {
    opacity: 0.6;
  }

  .card-header {
    height: 66px;
    padding: 14px;
    display: flex;
    align-items: center;
    gap: 12px;
    flex-shrink: 0;

    .header-left {
      display: flex;
      align-items: center;
      gap: 12px;
      flex: 1;
      min-width: 0;

      .app-icon-wrapper {
        position: relative;
        flex-shrink: 0;
      }

      .app-icon {
        width: 40px;
        height: 40px;
        border-radius: 50%;
        display: flex;
        align-items: center;
        justify-content: center;
        flex-shrink: 0;
        overflow: hidden;
        background: var(--color-primary-light-9, #dbeafe);
        transition: transform 0.2s ease;

        img {
          width: 100%;
          height: 100%;
          object-fit: cover;
        }

        .icon-emoji {
          font-size: 24px;
          line-height: 1;
        }

        :deep(.el-icon) {
          color: var(--color-primary, #3b82f6);
          font-size: 24px;
        }
      }

      .app-type-icon {
        position: absolute;
        bottom: -2px;
        right: -2px;
        width: 16px;
        height: 16px;
        border-radius: 4px;
        background: var(--card-bg, #fff);
        border: 1px solid var(--border-light, #e5e7eb);
        box-shadow: 0 1px 2px 0 rgba(0, 0, 0, 0.05);
        display: flex;
        align-items: center;
        justify-content: center;

        :deep(.el-icon) {
          color: var(--text-secondary, #6b7280);
        }

        &.type-chat {
          :deep(.el-icon) {
            color: #3b82f6;
          }
        }

        &.type-completion {
          :deep(.el-icon) {
            color: #10b981;
          }
        }

        &.type-agent {
          :deep(.el-icon) {
            color: #f59e0b;
          }
        }

        &.type-workflow {
          :deep(.el-icon) {
            color: #8b5cf6;
          }
        }
      }

      .app-info {
        flex: 1;
        min-width: 0;

        .app-name {
          font-size: 14px;
          font-weight: 600;
          color: var(--text-primary, #111827);
          line-height: 20px;
          overflow: hidden;
          text-overflow: ellipsis;
          white-space: nowrap;
          margin-bottom: 4px;
        }

        .app-meta {
          font-size: 10px;
          font-weight: 500;
          color: var(--text-tertiary, #9ca3af);
          line-height: 18px;
          display: flex;
          align-items: center;
          gap: 4px;

          .author,
          .time {
            overflow: hidden;
            text-overflow: ellipsis;
            white-space: nowrap;
          }

          .separator {
            flex-shrink: 0;
          }
        }
      }
    }

    .header-right {
      flex-shrink: 0;

      .access-tag {
        font-size: 11px;
        padding: 0 6px;
      }
    }
  }

  .card-body {
    height: 90px;
    padding: 0 14px;
    flex-shrink: 0;

    .app-description {
      font-size: 12px;
      color: var(--text-tertiary, #9ca3af);
      line-height: 1.5;
      overflow: hidden;
      display: -webkit-box;
      -webkit-line-clamp: 2;
      -webkit-box-orient: vertical;
      margin: 0;
    }
  }

  .card-footer {
    position: absolute;
    bottom: 0;
    left: 0;
    right: 0;
    height: 42px;
    padding: 6px 14px;
    display: flex;
    align-items: center;
    justify-content: space-between;
    border-top: 1px solid var(--border-lighter, #f3f4f6);
    background: var(--card-bg, #fff);

    .footer-left {
      display: flex;
      align-items: center;
      gap: 8px;
      flex: 1;
      min-width: 0;

      .mode-tag,
      .status-tag {
        font-size: 12px;
        padding: 2px 8px;
      }
    }

    .footer-right {
      flex-shrink: 0;

      .more-btn {
        display: none;
        color: var(--text-secondary, #6b7280);
        padding: 4px;
        width: 32px;
        height: 32px;

        &:hover {
          color: var(--color-primary, #3b82f6);
          background: var(--state-base-hover, #f3f4f6);
        }
      }
    }
  }

  // 悬停时显示操作按钮
  &:hover .card-footer .footer-right .more-btn {
    display: inline-flex;
  }
}
</style>
