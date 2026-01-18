<template>
  <div class="model-selector">
    <!-- 提供商选择 -->
    <el-form-item v-if="showProvider" :label="providerLabel">
      <el-select
        v-model="selectedProviderId"
        :placeholder="providerPlaceholder"
        @change="handleProviderChange"
        style="width: 100%"
        clearable
      >
        <el-option
          v-for="provider in providers"
          :key="provider.id"
          :label="provider.name"
          :value="provider.id"
        >
          <div>
            <div style="font-weight: 500">{{ provider.name }}</div>
            <div style="font-size: 12px; color: #909399">{{ provider.type }}</div>
          </div>
        </el-option>
      </el-select>
    </el-form-item>

    <!-- 模型选择 -->
    <el-form-item :label="modelLabel">
      <el-select
        v-model="selectedModelId"
        :placeholder="modelPlaceholder || '请选择模型'"
        :disabled="showProvider && !selectedProviderId"
        :loading="loading"
        style="width: 100%"
        filterable
        clearable
      >
        <el-option
          v-for="model in availableModels"
          :key="model.id"
          :label="model.model_name"
          :value="model.model_id"
        >
          <div>
            <div style="font-weight: 500">
              {{ model.model_name }}
              <el-tag
                v-if="model.tags?.includes('recommended')"
                type="success"
                size="small"
                style="margin-left: 8px"
              >
                推荐
              </el-tag>
            </div>
            <div style="font-size: 12px; color: #909399">
              {{ model.provider_name }} · {{ model.model_id }}
            </div>
          </div>
        </el-option>
        <template v-if="availableModels.length === 0 && !loading">
          <el-option disabled value="" label="暂无可用模型" />
        </template>
      </el-select>
      <div
        v-if="availableModels.length === 0 && !loading"
        style="font-size: 12px; color: #909399; margin-top: 4px"
      >
        {{
          showProvider && !selectedProviderId
            ? '请先选择提供商'
            : '暂无该类型的模型，请先在提供商管理中同步模型'
        }}
      </div>
    </el-form-item>
  </div>
</template>

<script setup lang="ts">
import { ref, computed, watch, onMounted } from 'vue'
import { ElFormItem, ElSelect, ElOption, ElTag } from 'element-plus'
import { getModelListApi, type Model } from '@/api/llm/model'
import { getProviderListApi } from '@/api/llm/provider'

interface Provider {
  id: number
  name: string
  type: string
}

const props = defineProps<{
  modelValue?: { provider_id?: number; model_id?: string }
  modelType: string // 'text' | 'embedding' | 'rerank' | 'audio' | 'video' | 'speech' | 'tts' | 'image'
  showProvider?: boolean // 是否显示提供商选择
  providerLabel?: string
  modelLabel?: string
  providerPlaceholder?: string
  modelPlaceholder?: string
}>()

const emit = defineEmits<{
  'update:modelValue': [value: { provider_id?: number; model_id?: string }]
}>()

const providers = ref<Provider[]>([])
const models = ref<Model[]>([])
const loading = ref(false)
const selectedProviderId = ref<number | undefined>(undefined)
const selectedModelId = ref<string>('')

// 计算可用的模型列表
const availableModels = computed(() => {
  console.log('[ModelSelector] 计算可用模型:', {
    modelType: props.modelType,
    showProvider: props.showProvider,
    selectedProviderId: selectedProviderId.value,
    totalModels: models.value.length
  })

  return models.value.filter(
    (m) =>
      m.model_type === props.modelType &&
      // 如果显示提供商选择，且已选择提供商，则只显示该提供商的模型
      // 如果显示提供商选择，但未选择提供商，则显示所有模型（让用户先选择提供商）
      // 如果不显示提供商选择，则显示所有模型
      (!props.showProvider ||
        !selectedProviderId.value ||
        m.provider_id === selectedProviderId.value) &&
      m.is_enabled
  )
})

// 加载提供商列表
const loadProviders = async () => {
  try {
    console.log('[ModelSelector] 加载提供商列表')
    const res = await getProviderListApi({ page: 1, limit: 100 })
    console.log('[ModelSelector] 提供商列表响应:', res)
    if (res.code === 200 && res.data) {
      providers.value = res.data
      console.log('[ModelSelector] 加载到', providers.value.length, '个提供商')
    } else {
      console.warn('[ModelSelector] 提供商API返回异常:', res)
    }
  } catch (error) {
    console.error('[ModelSelector] 加载提供商列表失败:', error)
  }
}

// 加载模型列表
const loadModels = async () => {
  loading.value = true
  try {
    console.log('[ModelSelector] 加载模型列表, modelType:', props.modelType)
    const res = await getModelListApi({
      model_type: props.modelType,
      only_enabled: true
    })
    console.log('[ModelSelector] 模型列表响应:', res)
    if (res.code === 200 && res.data) {
      models.value = res.data
      console.log('[ModelSelector] 加载到', models.value.length, '个模型')
    } else {
      console.warn('[ModelSelector] API返回异常:', res)
    }
  } catch (error) {
    console.error('[ModelSelector] 加载模型列表失败:', error)
  } finally {
    loading.value = false
  }
}

// 提供商变化处理
const handleProviderChange = () => {
  selectedModelId.value = '' // 清空模型选择
  emit('update:modelValue', {
    provider_id: selectedProviderId.value || undefined,
    model_id: undefined
  })
}

// 监听模型选择变化
watch(selectedModelId, (newVal) => {
  emit('update:modelValue', {
    provider_id: selectedProviderId.value || undefined,
    model_id: newVal || undefined
  })
})

// 监听外部值变化
watch(
  () => props.modelValue,
  (newVal) => {
    if (newVal) {
      selectedProviderId.value = newVal.provider_id || undefined
      selectedModelId.value = newVal.model_id || ''
    }
  },
  { immediate: true }
)

onMounted(() => {
  console.log('[ModelSelector] 组件已挂载, props:', {
    modelType: props.modelType,
    showProvider: props.showProvider,
    modelValue: props.modelValue
  })
  if (props.showProvider) {
    loadProviders()
  }
  loadModels()

  // 初始化模型选择
  if (props.modelValue) {
    console.log('[ModelSelector] 初始化模型选择:', props.modelValue)
    selectedProviderId.value = props.modelValue.provider_id || undefined
    selectedModelId.value = props.modelValue.model_id || ''
  }
})
</script>

<style scoped lang="scss">
.model-selector {
  // 组件样式
}
</style>
