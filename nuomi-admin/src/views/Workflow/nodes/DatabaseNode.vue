<template>
  <div class="workflow-node node-database" :class="{ selected }">
    <div class="node-header" style="background-color: #3f51b5">
      <div class="node-icon">
        <el-icon :size="16"><Grid /></el-icon>
      </div>
      <span class="node-title">{{ data.title || '数据库' }}</span>
    </div>
    <div class="node-body">
      <div v-if="data.database?.connection_id" class="db-info">
        <el-tag size="small" :type="getOperationType(data.operation)">
          {{ data.operation || 'query' }}
        </el-tag>
        <span class="table-name">{{ data.table || '...' }}</span>
      </div>
      <div v-else class="empty-hint">点击配置数据库</div>
    </div>

    <Handle type="target" :position="Position.Left" :id="`${id}-input`" class="handle input" />
    <Handle type="source" :position="Position.Right" :id="`${id}-output`" class="handle" />
  </div>
</template>

<script setup lang="ts">
import { Handle, Position } from '@vue-flow/core'
import type { NodeProps } from '@vue-flow/core'
import { Grid } from '@element-plus/icons-vue'

defineProps<NodeProps>()

type ElTagType = 'primary' | 'success' | 'warning' | 'info' | 'danger'

const getOperationType = (operation: string): ElTagType => {
  const types: Record<string, ElTagType> = {
    query: 'success',
    insert: 'primary',
    update: 'warning',
    delete: 'danger',
    execute: 'info'
  }
  return types[operation] || 'info'
}
</script>

<style scoped lang="scss">
@import './node-base.scss';

.db-info {
  display: flex;
  align-items: center;
  gap: 8px;
}

.table-name {
  font-size: 12px;
  color: #606266;
  font-family: monospace;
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

