<template>
  <div class="workflow-node node-template" :class="{ selected }">
    <div class="node-header" style="background-color: #795548">
      <div class="node-icon">
        <el-icon :size="16"><Document /></el-icon>
      </div>
      <span class="node-title">{{ data.title || '模板' }}</span>
    </div>
    <div class="node-body">
      <div v-if="data.template" class="template-preview">
        {{ truncate(data.template, 40) }}
      </div>
      <div v-else class="empty-hint">点击编写模板</div>
    </div>

    <Handle type="target" :position="Position.Left" :id="`${id}-input`" class="handle input" />
    <Handle type="source" :position="Position.Right" :id="`${id}-output`" class="handle" />
  </div>
</template>

<script setup lang="ts">
import { Handle, Position } from '@vue-flow/core'
import type { NodeProps } from '@vue-flow/core'
import { Document } from '@element-plus/icons-vue'

defineProps<NodeProps>()

const truncate = (text: string, length: number) => {
  if (!text) return ''
  return text.length > length ? text.substring(0, length) + '...' : text
}
</script>

<style scoped lang="scss">
@import './node-base.scss';

.template-preview {
  font-size: 12px;
  color: #606266;
  background: #f5f7fa;
  padding: 6px 8px;
  border-radius: 4px;
  word-break: break-all;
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

