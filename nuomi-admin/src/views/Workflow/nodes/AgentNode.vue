<template>
  <div class="workflow-node node-agent" :class="{ selected }">
    <div class="node-header" style="background-color: #673ab7">
      <div class="node-icon">
        <el-icon :size="16"><MagicStick /></el-icon>
      </div>
      <span class="node-title">{{ data.title || 'Agent' }}</span>
    </div>
    <div class="node-body">
      <div class="agent-info">
        <el-tag size="small" type="info">{{ getAgentTypeLabel(data.agent?.type) }}</el-tag>
        <span v-if="data.tool_ids?.length" class="tool-count">
          {{ data.tool_ids.length }} 个工具
        </span>
      </div>
      <div v-if="data.input?.query" class="query-preview">
        {{ truncate(data.input.query, 30) }}
      </div>
    </div>

    <Handle type="target" :position="Position.Left" :id="`${id}-input`" class="handle input" />
    <Handle type="source" :position="Position.Right" :id="`${id}-output`" class="handle" />
  </div>
</template>

<script setup lang="ts">
import { Handle, Position } from '@vue-flow/core'
import type { NodeProps } from '@vue-flow/core'
import { MagicStick } from '@element-plus/icons-vue'

defineProps<NodeProps>()

const getAgentTypeLabel = (type: string) => {
  const labels: Record<string, string> = {
    react: 'ReAct',
    function_calling: 'Function Call',
    plan_solve: 'Plan & Solve',
    reflection: 'Reflection'
  }
  return labels[type] || type || 'ReAct'
}

const truncate = (text: string, length: number) => {
  if (!text) return ''
  return text.length > length ? text.substring(0, length) + '...' : text
}
</script>

<style scoped lang="scss">
@import './node-base.scss';

.agent-info {
  display: flex;
  align-items: center;
  gap: 8px;
  margin-bottom: 6px;
}

.tool-count {
  font-size: 11px;
  color: #909399;
}

.query-preview {
  font-size: 12px;
  color: #606266;
  background: #f5f7fa;
  padding: 4px 8px;
  border-radius: 4px;
}

.handle.input {
  background: #67c23a;
}
</style>

