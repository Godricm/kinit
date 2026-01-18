<template>
  <div class="workflow-node node-if-else" :class="{ selected }">
    <div class="node-header" style="background-color: #e6a23c">
      <div class="node-icon">
        <el-icon :size="16"><Switch /></el-icon>
      </div>
      <span class="node-title">{{ data.title || '条件' }}</span>
    </div>
    <div class="node-body">
      <div class="branches">
        <div class="branch branch-true">
          <span class="branch-label">是</span>
        </div>
        <div class="branch branch-false">
          <span class="branch-label">否</span>
        </div>
      </div>
    </div>

    <!-- 输入 -->
    <Handle type="target" :position="Position.Left" :id="`${id}-input`" class="handle input" />

    <!-- 两个输出分支 -->
    <Handle
      type="source"
      :position="Position.Right"
      :id="`${id}-true`"
      class="handle"
      :style="{ top: '35%' }"
    />
    <Handle
      type="source"
      :position="Position.Right"
      :id="`${id}-false`"
      class="handle"
      :style="{ top: '65%' }"
    />
  </div>
</template>

<script setup lang="ts">
import { Handle, Position } from '@vue-flow/core'
import type { NodeProps } from '@vue-flow/core'
import { Switch } from '@element-plus/icons-vue'

defineProps<NodeProps>()
</script>

<style scoped lang="scss">
@import './node-base.scss';

.branches {
  display: flex;
  flex-direction: column;
  gap: 8px;
}

.branch {
  display: flex;
  align-items: center;
  padding: 6px 10px;
  border-radius: 4px;
  font-size: 12px;

  &.branch-true {
    background: #f0f9eb;
    color: #67c23a;
  }

  &.branch-false {
    background: #fef0f0;
    color: #f56c6c;
  }
}

.branch-label {
  font-weight: 500;
}

.handle.input {
  background: #67c23a;
}
</style>

