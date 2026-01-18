<template>
  <div class="workflow-node node-http" :class="{ selected }">
    <div class="node-header" style="background-color: #00bcd4">
      <div class="node-icon">
        <el-icon :size="16"><Link /></el-icon>
      </div>
      <span class="node-title">{{ data.title || 'HTTP' }}</span>
    </div>
    <div class="node-body">
      <div class="http-info" v-if="data.url">
        <el-tag size="small" :type="getMethodType(data.method)">{{ data.method || 'GET' }}</el-tag>
        <span class="url">{{ truncate(data.url, 25) }}</span>
      </div>
      <div v-else class="empty-hint">点击配置请求</div>
    </div>

    <Handle type="target" :position="Position.Left" :id="`${id}-input`" class="handle input" />
    <Handle type="source" :position="Position.Right" :id="`${id}-output`" class="handle" />
  </div>
</template>

<script setup lang="ts">
import { Handle, Position } from '@vue-flow/core'
import type { NodeProps } from '@vue-flow/core'
import { Link } from '@element-plus/icons-vue'

defineProps<NodeProps>()

type ElTagType = 'primary' | 'success' | 'warning' | 'info' | 'danger'

const getMethodType = (method: string): ElTagType => {
  const types: Record<string, ElTagType> = {
    GET: 'success',
    POST: 'primary',
    PUT: 'warning',
    DELETE: 'danger'
  }
  return types[method] || 'info'
}

const truncate = (text: string, length: number) => {
  if (!text) return ''
  return text.length > length ? text.substring(0, length) + '...' : text
}
</script>

<style scoped lang="scss">
@import './node-base.scss';

.http-info {
  display: flex;
  align-items: center;
  gap: 8px;
}

.url {
  font-size: 12px;
  color: #606266;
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

