<template>
  <div class="llm-config">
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
      <div class="form-item">
        <span class="form-label">Max Tokens</span>
        <el-input-number
          v-model="modelValue.model.max_tokens"
          :min="1"
          :max="128000"
          size="small"
          style="width: 100%"
        />
      </div>
    </div>

    <!-- 提示词 -->
    <div class="config-section">
      <div class="section-title">提示词</div>
      <div class="form-item">
        <span class="form-label">系统提示词</span>
        <el-input
          v-model="modelValue.prompt_template.system"
          type="textarea"
          :rows="4"
          placeholder="输入系统提示词..."
          resize="none"
        />
      </div>
      <div class="form-item">
        <span class="form-label">用户提示词</span>
        <el-input
          v-model="modelValue.prompt_template.user"
          type="textarea"
          :rows="6"
          placeholder="输入用户提示词，使用 {{变量名}} 引用变量"
          resize="none"
        />
        <div class="tip">支持变量: {'{'}start.变量名{'}'}, {'{'}node_id.output{'}'}</div>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, onMounted } from 'vue'
import { getProvidersAndModelsApi } from '@/api/llm/provider'

interface Props {
  modelValue: {
    title: string
    model: {
      provider_id: number | null
      model_id: string
      temperature: number
      max_tokens: number
    }
    prompt_template: {
      system: string
      user: string
    }
  }
}

const props = defineProps<Props>()

const emit = defineEmits<{
  'update:modelValue': [value: any]
}>()

const modelOptions = ref<any[]>([])
const selectedModel = ref<(string | number)[]>([])

// 加载模型列表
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
})
</script>

<style scoped lang="scss">
@import './config-base.scss';
</style>

