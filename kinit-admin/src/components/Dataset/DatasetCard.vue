<template>
  <div class="dataset-card" @click="handleClick">
    <div class="card-header">
      <div class="header-left">
        <el-icon class="dataset-icon"><Document /></el-icon>
        <span class="dataset-name" :title="dataset.name">{{ dataset.name }}</span>
      </div>
      <el-dropdown trigger="click" @command="handleCommand" @click.stop>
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
      <p class="dataset-description empty" v-else> 暂无描述 </p>

      <div class="dataset-stats">
        <div class="stat-item">
          <el-icon><Document /></el-icon>
          <span>{{ dataset.document_count || 0 }} 文档</span>
        </div>
        <div class="stat-item">
          <el-icon><EditPen /></el-icon>
          <span>{{ formatNumber(dataset.word_count || 0) }} 字</span>
        </div>
      </div>
    </div>

    <div class="card-footer">
      <el-tag :type="getIndexingType(dataset.indexing_technique)" size="small">
        {{ getIndexingText(dataset.indexing_technique) }}
      </el-tag>
      <span class="create-time">{{ formatTime(dataset.create_datetime) }}</span>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ElIcon, ElButton, ElDropdown, ElDropdownMenu, ElDropdownItem, ElTag } from 'element-plus'
import { Document, MoreFilled, Edit, Delete, EditPen } from '@element-plus/icons-vue'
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
  background: var(--card-bg);
  border-radius: var(--border-radius-lg);
  box-shadow: var(--card-shadow);
  padding: 20px;
  cursor: pointer;
  transition: all var(--transition-duration-base) var(--transition-ease);
  min-height: 240px;
  display: flex;
  flex-direction: column;

  &:hover {
    box-shadow: var(--card-hover-shadow);
    transform: translateY(-2px);
  }

  .card-header {
    display: flex;
    justify-content: space-between;
    align-items: center;
    margin-bottom: 16px;
    padding-bottom: 12px;
    border-bottom: 1px solid var(--border-lighter);

    .header-left {
      display: flex;
      align-items: center;
      flex: 1;
      min-width: 0;

      .dataset-icon {
        font-size: 24px;
        color: var(--color-primary);
        margin-right: 8px;
        flex-shrink: 0;
      }

      .dataset-name {
        font-size: 16px;
        font-weight: 600;
        color: var(--text-primary);
        overflow: hidden;
        text-overflow: ellipsis;
        white-space: nowrap;
      }
    }

    .more-btn {
      color: var(--text-secondary);
      padding: 4px;

      &:hover {
        color: var(--color-primary);
      }
    }
  }

  .card-body {
    flex: 1;
    margin-bottom: 16px;

    .dataset-description {
      font-size: 14px;
      color: var(--text-regular);
      line-height: 1.6;
      margin: 0 0 16px 0;
      display: -webkit-box;
      -webkit-line-clamp: 2;
      -webkit-box-orient: vertical;
      overflow: hidden;

      &.empty {
        color: var(--text-placeholder);
      }
    }

    .dataset-stats {
      display: flex;
      gap: 24px;

      .stat-item {
        display: flex;
        align-items: center;
        gap: 6px;
        font-size: 14px;
        color: var(--text-secondary);

        .el-icon {
          font-size: 16px;
        }
      }
    }
  }

  .card-footer {
    display: flex;
    justify-content: space-between;
    align-items: center;
    padding-top: 12px;
    border-top: 1px solid var(--border-lighter);

    .create-time {
      font-size: 12px;
      color: var(--text-placeholder);
    }
  }
}
</style>
