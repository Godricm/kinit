<template>
  <div class="workflow-node node-end" :class="{ selected }">
    <div class="node-header" style="background-color: #f56c6c">
      <div class="node-icon">
        <el-icon :size="16"><CircleCheck /></el-icon>
      </div>
      <span class="node-title">{{ data.title || '结束' }}</span>
    </div>
    <div class="node-body">
      <div v-if="data.outputs?.length" class="output-list">
        <div v-for="o in data.outputs" :key="o.name" class="output-item">
          <span class="output-name">{{ o.name }}</span>
        </div>
      </div>
      <div v-else class="empty-hint">点击配置输出变量</div>
    </div>

    <!-- 只有输入 -->
    <Handle type="target" :position="Position.Left" :id="`${id}-input`" class="handle input" />
  </div>
</template>

<script setup lang="ts">
import { Handle, Position } from '@vue-flow/core'
import type { NodeProps } from '@vue-flow/core'
import { CircleCheck } from '@element-plus/icons-vue'

defineProps<NodeProps>()
</script>

<style scoped lang="scss">
@import './node-base.scss';

.output-list {
  display: flex;
  flex-direction: column;
  gap: 4px;
}

.output-item {
  padding: 4px 8px;
  background: #fef0f0;
  border-radius: 4px;
  font-size: 12px;
}

.output-name {
  color: #f56c6c;
  font-weight: 500;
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

