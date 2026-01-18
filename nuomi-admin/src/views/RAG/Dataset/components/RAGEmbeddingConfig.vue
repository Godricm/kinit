<template>
  <div class="rag-embedding-config">
    <!-- 模型选择区域 -->
    <div class="config-section">
      <div class="section-header">
        <div class="section-icon">
          <el-icon><Connection /></el-icon>
        </div>
        <div class="section-title">
          <h4>模型配置</h4>
          <p>选择用于文本向量化的 Embedding 模型</p>
        </div>
      </div>
      <div class="section-content">
        <ModelSelector
          v-model="modelSelection"
          model-type="embedding"
          :show-provider="true"
          provider-label="Embedding提供商"
          model-label="Embedding模型"
          provider-placeholder="请选择Embedding提供商"
          model-placeholder="请选择模型"
        />
      </div>
    </div>

    <!-- API配置区域 -->
    <div class="config-section">
      <div class="section-header">
        <div class="section-icon api-icon">
          <el-icon><Key /></el-icon>
        </div>
        <div class="section-title">
          <h4>API 配置</h4>
          <p>配置模型 API 访问凭证</p>
        </div>
      </div>
      <div class="section-content">
        <el-row :gutter="16">
          <el-col :span="12">
            <el-form-item label="API密钥">
              <el-input
                v-model="config.api_key"
                type="password"
                placeholder="留空使用提供商默认密钥"
                show-password
                clearable
              >
                <template #prefix>
                  <el-icon><Lock /></el-icon>
                </template>
              </el-input>
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="自定义API地址">
              <el-input v-model="config.api_base" placeholder="留空使用默认地址" clearable>
                <template #prefix>
                  <el-icon><Link /></el-icon>
                </template>
              </el-input>
            </el-form-item>
          </el-col>
        </el-row>
      </div>
    </div>

    <!-- 高级配置区域 -->
    <div class="config-section advanced-section">
      <div class="section-header clickable" @click="toggleAdvanced">
        <div class="section-icon advanced-icon">
          <el-icon><Setting /></el-icon>
        </div>
        <div class="section-title">
          <h4>高级配置</h4>
          <p>调整向量化参数以优化性能</p>
        </div>
        <div class="expand-icon">
          <el-icon :class="{ expanded: advancedExpanded }">
            <ArrowDown />
          </el-icon>
        </div>
      </div>
      <el-collapse-transition>
        <div v-show="advancedExpanded" class="section-content advanced-content">
          <el-row :gutter="16">
            <el-col :span="8">
              <div class="config-card">
                <div class="card-label">
                  <el-icon><DataAnalysis /></el-icon>
                  向量维度
                </div>
                <el-input-number
                  v-model="config.dimension"
                  :min="128"
                  :max="4096"
                  :step="128"
                  placeholder="自动"
                  controls-position="right"
                  class="full-width"
                />
                <div class="card-hint">留空自动检测</div>
              </div>
            </el-col>
            <el-col :span="8">
              <div class="config-card">
                <div class="card-label">
                  <el-icon><Document /></el-icon>
                  批处理大小
                </div>
                <el-input-number
                  v-model="config.batch_size"
                  :min="1"
                  :max="500"
                  :step="10"
                  controls-position="right"
                  class="full-width"
                />
                <div class="card-hint">推荐 50-200</div>
              </div>
            </el-col>
            <el-col :span="8">
              <div class="config-card">
                <div class="card-label">
                  <el-icon><Timer /></el-icon>
                  超时时间
                </div>
                <el-input-number
                  v-model="config.timeout"
                  :min="5"
                  :max="300"
                  :step="5"
                  controls-position="right"
                  class="full-width"
                />
                <div class="card-hint">单位：秒</div>
              </div>
            </el-col>
          </el-row>
          <el-row :gutter="16" style="margin-top: 16px">
            <el-col :span="8">
              <div class="config-card">
                <div class="card-label">
                  <el-icon><RefreshRight /></el-icon>
                  最大重试
                </div>
                <el-input-number
                  v-model="config.max_retries"
                  :min="0"
                  :max="10"
                  controls-position="right"
                  class="full-width"
                />
                <div class="card-hint">失败重试次数</div>
              </div>
            </el-col>
            <el-col :span="8">
              <div class="config-card switch-card">
                <div class="card-label">
                  <el-icon><Coin /></el-icon>
                  启用缓存
                </div>
                <el-switch v-model="config.cache_enabled" active-text="开" inactive-text="关" />
                <div class="card-hint">缓存向量结果</div>
              </div>
            </el-col>
            <el-col :span="8">
              <div class="config-card switch-card">
                <div class="card-label">
                  <el-icon><Aim /></el-icon>
                  向量归一化
                </div>
                <el-switch v-model="config.normalize" active-text="开" inactive-text="关" />
                <div class="card-hint">L2 归一化处理</div>
              </div>
            </el-col>
          </el-row>
        </div>
      </el-collapse-transition>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, watch, onMounted, nextTick } from 'vue'
import {
  ElFormItem,
  ElInput,
  ElInputNumber,
  ElSwitch,
  ElIcon,
  ElRow,
  ElCol,
  ElCollapseTransition
} from 'element-plus'
import {
  Connection,
  Key,
  Lock,
  Link,
  Setting,
  ArrowDown,
  DataAnalysis,
  Document,
  Timer,
  RefreshRight,
  Coin,
  Aim
} from '@element-plus/icons-vue'
import { ModelSelector } from '@/components/Model'
import { getProviderListApi } from '@/api/llm/provider'

const props = defineProps<{
  modelValue?: any
}>()

const emit = defineEmits<{
  'update:modelValue': [value: any]
}>()

const config = ref({
  provider_id: undefined as number | undefined,
  provider: '',
  model_id: '',
  model: '',
  api_key: '',
  api_base: '',
  dimension: undefined as number | undefined,
  batch_size: 100,
  timeout: 30,
  max_retries: 3,
  cache_enabled: true,
  normalize: true
})

const advancedExpanded = ref(false)
const isUpdating = ref(false)
const modelSelection = ref<{ provider_id?: number; model_id?: string }>({})
const providers = ref<Array<{ id: number; type: string }>>([])

const toggleAdvanced = () => {
  advancedExpanded.value = !advancedExpanded.value
}

const loadProviders = async () => {
  try {
    const res = await getProviderListApi({ page: 1, limit: 100 })
    if (res.code === 200 && res.data) {
      providers.value = res.data
    }
  } catch (error) {
    console.error('加载提供商列表失败:', error)
  }
}

watch(
  () => modelSelection.value,
  (newVal) => {
    if (!isUpdating.value && newVal) {
      isUpdating.value = true
      config.value.provider_id = newVal.provider_id || undefined
      config.value.model_id = newVal.model_id || ''
      if (newVal.provider_id) {
        const provider = providers.value.find((p) => p.id === newVal.provider_id)
        if (provider) {
          config.value.provider = provider.type
        }
      }
      config.value.model = newVal.model_id || ''
      nextTick(() => {
        emit('update:modelValue', { ...config.value })
        isUpdating.value = false
      })
    }
  },
  { deep: true }
)

watch(
  () => props.modelValue,
  (newVal) => {
    if (!isUpdating.value && newVal) {
      isUpdating.value = true
      config.value = { ...config.value, ...newVal }
      if (newVal.provider_id || newVal.model_id) {
        modelSelection.value = {
          provider_id: newVal.provider_id || config.value.provider_id || undefined,
          model_id: newVal.model_id || newVal.model || config.value.model_id || undefined
        }
      }
      nextTick(() => {
        isUpdating.value = false
      })
    }
  },
  { immediate: true }
)

watch(
  () => config.value,
  (newVal) => {
    if (!isUpdating.value) {
      isUpdating.value = true
      nextTick(() => {
        emit('update:modelValue', { ...newVal })
        isUpdating.value = false
      })
    }
  },
  { deep: true }
)

onMounted(() => {
  loadProviders()
  if (props.modelValue) {
    config.value = { ...config.value, ...props.modelValue }
    if (props.modelValue.provider_id || props.modelValue.model_id || props.modelValue.model) {
      modelSelection.value = {
        provider_id: props.modelValue.provider_id || undefined,
        model_id: props.modelValue.model_id || props.modelValue.model || undefined
      }
    }
  }
})
</script>

<style scoped lang="scss">
.rag-embedding-config {
  display: flex;
  flex-direction: column;
  gap: 20px;
  padding: 4px;
}

.config-section {
  background: #fafafa;
  border-radius: 12px;
  border: 1px solid #ebeef5;
  overflow: hidden;
  transition: all 0.3s ease;

  &:hover {
    border-color: #dcdfe6;
    box-shadow: 0 2px 12px rgba(0, 0, 0, 0.04);
  }
}

.section-header {
  display: flex;
  align-items: center;
  gap: 12px;
  padding: 16px 20px;
  background: linear-gradient(135deg, #fff 0%, #fafbfc 100%);
  border-bottom: 1px solid #ebeef5;

  &.clickable {
    cursor: pointer;
    user-select: none;

    &:hover {
      background: linear-gradient(135deg, #f5f7fa 0%, #f0f2f5 100%);
    }
  }
}

.section-icon {
  width: 40px;
  height: 40px;
  border-radius: 10px;
  display: flex;
  align-items: center;
  justify-content: center;
  background: linear-gradient(135deg, #409eff 0%, #337ecc 100%);
  color: white;
  font-size: 18px;
  flex-shrink: 0;

  &.api-icon {
    background: linear-gradient(135deg, #67c23a 0%, #529b2e 100%);
  }

  &.advanced-icon {
    background: linear-gradient(135deg, #909399 0%, #73767a 100%);
  }
}

.section-title {
  flex: 1;

  h4 {
    margin: 0;
    font-size: 15px;
    font-weight: 600;
    color: #303133;
  }

  p {
    margin: 4px 0 0;
    font-size: 12px;
    color: #909399;
  }
}

.expand-icon {
  color: #909399;
  transition: transform 0.3s ease;

  .expanded {
    transform: rotate(180deg);
  }
}

.section-content {
  padding: 20px;
  background: white;
}

.advanced-content {
  background: #fafbfc;
}

.config-card {
  background: white;
  border-radius: 8px;
  padding: 16px;
  border: 1px solid #ebeef5;
  text-align: center;
  transition: all 0.2s ease;

  &:hover {
    border-color: #c0c4cc;
    box-shadow: 0 2px 8px rgba(0, 0, 0, 0.05);
  }

  &.switch-card {
    display: flex;
    flex-direction: column;
    align-items: center;
    gap: 12px;
  }
}

.card-label {
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 6px;
  font-size: 13px;
  font-weight: 500;
  color: #606266;
  margin-bottom: 12px;

  .el-icon {
    color: #409eff;
  }
}

.card-hint {
  font-size: 11px;
  color: #909399;
  margin-top: 8px;
}

.full-width {
  width: 100%;
}

:deep(.el-form-item) {
  margin-bottom: 16px;
}

:deep(.el-form-item__label) {
  font-weight: 500;
  color: #606266;
}
</style>
