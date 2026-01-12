<template>
  <div class="dataset-card" @click="handleClick">
    <div class="card-header">
      <div class="header-left">
        <div class="dataset-icon-wrapper">
          <el-icon class="dataset-icon"><Document /></el-icon>
        </div>
        <div class="dataset-info">
          <span class="dataset-name" :title="dataset.name">{{ dataset.name }}</span>
          <el-tag
            :type="getIndexingType(dataset.indexing_technique)"
            size="small"
            class="technique-tag"
          >
            {{ getIndexingText(dataset.indexing_technique) }}
          </el-tag>
        </div>
      </div>
      <el-dropdown trigger="click" @command="handleCommand" @click.stop placement="bottom-end">
        <el-button link class="more-btn" @click.stop>
          <el-icon><MoreFilled /></el-icon>
        </el-button>
        <template #dropdown>
          <el-dropdown-menu @click.stop>
            <el-dropdown-item command="edit">
              <el-icon><Edit /></el-icon>
              <span>编辑</span>
            </el-dropdown-item>
            <el-dropdown-item command="documents">
              <el-icon><Document /></el-icon>
              <span>查看文档</span>
            </el-dropdown-item>
            <el-dropdown-item command="delete" divided>
              <el-icon><Delete /></el-icon>
              <span>删除</span>
            </el-dropdown-item>
          </el-dropdown-menu>
        </template>
      </el-dropdown>
    </div>

    <div class="card-body">
      <p class="dataset-description" v-if="dataset.description" :title="dataset.description">
        {{ dataset.description }}
      </p>
      <p class="dataset-description empty" v-else>暂无描述</p>
    </div>

    <div class="card-footer">
      <div class="stats-row">
        <div class="stat-item">
          <div class="stat-icon document">
            <el-icon><Document /></el-icon>
          </div>
          <div class="stat-content">
            <div class="stat-value">{{ dataset.document_count || 0 }}</div>
            <div class="stat-label">文档</div>
          </div>
        </div>
        <div class="stat-divider"></div>
        <div class="stat-item">
          <div class="stat-icon words">
            <el-icon><EditPen /></el-icon>
          </div>
          <div class="stat-content">
            <div class="stat-value">{{ formatNumber(dataset.word_count || 0) }}</div>
            <div class="stat-label">字数</div>
          </div>
        </div>
      </div>
      <div class="create-time">
        <el-icon class="time-icon"><Clock /></el-icon>
        <span>{{ formatTime(dataset.create_datetime) }}</span>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ElIcon, ElButton, ElDropdown, ElDropdownMenu, ElDropdownItem, ElTag } from 'element-plus'
import { Document, MoreFilled, Edit, Delete, EditPen, Clock } from '@element-plus/icons-vue'
import { formatNumber } from '@/utils/format'
import { formatRelativeTime } from '@/utils/time'
import { INDEXING_TECHNIQUE_TEXT, INDEXING_TECHNIQUE_TAG_TYPE } from '@/utils/constants'

interface Props {
  dataset: {
    id: string | number
    name: string
    description?: string
    indexing_technique?: string
    document_count?: number
    word_count?: number
    create_datetime?: string
    [key: string]: any
  }
}

const props = defineProps<Props>()

const emit = defineEmits<{
  click: [dataset: Props['dataset']]
  edit: [dataset: Props['dataset']]
  delete: [dataset: Props['dataset']]
  viewDocuments: [dataset: Props['dataset']]
}>()

const handleClick = () => {
  // 点击卡片时打开文档管理界面
  emit('click', props.dataset)
  emit('viewDocuments', props.dataset)
}

const handleCommand = (command: string) => {
  switch (command) {
    case 'edit':
      emit('edit', props.dataset)
      break
    case 'documents':
      emit('viewDocuments', props.dataset)
      break
    case 'delete':
      emit('delete', props.dataset)
      break
  }
}

const getIndexingType = (technique?: string): string => {
  if (!technique) return 'info'
  return INDEXING_TECHNIQUE_TAG_TYPE[technique] || 'info'
}

const getIndexingText = (technique?: string): string => {
  if (!technique) return '-'
  return INDEXING_TECHNIQUE_TEXT[technique] || technique
}

const formatTime = (time?: string): string => {
  if (!time) return '-'
  return formatRelativeTime(time)
}
</script>

<style scoped lang="scss">
.dataset-card {
  background: #ffffff;
  border: 1px solid #e5e7eb;
  border-radius: 16px;
  padding: 24px;
  cursor: pointer;
  transition: all 0.3s cubic-bezier(0.4, 0, 0.2, 1);
  min-height: 260px;
  display: flex;
  flex-direction: column;
  position: relative;
  overflow: hidden;

  // 悬停渐变背景
  &::before {
    content: '';
    position: absolute;
    top: 0;
    left: 0;
    right: 0;
    height: 4px;
    background: linear-gradient(90deg, #667eea 0%, #764ba2 100%);
    transform: scaleX(0);
    transform-origin: left;
    transition: transform 0.3s ease;
  }

  &:hover {
    transform: translateY(-4px);
    box-shadow: 0 12px 24px rgba(0, 0, 0, 0.1);
    border-color: #d1d5db;

    &::before {
      transform: scaleX(1);
    }

    .dataset-icon-wrapper {
      background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
      transform: scale(1.05);

      .dataset-icon {
        color: #ffffff;
      }
    }

    .more-btn {
      opacity: 1;
    }
  }

  .card-header {
    display: flex;
    justify-content: space-between;
    align-items: flex-start;
    margin-bottom: 16px;

    .header-left {
      display: flex;
      align-items: flex-start;
      gap: 12px;
      flex: 1;
      min-width: 0;

      .dataset-icon-wrapper {
        width: 44px;
        height: 44px;
        border-radius: 12px;
        background: #f3f4f6;
        display: flex;
        align-items: center;
        justify-content: center;
        flex-shrink: 0;
        transition: all 0.3s cubic-bezier(0.4, 0, 0.2, 1);

        .dataset-icon {
          font-size: 22px;
          color: #6b7280;
          transition: all 0.3s ease;
        }
      }

      .dataset-info {
        flex: 1;
        min-width: 0;

        .dataset-name {
          display: block;
          font-size: 16px;
          font-weight: 600;
          color: #111827;
          overflow: hidden;
          text-overflow: ellipsis;
          white-space: nowrap;
          margin-bottom: 6px;
          line-height: 1.4;
        }

        .technique-tag {
          border-radius: 6px;
          font-weight: 500;
          font-size: 12px;
        }
      }
    }

    .more-btn {
      color: #9ca3af;
      padding: 6px;
      border-radius: 8px;
      opacity: 0;
      transition: all 0.3s ease;
      flex-shrink: 0;

      &:hover {
        color: #667eea;
        background: #f3f4f6;
      }
    }
  }

  .card-body {
    flex: 1;
    margin-bottom: 20px;

    .dataset-description {
      font-size: 14px;
      color: #6b7280;
      line-height: 1.6;
      margin: 0;
      display: -webkit-box;
      -webkit-line-clamp: 3;
      -webkit-box-orient: vertical;
      overflow: hidden;
      min-height: 63px; // 3行的高度

      &.empty {
        color: #d1d5db;
        font-style: italic;
      }
    }
  }

  .card-footer {
    border-top: 1px solid #f3f4f6;
    padding-top: 16px;

    .stats-row {
      display: flex;
      gap: 20px;
      margin-bottom: 12px;

      .stat-item {
        display: flex;
        align-items: center;
        gap: 10px;
        flex: 1;

        .stat-icon {
          width: 36px;
          height: 36px;
          border-radius: 10px;
          display: flex;
          align-items: center;
          justify-content: center;
          flex-shrink: 0;

          .el-icon {
            font-size: 18px;
            color: #ffffff;
          }

          &.document {
            background: linear-gradient(135deg, #f093fb 0%, #f5576c 100%);
          }

          &.words {
            background: linear-gradient(135deg, #4facfe 0%, #00f2fe 100%);
          }
        }

        .stat-content {
          .stat-value {
            font-size: 18px;
            font-weight: 600;
            color: #111827;
            line-height: 1;
            margin-bottom: 2px;
          }

          .stat-label {
            font-size: 12px;
            color: #9ca3af;
            line-height: 1;
          }
        }
      }

      .stat-divider {
        width: 1px;
        background: #e5e7eb;
        margin: 4px 0;
      }
    }

    .create-time {
      display: flex;
      align-items: center;
      gap: 6px;
      font-size: 12px;
      color: #9ca3af;

      .time-icon {
        font-size: 14px;
      }
    }
  }
}

// 响应式调整
@media (max-width: 767px) {
  .dataset-card {
    padding: 20px;

    .card-header {
      .more-btn {
        opacity: 1; // 移动端始终显示
      }
    }

    .card-footer {
      .stats-row {
        gap: 12px;

        .stat-item {
          .stat-icon {
            width: 32px;
            height: 32px;

            .el-icon {
              font-size: 16px;
            }
          }

          .stat-content {
            .stat-value {
              font-size: 16px;
            }
          }
        }
      }
    }
  }
}
</style>
