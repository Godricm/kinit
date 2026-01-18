<template>
  <div class="workflow-node node-human" :class="{ selected }">
    <div class="node-header" style="background-color: #9c27b0">
      <div class="node-icon">
        <el-icon :size="16"><User /></el-icon>
      </div>
      <span class="node-title">{{ data.title || '人工审批' }}</span>
    </div>
    <div class="node-body">
      <el-tag size="small" :type="getActionType(data.action_type)">
        {{ getActionLabel(data.action_type) }}
      </el-tag>
      <div v-if="data.assignees?.length" class="assignees">
        <el-icon :size="12"><UserFilled /></el-icon>
        {{ data.assignees.length }} 人
      </div>
      <div v-if="data.timeout_hours" class="timeout">
        超时: {{ data.timeout_hours }}h
      </div>
    </div>

    <Handle type="target" :position="Position.Left" :id="`${id}-input`" class="handle input" />
    <Handle
      type="source"
      :position="Position.Right"
      :id="`${id}-approved`"
      class="handle approved"
      :style="{ top: '35%' }"
    />
    <Handle
      type="source"
      :position="Position.Right"
      :id="`${id}-rejected`"
      class="handle rejected"
      :style="{ top: '65%' }"
    />
  </div>
</template>

<script setup lang="ts">
import { Handle, Position } from '@vue-flow/core'
import type { NodeProps } from '@vue-flow/core'
import { User, UserFilled } from '@element-plus/icons-vue'

defineProps<NodeProps>()

type ElTagType = 'primary' | 'success' | 'warning' | 'info' | 'danger'

const getActionType = (type: string): ElTagType => {
  const types: Record<string, ElTagType> = {
    approval: 'warning',
    input: 'primary',
    review: 'info',
    custom: 'info'
  }
  return types[type] || 'info'
}

const getActionLabel = (type: string) => {
  const labels: Record<string, string> = {
    approval: '审批',
    input: '输入',
    review: '审核',
    custom: '自定义'
  }
  return labels[type] || '审批'
}
</script>

<style scoped lang="scss">
@import './node-base.scss';

.assignees,
.timeout {
  font-size: 11px;
  color: #909399;
  display: flex;
  align-items: center;
  gap: 4px;
}

.handle.input {
  background: #67c23a;
}

.handle.approved {
  background: #67c23a;
}

.handle.rejected {
  background: #f56c6c;
}
</style>

