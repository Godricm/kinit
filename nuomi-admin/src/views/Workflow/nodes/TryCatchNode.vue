<template>
  <div class="workflow-node node-try-catch" :class="{ selected }">
    <div class="node-header" style="background-color: #ff5722">
      <div class="node-icon">
        <el-icon :size="16"><Warning /></el-icon>
      </div>
      <span class="node-title">{{ data.title || '异常处理' }}</span>
    </div>
    <div class="node-body">
      <div class="try-catch-info">
        <span class="block-label">Try: {{ data.try_nodes?.length || 0 }} 节点</span>
        <span class="block-label">Catch: {{ data.catch_nodes?.length || 0 }} 节点</span>
      </div>
      <div v-if="data.retry_count > 0" class="retry-info">
        重试 {{ data.retry_count }} 次
      </div>
    </div>

    <Handle type="target" :position="Position.Left" :id="`${id}-input`" class="handle input" />
    <!-- 正常输出 -->
    <Handle
      type="source"
      :position="Position.Right"
      :id="`${id}-success`"
      class="handle success"
      :style="{ top: '30%' }"
    />
    <!-- 异常输出 -->
    <Handle
      type="source"
      :position="Position.Right"
      :id="`${id}-catch`"
      class="handle catch"
      :style="{ top: '70%' }"
    />
  </div>
</template>

<script setup lang="ts">
import { Handle, Position } from '@vue-flow/core'
import type { NodeProps } from '@vue-flow/core'
import { Warning } from '@element-plus/icons-vue'

defineProps<NodeProps>()
</script>

<style scoped lang="scss">
@import './node-base.scss';

.try-catch-info {
  display: flex;
  flex-direction: column;
  gap: 4px;
}

.block-label {
  font-size: 11px;
  color: #606266;
}

.retry-info {
  font-size: 11px;
  color: #909399;
  margin-top: 4px;
}

.handle.input {
  background: #67c23a;
}

.handle.success {
  background: #67c23a;
}

.handle.catch {
  background: #f56c6c;
}
</style>

