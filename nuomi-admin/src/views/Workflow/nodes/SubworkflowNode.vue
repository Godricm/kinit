<template>
  <div class="workflow-node node-subworkflow" :class="{ selected }">
    <div class="node-header" style="background-color: #00acc1">
      <div class="node-icon">
        <el-icon :size="16"><Files /></el-icon>
      </div>
      <span class="node-title">{{ data.title || '子工作流' }}</span>
    </div>
    <div class="node-body">
      <div v-if="data.workflow_id" class="workflow-info">
        <el-tag size="small" type="info">ID: {{ data.workflow_id }}</el-tag>
        <span v-if="data.workflow_version" class="version">v{{ data.workflow_version }}</span>
      </div>
      <div v-else class="empty-hint">点击选择工作流</div>
      <div v-if="data.async" class="async-badge">
        <el-tag size="small" type="warning">异步</el-tag>
      </div>
    </div>

    <Handle type="target" :position="Position.Left" :id="`${id}-input`" class="handle input" />
    <Handle type="source" :position="Position.Right" :id="`${id}-output`" class="handle" />
  </div>
</template>

<script setup lang="ts">
import { Handle, Position } from '@vue-flow/core'
import type { NodeProps } from '@vue-flow/core'
import { Files } from '@element-plus/icons-vue'

defineProps<NodeProps>()
</script>

<style scoped lang="scss">
@import './node-base.scss';

.workflow-info {
  display: flex;
  align-items: center;
  gap: 8px;
}

.version {
  font-size: 11px;
  color: #909399;
}

.empty-hint {
  font-size: 12px;
  color: #c0c4cc;
}

.async-badge {
  margin-top: 4px;
}

.handle.input {
  background: #67c23a;
}
</style>

