<template>
  <div class="agent-config">
    <!-- Agent 类型 -->
    <div class="config-section">
      <div class="section-title">Agent 配置</div>
      <div class="form-item">
        <span class="form-label">Agent 类型</span>
        <el-select v-model="modelValue.agent.type" size="small" style="width: 100%">
          <el-option label="ReAct (思考-行动-观察)" value="react" />
          <el-option label="Function Calling (函数调用)" value="function_calling" />
          <el-option label="Plan & Solve (规划求解)" value="plan_solve" />
          <el-option label="Reflection (反思优化)" value="reflection" />
        </el-select>
      </div>
      <div class="form-item">
        <span class="form-label">最大迭代次数</span>
        <el-input-number
          v-model="modelValue.agent.max_iterations"
          :min="1"
          :max="50"
          size="small"
          style="width: 100%"
        />
        <div class="tip">Agent 最多执行的思考-行动循环次数</div>
      </div>
    </div>

    <!-- 模型选择 -->
    <div class="config-section">
      <div class="section-title">模型配置</div>
      <div class="form-item">
        <span class="form-label">模型</span>
        <el-cascader
          v-model="selectedModel"
          :options="modelOptions"
          placeholder="选择模型"
          size="small"
          style="width: 100%"
          @change="onModelChange"
        />
      </div>
      <div class="form-item">
        <span class="form-label">Temperature</span>
        <el-slider
          v-model="modelValue.model.temperature"
          :min="0"
          :max="2"
          :step="0.1"
          show-input
          size="small"
        />
      </div>
    </div>

    <!-- 工具选择 -->
    <div class="config-section">
      <div class="section-title">工具选择</div>
      <el-select
        v-model="modelValue.tool_ids"
        placeholder="选择 Agent 可用的工具"
        size="small"
        style="width: 100%"
        multiple
        filterable
        collapse-tags
        collapse-tags-tooltip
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
      <div class="tip">Agent 将自动选择合适的工具解决问题</div>
    </div>

    <!-- 输入配置 -->
    <div class="config-section">
      <div class="section-title">输入配置</div>
      <div class="form-item">
        <span class="form-label">问题/指令</span>
        <el-input
          v-model="modelValue.input.query"
          type="textarea"
          :rows="3"
          placeholder="用户问题或指令，支持变量 {{start.question}}"
          resize="none"
        />
      </div>
      <div class="form-item">
        <span class="form-label">上下文（可选）</span>
        <el-input
          v-model="modelValue.input.context"
          type="textarea"
          :rows="2"
          placeholder="背景信息，如 {{knowledge_node.context}}"
          resize="none"
        />
      </div>
    </div>

    <!-- 系统提示词 -->
    <div class="config-section">
      <div class="section-title">系统提示词（可选）</div>
      <el-input
        v-model="modelValue.system_prompt"
        type="textarea"
        :rows="4"
        placeholder="自定义 Agent 的系统提示词，不填则使用默认"
        resize="vertical"
      />
    </div>

    <!-- 输出说明 -->
    <div class="config-section">
      <div class="section-title">输出变量</div>
      <div class="output-hint">
        <ul>
          <li><code>{'{'}node_id.output{'}'}</code> - Agent 最终回答</li>
          <li><code>{'{'}node_id.thoughts{'}'}</code> - 思考过程记录</li>
          <li><code>{'{'}node_id.tool_calls{'}'}</code> - 工具调用记录</li>
        </ul>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, onMounted } from 'vue'
import { getProvidersAndModelsApi } from '@/api/llm/provider'
import { getToolsApi } from '@/api/llm/tool'

interface Tool {
  id: number
  name: string
  type: string
}

interface Props {
  modelValue: {
    title: string
    agent: {
      type: string
      max_iterations: number
    }
    model: {
      provider_id: number | null
      model_id: string
      temperature: number
    }
    tool_ids: number[]
    input: {
      query: string
      context: string
    }
    system_prompt: string
  }
}

const props = defineProps<Props>()

const emit = defineEmits<{
  'update:modelValue': [value: any]
}>()

const modelOptions = ref<any[]>([])
const selectedModel = ref<any[]>([])
const tools = ref<Tool[]>([])

const loadModels = async () => {
  try {
    const res = await getProvidersAndModelsApi()
    if (res.code === 200 && res.data) {
      modelOptions.value = res.data.map((provider: any) => ({
        value: provider.id,
        label: provider.name,
        children: (provider.models || []).map((model: any) => ({
          value: model.model_id,
          label: model.model_id
        }))
      }))

      // 回显选中值
      if (props.modelValue.model?.provider_id && props.modelValue.model?.model_id) {
        selectedModel.value = [
          props.modelValue.model.provider_id,
          props.modelValue.model.model_id
        ]
      }
    }
  } catch (error) {
    console.error('加载模型列表失败:', error)
  }
}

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

const onModelChange = (val: any[]) => {
  if (val && val.length === 2) {
    const updated = {
      ...props.modelValue,
      model: {
        ...props.modelValue.model,
        provider_id: val[0],
        model_id: val[1]
      }
    }
    emit('update:modelValue', updated)
  }
}

onMounted(() => {
  loadModels()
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

.output-hint {
  font-size: 12px;
  color: #606266;
  background: #f5f7fa;
  padding: 12px;
  border-radius: 4px;

  ul {
    margin: 0;
    padding-left: 20px;
  }

  li {
    margin: 4px 0;
  }

  code {
    background: #e4e7ed;
    padding: 2px 6px;
    border-radius: 3px;
    font-family: monospace;
  }
}
</style>

