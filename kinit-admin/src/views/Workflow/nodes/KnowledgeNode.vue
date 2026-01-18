<template>
  <div class="workflow-node node-knowledge" :class="{ selected }">
    <div class="node-header" style="background-color: #8bc34a">
      <div class="node-icon">
        <el-icon :size="16"><Search /></el-icon>
      </div>
      <span class="node-title">{{ data.title || '知识库检索' }}</span>
    </div>
    <div class="node-body">
      <div v-if="data.dataset_ids?.length" class="dataset-info">
        <el-tag size="small">{{ data.dataset_ids.length }} 个知识库</el-tag>
        <span class="top-k">Top {{ data.top_k || 4 }}</span>
      </div>
      <div v-else class="empty-hint">点击选择知识库</div>
    </div>

    <Handle type="target" :position="Position.Left" :id="`${id}-input`" class="handle input" />
    <Handle type="source" :position="Position.Right" :id="`${id}-output`" class="handle" />
  </div>
</template>

<script setup lang="ts">
import { Handle, Position } from '@vue-flow/core'
import type { NodeProps } from '@vue-flow/core'
import { Search } from '@element-plus/icons-vue'

defineProps<NodeProps>()
</script>

<style scoped lang="scss">
@import './node-base.scss';

.dataset-info {
  display: flex;
  align-items: center;
  gap: 8px;
}

.top-k {
  font-size: 12px;
  color: #909399;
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

