<script setup lang="ts">
/**
 * Agent 思考链展示组件
 */
import { ref, computed } from 'vue'
import { Icon } from '@/components/Icon'

interface AgentThought {
  thought_id: string
  position: number
  thought: string
  tool_name?: string
  tool_input?: Record<string, any>
  observation?: string
  step_type: string
  iteration: number
  latency_ms: number
}

interface Props {
  thoughts: AgentThought[]
  collapsed?: boolean
}

const props = withDefaults(defineProps<Props>(), {
  collapsed: true
})

const isExpanded = ref(!props.collapsed)

// 步骤类型图标
const getStepIcon = (stepType: string) => {
  const icons: Record<string, string> = {
    thought: 'mdi:brain',
    action: 'mdi:cog',
    observation: 'mdi:eye',
    plan: 'mdi:format-list-numbered',
    reflect: 'mdi:mirror',
    final: 'mdi:check-circle'
  }
  return icons[stepType] || 'mdi:circle'
}

// 步骤类型颜色
const getStepColor = (stepType: string) => {
  const colors: Record<string, string> = {
    thought: '#409eff',
    action: '#e6a23c',
    observation: '#67c23a',
    plan: '#909399',
    reflect: '#f56c6c',
    final: '#67c23a'
  }
  return colors[stepType] || '#909399'
}

// 步骤类型名称
const getStepName = (stepType: string) => {
  const names: Record<string, string> = {
    thought: '思考',
    action: '行动',
    observation: '观察',
    plan: '规划',
    reflect: '反思',
    final: '完成'
  }
  return names[stepType] || stepType
}

const toggleExpand = () => {
  isExpanded.value = !isExpanded.value
}

// 格式化 JSON
const formatJson = (obj: any) => {
  if (!obj) return ''
  try {
    return JSON.stringify(obj, null, 2)
  } catch {
    return String(obj)
  }
}
</script>

<template>
  <div class="agent-thought-container">
    <!-- 折叠头部 -->
    <div class="thought-header" @click="toggleExpand">
      <Icon :icon="isExpanded ? 'mdi:chevron-down' : 'mdi:chevron-right'" :size="16" />
      <Icon icon="mdi:brain" :size="16" class="brain-icon" />
      <span class="header-text">Agent 思考过程 ({{ thoughts.length }} 步)</span>
    </div>

    <!-- 展开的内容 -->
    <div v-show="isExpanded" class="thought-timeline">
      <div
        v-for="(thought, index) in thoughts"
        :key="thought.thought_id || index"
        class="thought-item"
      >
        <!-- 时间线节点 -->
        <div class="timeline-node">
          <div
            class="node-icon"
            :style="{ backgroundColor: getStepColor(thought.step_type) }"
          >
            <Icon :icon="getStepIcon(thought.step_type)" :size="12" />
          </div>
          <div v-if="index < thoughts.length - 1" class="timeline-line"></div>
        </div>

        <!-- 内容 -->
        <div class="thought-content">
          <div class="thought-meta">
            <span class="step-type" :style="{ color: getStepColor(thought.step_type) }">
              {{ getStepName(thought.step_type) }}
            </span>
            <span class="step-iteration">第 {{ thought.iteration }} 轮</span>
            <span class="step-latency">{{ thought.latency_ms.toFixed(0) }}ms</span>
          </div>

          <!-- 思考内容 -->
          <div class="thought-text">{{ thought.thought }}</div>

          <!-- 工具调用 -->
          <div v-if="thought.tool_name" class="tool-call">
            <div class="tool-name">
              <Icon icon="mdi:tools" :size="14" />
              {{ thought.tool_name }}
            </div>
            <div v-if="thought.tool_input" class="tool-input">
              <pre>{{ formatJson(thought.tool_input) }}</pre>
            </div>
          </div>

          <!-- 观察结果 -->
          <div v-if="thought.observation" class="observation">
            <div class="observation-label">
              <Icon icon="mdi:arrow-right" :size="14" />
              结果
            </div>
            <div class="observation-content">{{ thought.observation }}</div>
          </div>
        </div>
      </div>
    </div>
  </div>
</template>

<style scoped lang="scss">
.agent-thought-container {
  background: var(--el-fill-color-lighter);
  border-radius: 8px;
  margin-bottom: 12px;
  overflow: hidden;
}

.thought-header {
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 10px 12px;
  cursor: pointer;
  user-select: none;
  
  &:hover {
    background: var(--el-fill-color-light);
  }
  
  .brain-icon {
    color: var(--el-color-primary);
  }
  
  .header-text {
    font-size: 13px;
    font-weight: 500;
    color: var(--el-text-color-secondary);
  }
}

.thought-timeline {
  padding: 0 12px 12px 12px;
}

.thought-item {
  display: flex;
  gap: 12px;
  
  &:last-child .timeline-line {
    display: none;
  }
}

.timeline-node {
  display: flex;
  flex-direction: column;
  align-items: center;
  flex-shrink: 0;
  
  .node-icon {
    width: 24px;
    height: 24px;
    border-radius: 50%;
    display: flex;
    align-items: center;
    justify-content: center;
    color: white;
  }
  
  .timeline-line {
    width: 2px;
    flex: 1;
    background: var(--el-border-color);
    margin: 4px 0;
    min-height: 20px;
  }
}

.thought-content {
  flex: 1;
  padding-bottom: 16px;
  min-width: 0;
}

.thought-meta {
  display: flex;
  align-items: center;
  gap: 12px;
  margin-bottom: 6px;
  
  .step-type {
    font-weight: 600;
    font-size: 13px;
  }
  
  .step-iteration,
  .step-latency {
    font-size: 11px;
    color: var(--el-text-color-placeholder);
  }
}

.thought-text {
  font-size: 13px;
  line-height: 1.6;
  color: var(--el-text-color-primary);
  white-space: pre-wrap;
  word-break: break-word;
}

.tool-call {
  margin-top: 8px;
  padding: 8px;
  background: var(--el-fill-color);
  border-radius: 6px;
  border-left: 3px solid var(--el-color-warning);
  
  .tool-name {
    display: flex;
    align-items: center;
    gap: 4px;
    font-weight: 500;
    font-size: 12px;
    color: var(--el-color-warning);
    margin-bottom: 4px;
  }
  
  .tool-input {
    pre {
      margin: 0;
      font-size: 11px;
      font-family: 'Monaco', 'Menlo', monospace;
      color: var(--el-text-color-secondary);
      white-space: pre-wrap;
      word-break: break-all;
    }
  }
}

.observation {
  margin-top: 8px;
  padding: 8px;
  background: var(--el-color-success-light-9);
  border-radius: 6px;
  border-left: 3px solid var(--el-color-success);
  
  .observation-label {
    display: flex;
    align-items: center;
    gap: 4px;
    font-size: 11px;
    color: var(--el-color-success);
    font-weight: 500;
    margin-bottom: 4px;
  }
  
  .observation-content {
    font-size: 12px;
    color: var(--el-text-color-regular);
    white-space: pre-wrap;
    word-break: break-word;
    max-height: 150px;
    overflow-y: auto;
  }
}
</style>

