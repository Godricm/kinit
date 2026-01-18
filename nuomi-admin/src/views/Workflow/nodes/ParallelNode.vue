<template>
  <div class="workflow-node node-parallel" :class="{ selected }">
    <div class="node-header" :style="{ backgroundColor: nodeColor }">
      <div class="node-icon">
        <el-icon :size="16"><Share /></el-icon>
      </div>
      <span class="node-title">{{ data.title || nodeLabel }}</span>
    </div>
    <div class="node-body">
      <el-tag size="small" :type="modeTagType">
        {{ data.mode === 'join' ? '汇合' : '分支' }}
      </el-tag>
      <span v-if="data.branches?.length" class="branch-count">
        {{ data.branches.length }} 个分支
      </span>
    </div>

    <Handle type="target" :position="Position.Left" :id="`${id}-input`" class="handle input" />
    <Handle
      v-for="(_, index) in outputHandles"
      :key="index"
      type="source"
      :position="Position.Right"
      :id="`${id}-output-${index}`"
      class="handle"
      :style="{ top: `${30 + index * 20}%` }"
    />
  </div>
</template>

<script setup lang="ts">
import { computed } from 'vue'
import { Handle, Position } from '@vue-flow/core'
import type { NodeProps } from '@vue-flow/core'
import { Share } from '@element-plus/icons-vue'

const props = defineProps<NodeProps>()

const nodeLabel = computed(() => {
  return props.data.mode === 'join' ? '并行汇合' : '并行分支'
})

const nodeColor = computed(() => {
  return props.data.mode === 'join' ? '#4caf50' : '#2196f3'
})

const modeTagType = computed(() => {
  return props.data.mode === 'join' ? 'success' : 'primary'
})

const outputHandles = computed(() => {
  if (props.data.mode === 'join') return [1]
  return props.data.branches?.length || 2
})
</script>

<style scoped lang="scss">
@import './node-base.scss';

.branch-count {
  font-size: 11px;
  color: #909399;
  margin-left: 8px;
}

.handle.input {
  background: #67c23a;
}
</style>

