<template>
  <div class="tool-config">
    <div class="config-section">
      <div class="section-title">选择工具</div>
      <el-select
        v-model="modelValue.tool_id"
        placeholder="选择工具"
        size="small"
        style="width: 100%"
        filterable
        @change="onToolChange"
      >
        <el-option
          v-for="tool in tools"
          :key="tool.id"
          :label="tool.name"
          :value="tool.id"
        >
          <span>{{ tool.name }}</span>
          <span class="tool-type">{{ tool.type }}</span>
        </el-option>
      </el-select>
    </div>

    <div v-if="selectedTool" class="config-section">
      <div class="section-title">工具描述</div>
      <div class="tool-description">{{ selectedTool.description }}</div>
    </div>

    <div v-if="selectedTool && selectedTool.schema?.parameters" class="config-section">
      <div class="section-title">参数配置</div>
      <div
        v-for="param in selectedTool.schema.parameters"
        :key="param.name"
        class="form-item"
      >
        <span class="form-label">
          {{ param.name }}
          <el-tag v-if="param.required" size="small" type="danger">必填</el-tag>
        </span>
        <el-input
          v-model="modelValue.parameters[param.name]"
          :placeholder="param.description || '输入值或引用 {{node.output}}'"
          size="small"
        />
        <div class="tip">{{ param.description }}</div>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, computed, onMounted } from 'vue'
import { getToolsApi } from '@/api/llm/tool'

import type { Tool as ApiTool } from '@/api/llm/tool'

interface Tool extends Omit<ApiTool, 'parameters'> {
  schema?: {
    parameters: Array<{
      name: string
      type: string
      description: string
      required: boolean
    }>
  }
}

interface Props {
  modelValue: {
    title: string
    tool_id: number | undefined
    tool_name: string
    parameters: Record<string, any>
  }
}

const props = defineProps<Props>()

const emit = defineEmits<{
  'update:modelValue': [value: any]
}>()

const tools = ref<Tool[]>([])

const selectedTool = computed(() => {
  return tools.value.find((t) => t.id === props.modelValue.tool_id) || null
})

const loadTools = async () => {
  try {
    const res = await getToolsApi({ page: 1, limit: 100, is_enabled: true })
    if (res.code === 200 && res.data) {
      tools.value = res.data
    }
  } catch (error) {
    console.error('加载工具列表失败:', error)
  }
}

const onToolChange = (toolId: number) => {
  const tool = tools.value.find((t) => t.id === toolId)
  if (tool) {
    emit('update:modelValue', {
      ...props.modelValue,
      tool_id: toolId,
      tool_name: tool.name,
      parameters: {}
    })
  }
}

onMounted(() => {
  loadTools()
})
</script>

<style scoped lang="scss">
@import './config-base.scss';

.tool-type {
  font-size: 11px;
  color: #909399;
  margin-left: 8px;
}

.tool-description {
  font-size: 12px;
  color: #606266;
  line-height: 1.5;
  background: #f5f7fa;
  padding: 8px 12px;
  border-radius: 4px;
}
</style>

