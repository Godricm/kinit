<script setup lang="ts">
import { ref, computed } from 'vue'
import { ElTimeline, ElTimelineItem, ElTag, ElIcon, ElCollapse, ElCollapseItem } from 'element-plus'
import { Tools, View, Timer } from '@element-plus/icons-vue'
import type { AgentThought } from '@/api/llm/chat'

interface Props {
  thoughts: AgentThought[]
  collapsed?: boolean
}

const props = withDefaults(defineProps<Props>(), {
  collapsed: false
})

// v-model 需要 string | number | string[]，空字符串表示全部收起，'thoughts' 表示展开
const isCollapsed = ref<string | string[]>(props.collapsed ? '' : 'thoughts')

// 格式化延迟时间
const formatLatency = (ms?: number) => {
  if (!ms) return '-'
  if (ms < 1000) return `${ms.toFixed(0)}ms`
  return `${(ms / 1000).toFixed(2)}s`
}

// 格式化 JSON
const formatJSON = (obj: any) => {
  if (!obj) return ''
  try {
    return JSON.stringify(obj, null, 2)
  } catch {
    return String(obj)
  }
}

// 计算总耗时
const totalLatency = computed(() => {
  return props.thoughts.reduce((sum, t) => sum + (t.tool_invoke_latency || 0), 0)
})

// 计算总 tokens
const totalTokens = computed(() => {
  return props.thoughts.reduce((sum, t) => {
    return sum + (t.prompt_tokens || 0) + (t.completion_tokens || 0)
  }, 0)
})
</script>

<template>
  <div class="agent-thought">
    <ElCollapse v-model="isCollapsed" accordion>
      <ElCollapseItem name="thoughts">
        <template #title>
          <div style="display: flex; align-items: center; gap: 8px; width: 100%">
            <ElIcon :size="18" color="var(--el-color-primary)">
              <View />
            </ElIcon>
            <span style="font-weight: 500">Agent 思考过程</span>
            <ElTag size="small" type="info">{{ thoughts.length }} 步</ElTag>
            <ElTag size="small" type="warning">
              <ElIcon style="margin-right: 4px"><Timer /></ElIcon>
              {{ formatLatency(totalLatency) }}
            </ElTag>
            <ElTag size="small" type="success">{{ totalTokens }} tokens</ElTag>
          </div>
        </template>

        <div
          style="
            padding: 16px;
            background-color: var(--el-fill-color-extra-light);
            border-radius: 4px;
          "
        >
          <ElTimeline>
            <ElTimelineItem
              v-for="thought in thoughts"
              :key="thought.id"
              :timestamp="thought.create_datetime"
              placement="top"
              :color="thought.tool ? 'var(--el-color-primary)' : 'var(--el-color-info)'"
            >
              <!-- 步骤标题 -->
              <div
                style="
                  font-weight: 500;
                  margin-bottom: 8px;
                  display: flex;
                  align-items: center;
                  gap: 8px;
                "
              >
                <span>步骤 {{ thought.position }}</span>
                <ElTag v-if="thought.tool" size="small" type="primary">
                  <ElIcon style="margin-right: 4px"><Tools /></ElIcon>
                  {{ thought.tool }}
                </ElTag>
                <ElTag v-if="thought.tool_invoke_latency" size="small">
                  {{ formatLatency(thought.tool_invoke_latency) }}
                </ElTag>
              </div>

              <!-- 思考内容 -->
              <div v-if="thought.thought" style="margin-bottom: 12px">
                <div style="font-size: 12px; color: #909399; margin-bottom: 4px">💭 思考：</div>
                <div
                  style="
                    padding: 12px;
                    background-color: #fff;
                    border-radius: 4px;
                    border: 1px solid var(--el-border-color);
                    white-space: pre-wrap;
                    line-height: 1.6;
                  "
                >
                  {{ thought.thought }}
                </div>
              </div>

              <!-- 工具输入 -->
              <div v-if="thought.tool_input" style="margin-bottom: 12px">
                <div style="font-size: 12px; color: #909399; margin-bottom: 4px">🔧 工具输入：</div>
                <pre
                  style="
                    padding: 12px;
                    background-color: #f5f7fa;
                    border-radius: 4px;
                    border: 1px solid var(--el-border-color);
                    overflow-x: auto;
                    font-size: 12px;
                    margin: 0;
                  "
                  >{{ formatJSON(thought.tool_input) }}</pre
                >
              </div>

              <!-- 观察结果 -->
              <div v-if="thought.observation" style="margin-bottom: 12px">
                <div style="font-size: 12px; color: #909399; margin-bottom: 4px">👁️ 观察结果：</div>
                <div
                  style="
                    padding: 12px;
                    background-color: #fff;
                    border-radius: 4px;
                    border: 1px solid var(--el-border-color);
                    white-space: pre-wrap;
                    line-height: 1.6;
                  "
                >
                  {{ thought.observation }}
                </div>
              </div>

              <!-- Token 统计 -->
              <div
                v-if="thought.prompt_tokens || thought.completion_tokens"
                style="font-size: 12px; color: #909399; margin-top: 8px"
              >
                📊 Tokens: 输入 {{ thought.prompt_tokens || 0 }} + 输出
                {{ thought.completion_tokens || 0 }} =
                {{ (thought.prompt_tokens || 0) + (thought.completion_tokens || 0) }}
              </div>
            </ElTimelineItem>
          </ElTimeline>
        </div>
      </ElCollapseItem>
    </ElCollapse>
  </div>
</template>

<style scoped>
.agent-thought {
  margin: 12px 0;
}

.agent-thought :deep(.el-collapse-item__header) {
  padding: 12px 16px;
  background-color: var(--el-fill-color-light);
  border-radius: 4px;
  font-size: 14px;
}

.agent-thought :deep(.el-collapse-item__content) {
  padding: 0;
}

.agent-thought :deep(.el-timeline-item__timestamp) {
  font-size: 12px;
  color: #909399;
}

.agent-thought pre {
  font-family: 'Courier New', Courier, monospace;
  line-height: 1.5;
}
</style>
