<template>
  <div class="workflow-node node-wait" :class="{ selected }">
    <div class="node-header" style="background-color: #607d8b">
      <div class="node-icon">
        <el-icon :size="16"><Clock /></el-icon>
      </div>
      <span class="node-title">{{ data.title || '等待' }}</span>
    </div>
    <div class="node-body">
      <el-tag size="small">{{ getWaitTypeLabel(data.wait_type) }}</el-tag>
      <div v-if="data.wait_type === 'duration'" class="wait-info">
        {{ formatDuration(data.duration_seconds) }}
      </div>
      <div v-else-if="data.wait_type === 'datetime'" class="wait-info">
        {{ formatDatetime(data.target_datetime) }}
      </div>
      <div v-else-if="data.wait_type === 'event'" class="wait-info">
        事件: {{ data.event_name || '...' }}
      </div>
    </div>

    <Handle type="target" :position="Position.Left" :id="`${id}-input`" class="handle input" />
    <Handle type="source" :position="Position.Right" :id="`${id}-output`" class="handle" />
  </div>
</template>

<script setup lang="ts">
import { Handle, Position } from '@vue-flow/core'
import type { NodeProps } from '@vue-flow/core'
import { Clock } from '@element-plus/icons-vue'

defineProps<NodeProps>()

const getWaitTypeLabel = (type: string) => {
  const labels: Record<string, string> = {
    duration: '延时',
    datetime: '定时',
    event: '事件'
  }
  return labels[type] || '延时'
}

const formatDuration = (seconds: number) => {
  if (!seconds) return '...'
  if (seconds < 60) return `${seconds}秒`
  if (seconds < 3600) return `${Math.floor(seconds / 60)}分钟`
  return `${Math.floor(seconds / 3600)}小时`
}

const formatDatetime = (datetime: string) => {
  if (!datetime) return '...'
  return new Date(datetime).toLocaleString()
}
</script>

<style scoped lang="scss">
@import './node-base.scss';

.wait-info {
  font-size: 11px;
  color: #606266;
  margin-top: 4px;
}

.handle.input {
  background: #67c23a;
}
</style>

