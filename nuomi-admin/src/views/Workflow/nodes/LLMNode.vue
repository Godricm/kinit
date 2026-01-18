<template>
  <div class="workflow-node node-llm" :class="{ selected }">
    <div class="node-header" style="background-color: #409eff">
      <div class="node-icon">
        <el-icon :size="16"><ChatLineRound /></el-icon>
      </div>
      <span class="node-title">{{ data.title || 'LLM' }}</span>
    </div>
    <div class="node-body">
      <div class="model-info" v-if="data.model?.model_id">
        <el-tag size="small" type="info">{{ data.model.model_id }}</el-tag>
      </div>
      <div class="prompt-preview" v-if="data.prompt_template?.user">
        {{ truncate(data.prompt_template.user, 50) }}
      </div>
      <div v-else class="empty-hint">点击配置模型和提示词</div>
    </div>

    <Handle type="target" :position="Position.Left" :id="`${id}-input`" class="handle input" />
    <Handle type="source" :position="Position.Right" :id="`${id}-output`" class="handle" />
  </div>
</template>

<script setup lang="ts">
import { Handle, Position } from '@vue-flow/core'
import type { NodeProps } from '@vue-flow/core'
import { ChatLineRound } from '@element-plus/icons-vue'

defineProps<NodeProps>()

const truncate = (text: string, length: number) => {
  if (!text) return ''
  return text.length > length ? text.substring(0, length) + '...' : text
}
</script>

<style scoped lang="scss">
@import './node-base.scss';

.model-info {
  margin-bottom: 8px;
}

.prompt-preview {
  font-size: 12px;
  color: #606266;
  line-height: 1.4;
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

