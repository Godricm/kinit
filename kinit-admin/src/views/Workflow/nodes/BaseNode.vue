<template>
  <div class="workflow-node" :class="[`node-${type}`, { selected: selected }]">
    <div class="node-header" :style="{ backgroundColor: color }">
      <div class="node-icon">
        <el-icon :size="16"><component :is="icon" /></el-icon>
      </div>
      <span class="node-title">{{ data.title || label }}</span>
    </div>
    <div class="node-body">
      <slot>
        <div class="node-content">{{ description }}</div>
      </slot>
    </div>

    <!-- 输入句柄 -->
    <Handle
      v-if="hasInput"
      type="target"
      :position="Position.Left"
      :id="`${id}-input`"
      class="handle handle-input"
    />

    <!-- 输出句柄 -->
    <Handle
      v-if="hasOutput"
      type="source"
      :position="Position.Right"
      :id="`${id}-output`"
      class="handle handle-output"
    />

    <!-- 额外的输出句柄（用于条件节点） -->
    <template v-if="extraHandles">
      <Handle
        v-for="(handle, index) in extraHandles"
        :key="handle.id"
        type="source"
        :position="Position.Right"
        :id="handle.id"
        :style="{ top: `${30 + index * 25}%` }"
        class="handle handle-output"
      />
    </template>
  </div>
</template>

<script setup lang="ts">
import { computed } from 'vue'
import { Handle, Position } from '@vue-flow/core'
import type { NodeProps } from '@vue-flow/core'

interface Props extends NodeProps {
  type: string
  label: string
  icon: string
  color: string
  description?: string
  hasInput?: boolean
  hasOutput?: boolean
  extraHandles?: Array<{ id: string; label: string }>
}

const props = withDefaults(defineProps<Props>(), {
  hasInput: true,
  hasOutput: true,
  description: ''
})
</script>

<style scoped lang="scss">
.workflow-node {
  background: white;
  border: 2px solid #e0e0e0;
  border-radius: 8px;
  min-width: 180px;
  max-width: 280px;
  box-shadow: 0 2px 8px rgba(0, 0, 0, 0.08);
  transition: all 0.2s;

  &:hover {
    box-shadow: 0 4px 12px rgba(0, 0, 0, 0.12);
  }

  &.selected {
    border-color: var(--el-color-primary);
    box-shadow: 0 0 0 2px rgba(64, 158, 255, 0.2);
  }
}

.node-header {
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 8px 12px;
  border-radius: 6px 6px 0 0;
  color: white;
}

.node-icon {
  display: flex;
  align-items: center;
  justify-content: center;
}

.node-title {
  font-size: 13px;
  font-weight: 600;
  flex: 1;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.node-body {
  padding: 10px 12px;
}

.node-content {
  font-size: 12px;
  color: #666;
  line-height: 1.4;
}

.handle {
  width: 12px;
  height: 12px;
  border: 2px solid white;
  border-radius: 50%;

  &.handle-input {
    background: #67c23a;
  }

  &.handle-output {
    background: #409eff;
  }
}
</style>

