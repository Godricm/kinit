<template>
  <div class="overview-page">
    <el-descriptions :column="2" border>
      <el-descriptions-item label="应用ID">{{ appDetail?.id || '-' }}</el-descriptions-item>
      <el-descriptions-item label="应用名称">{{ appDetail?.name || '-' }}</el-descriptions-item>
      <el-descriptions-item label="应用类型">
        <el-tag :type="getModeTagType(appDetail?.mode)" size="small">
          {{ getModeText(appDetail?.mode) }}
        </el-tag>
      </el-descriptions-item>
      <el-descriptions-item label="应用状态">
        <el-tag :type="getStatusTagType(appDetail?.status)" size="small">
          {{ getStatusText(appDetail?.status) }}
        </el-tag>
      </el-descriptions-item>
      <el-descriptions-item label="公开性">
        <el-tag :type="appDetail?.is_public ? 'success' : 'info'" size="small">
          {{ appDetail?.is_public ? '公开' : '私有' }}
        </el-tag>
      </el-descriptions-item>
      <el-descriptions-item label="创建者">{{
        appDetail?.author_name || '-'
      }}</el-descriptions-item>
      <el-descriptions-item label="创建时间">{{
        formatTime(appDetail?.create_datetime)
      }}</el-descriptions-item>
      <el-descriptions-item label="更新时间">{{
        formatTime(appDetail?.update_datetime)
      }}</el-descriptions-item>
      <el-descriptions-item label="应用描述" :span="2">
        {{ appDetail?.description || '暂无描述' }}
      </el-descriptions-item>
    </el-descriptions>

    <!-- 未来扩展：统计信息 -->
    <!-- <el-card shadow="never" class="stats-card" style="margin-top: 24px">
      <template #header>
        <span>使用统计</span>
      </template>
      <el-row :gutter="20">
        <el-col :span="6">
          <div class="stat-item">
            <div class="stat-value">0</div>
            <div class="stat-label">对话数</div>
          </div>
        </el-col>
        <el-col :span="6">
          <div class="stat-item">
            <div class="stat-value">0</div>
            <div class="stat-label">用户数</div>
          </div>
        </el-col>
      </el-row>
    </el-card> -->
  </div>
</template>

<script setup lang="ts">
import { ElDescriptions, ElDescriptionsItem, ElTag } from 'element-plus'
import { formatDateTime } from '@/utils/time'

defineProps<{
  appDetail: any
}>()

const formatTime = (time?: string): string => {
  if (!time) return '-'
  return formatDateTime(time, 'YYYY-MM-DD HH:mm:ss')
}

type ElTagType = 'primary' | 'success' | 'warning' | 'info' | 'danger'

const getModeTagType = (mode?: string): ElTagType => {
  const typeMap: Record<string, ElTagType> = {
    chat: 'primary',
    completion: 'success',
    agent: 'warning',
    workflow: 'info'
  }
  return typeMap[mode || ''] || 'info'
}

const getModeText = (mode?: string): string => {
  const textMap: Record<string, string> = {
    chat: '对话',
    completion: '补全',
    agent: '智能体',
    workflow: '工作流'
  }
  return textMap[mode || ''] || mode || ''
}

const getStatusTagType = (status?: string): ElTagType => {
  const typeMap: Record<string, ElTagType> = {
    draft: 'info',
    published: 'success',
    archived: 'warning'
  }
  return typeMap[status || ''] || 'info'
}

const getStatusText = (status?: string): string => {
  const textMap: Record<string, string> = {
    draft: '草稿',
    published: '已发布',
    archived: '已归档'
  }
  return textMap[status || ''] || status || ''
}
</script>

<style scoped lang="scss">
.overview-page {
  .stats-card {
    .stat-item {
      text-align: center;

      .stat-value {
        font-size: 32px;
        font-weight: 600;
        color: var(--color-primary, #3b82f6);
        margin-bottom: 8px;
      }

      .stat-label {
        font-size: 14px;
        color: var(--text-secondary, #6b7280);
      }
    }
  }
}
</style>
