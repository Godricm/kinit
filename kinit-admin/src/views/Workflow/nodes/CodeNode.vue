<template>
  <div class="workflow-node node-code" :class="{ selected }">
    <div class="node-header" style="background-color: #9c27b0">
      <div class="node-icon">
        <el-icon :size="16"><EditPen /></el-icon>
      </div>
      <span class="node-title">{{ data.title || '代码' }}</span>
    </div>
    <div class="node-body">
      <div class="code-info">
        <el-tag size="small" type="info">{{ data.language || 'python' }}</el-tag>
      </div>
      <div class="code-preview" v-if="data.code">
        {{ truncate(data.code, 40) }}
      </div>
      <div v-else class="empty-hint">点击编写代码</div>
    </div>

    <Handle type="target" :position="Position.Left" :id="`${id}-input`" class="handle input" />
    <Handle type="source" :position="Position.Right" :id="`${id}-output`" class="handle" />
  </div>
</template>

<script setup lang="ts">
import { Handle, Position } from '@vue-flow/core'
import type { NodeProps } from '@vue-flow/core'
import { EditPen } from '@element-plus/icons-vue'

defineProps<NodeProps>()

const truncate = (text: string, length: number) => {
  if (!text) return ''
  const firstLine = text.split('\n')[0]
  return firstLine.length > length ? firstLine.substring(0, length) + '...' : firstLine
}
</script>

<style scoped lang="scss">
@import './node-base.scss';

.code-info {
  margin-bottom: 8px;
}

.code-preview {
  font-size: 11px;
  font-family: 'Monaco', 'Menlo', monospace;
  color: #606266;
  background: #f5f7fa;
  padding: 4px 8px;
  border-radius: 4px;
}

.empty-hint {
  font-size: 12px;
  color: #c0c4cc;
  text-align: center;
}

.handle.input {
  background: #67c23a;
}
</style>

