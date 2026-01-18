<template>
  <div class="dataset-info-card" v-if="dataset">
    <div class="info-header">
      <el-icon class="info-icon"><Document /></el-icon>
      <div class="info-content">
        <h3 class="info-title">{{ dataset.name }}</h3>
        <p class="info-description" v-if="dataset.description">
          {{ dataset.description }}
        </p>
      </div>
    </div>
    <div class="info-stats">
      <div class="stat-item">
        <span class="stat-value">{{ dataset.document_count || 0 }}</span>
        <span class="stat-label">文档</span>
      </div>
      <div class="stat-item">
        <span class="stat-value">{{ formatNumber(dataset.word_count || 0) }}</span>
        <span class="stat-label">总字数</span>
      </div>
      <div class="stat-item">
        <el-tag :type="getIndexingType(dataset.indexing_technique)" size="small">
          {{ getIndexingText(dataset.indexing_technique) }}
        </el-tag>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ElIcon, ElTag } from 'element-plus'
import { Document } from '@element-plus/icons-vue'
import { formatNumber } from '@/utils/format'
import { INDEXING_TECHNIQUE_TEXT, INDEXING_TECHNIQUE_TAG_TYPE, type ElTagType } from '@/utils/constants'

interface Props {
  dataset: {
    id: string | number
    name: string
    description?: string
    indexing_technique?: string
    document_count?: number
    word_count?: number
    [key: string]: any
  } | null
}

defineProps<Props>()

const getIndexingType = (technique?: string): ElTagType => {
  if (!technique) return 'info'
  return INDEXING_TECHNIQUE_TAG_TYPE[technique] || 'info'
}

const getIndexingText = (technique?: string): string => {
  if (!technique) return '-'
  return INDEXING_TECHNIQUE_TEXT[technique] || technique
}
</script>

<style scoped lang="scss">
.dataset-info-card {
  background: var(--bg-primary);
  border-radius: var(--border-radius-lg);
  padding: 20px;
  margin-bottom: 16px;
  border: 1px solid var(--border-lighter);

  .info-header {
    display: flex;
    align-items: flex-start;
    gap: 12px;
    margin-bottom: 16px;

    .info-icon {
      font-size: 32px;
      color: var(--color-primary);
      flex-shrink: 0;
      margin-top: 4px;
    }

    .info-content {
      flex: 1;
      min-width: 0;

      .info-title {
        font-size: 18px;
        font-weight: 600;
        color: var(--text-primary);
        margin: 0 0 8px 0;
        overflow: hidden;
        text-overflow: ellipsis;
        white-space: nowrap;
      }

      .info-description {
        font-size: 14px;
        color: var(--text-secondary);
        line-height: 1.6;
        margin: 0;
        display: -webkit-box;
        -webkit-line-clamp: 2;
        -webkit-box-orient: vertical;
        overflow: hidden;
      }
    }
  }

  .info-stats {
    display: flex;
    align-items: center;
    gap: 32px;
    padding-top: 16px;
    border-top: 1px solid var(--border-lighter);

    .stat-item {
      display: flex;
      flex-direction: column;
      gap: 4px;

      .stat-value {
        font-size: 20px;
        font-weight: 600;
        color: var(--text-primary);
      }

      .stat-label {
        font-size: 12px;
        color: var(--text-secondary);
      }
    }
  }
}
</style>
