<template>
  <div class="workflow-node node-tool" :class="{ selected }">
    <div class="node-header" style="background-color: #ff9800">
      <div class="node-icon">
        <el-icon :size="16"><SetUp /></el-icon>
      </div>
      <span class="node-title">{{ data.title || '工具' }}</span>
    </div>
    <div class="node-body">
      <div v-if="data.tool_name" class="tool-info">
        <el-tag size="small">{{ data.tool_name }}</el-tag>
      </div>
      <div v-else class="empty-hint">点击选择工具</div>
    </div>

    <Handle type="target" :position="Position.Left" :id="`${id}-input`" class="handle input" />
    <Handle type="source" :position="Position.Right" :id="`${id}-output`" class="handle" />
  </div>
</template>

<script setup lang="ts">
import { Handle, Position } from '@vue-flow/core'
import type { NodeProps } from '@vue-flow/core'
import { SetUp } from '@element-plus/icons-vue'

defineProps<NodeProps>()
</script>

<style scoped lang="scss">
@import './node-base.scss';

.tool-info {
  text-align: center;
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

