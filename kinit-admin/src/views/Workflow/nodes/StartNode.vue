<template>
  <div class="workflow-node node-start" :class="{ selected }">
    <div class="node-header" style="background-color: #67c23a">
      <div class="node-icon">
        <el-icon :size="16"><Flag /></el-icon>
      </div>
      <span class="node-title">{{ data.title || '开始' }}</span>
    </div>
    <div class="node-body">
      <div v-if="data.variables?.length" class="variable-list">
        <div v-for="v in data.variables" :key="v.name" class="variable-item">
          <span class="var-name">{{ v.name }}</span>
          <span class="var-type">{{ v.type }}</span>
        </div>
      </div>
      <div v-else class="empty-hint">点击配置输入变量</div>
    </div>

    <!-- 只有输出 -->
    <Handle type="source" :position="Position.Right" :id="`${id}-output`" class="handle" />
  </div>
</template>

<script setup lang="ts">
import { Handle, Position } from '@vue-flow/core'
import type { NodeProps } from '@vue-flow/core'
import { Flag } from '@element-plus/icons-vue'

defineProps<NodeProps>()
</script>

<style scoped lang="scss">
@import './node-base.scss';

.variable-list {
  display: flex;
  flex-direction: column;
  gap: 4px;
}

.variable-item {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 4px 8px;
  background: #f5f7fa;
  border-radius: 4px;
  font-size: 12px;
}

.var-name {
  font-weight: 500;
  color: #303133;
}

.var-type {
  color: #909399;
  font-size: 11px;
}

.empty-hint {
  font-size: 12px;
  color: #c0c4cc;
  text-align: center;
}
</style>

