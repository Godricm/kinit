<template>
  <div class="workflow-node node-loop" :class="{ selected }">
    <div class="node-header" style="background-color: #909399">
      <div class="node-icon">
        <el-icon :size="16"><RefreshRight /></el-icon>
      </div>
      <span class="node-title">{{ data.title || '循环' }}</span>
    </div>
    <div class="node-body">
      <div class="loop-info">
        <el-tag size="small" type="info">{{ getLoopTypeLabel(data.loop_type) }}</el-tag>
        <span v-if="data.iterator_variable" class="iterator">
          遍历: {{ data.iterator_variable }}
        </span>
      </div>
    </div>

    <Handle type="target" :position="Position.Left" :id="`${id}-input`" class="handle input" />
    <Handle type="source" :position="Position.Right" :id="`${id}-output`" class="handle" />
  </div>
</template>

<script setup lang="ts">
import { Handle, Position } from '@vue-flow/core'
import type { NodeProps } from '@vue-flow/core'
import { RefreshRight } from '@element-plus/icons-vue'

defineProps<NodeProps>()

const getLoopTypeLabel = (type: string) => {
  const labels: Record<string, string> = {
    foreach: 'ForEach',
    while: 'While',
    times: 'Times'
  }
  return labels[type] || type || 'ForEach'
}
</script>

<style scoped lang="scss">
@import './node-base.scss';

.loop-info {
  display: flex;
  flex-direction: column;
  gap: 6px;
}

.iterator {
  font-size: 12px;
  color: #606266;
}

.handle.input {
  background: #67c23a;
}
</style>

