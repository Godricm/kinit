<script setup lang="ts">
import { PropType, reactive, watch, ref, computed } from 'vue'
import {
  ElForm,
  ElFormItem,
  ElInput,
  ElSelect,
  ElOption,
  ElIcon,
  ElDivider,
  ElMessage
} from 'element-plus'
import {
  Connection,
  Key,
  Link,
  Setting,
  OfficeBuilding,
  InfoFilled,
  CircleCheck,
  Warning
} from '@element-plus/icons-vue'
import { getProviderApi, testProviderConfigApi } from '@/api/llm/provider'
import { BaseButton } from '@/components/Button'

const props = defineProps({
  currentRow: {
    type: Object as PropType<any>,
    default: () => null
  }
})

// 表单数据
const formData = ref({
  id: undefined as number | undefined,
  name: '',
  type: 'openai',
  icon: '',
  description: '',
  config: {
    api_key: '',
    base_url: '',
    organization_id: ''
  }
})

const formRef = ref()

// 各提供商的默认Base URL配置
const DEFAULT_BASE_URLS: Record<string, string> = {
  openai: 'https://api.openai.com/v1',
  anthropic: 'https://api.anthropic.com',
  qwen: 'https://dashscope.aliyuncs.com/compatible-mode/v1',
  glm: 'https://open.bigmodel.cn/api/paas/v4',
  moonshot: 'https://api.moonshot.cn/v1',
  yi: 'https://api.lingyiwanwu.com/v1',
  deepseek: 'https://api.deepseek.com/v1',
  mistral: 'https://api.mistral.ai/v1',
  ollama: 'http://localhost:11434/v1'
}

// 各提供商的API Key获取说明
const API_KEY_HINTS: Record<string, string> = {
  openai: '在 platform.openai.com 获取',
  anthropic: '在 console.anthropic.com 获取',
  qwen: '在阿里云DashScope控制台获取',
  glm: '在智谱AI开放平台获取',
  moonshot: '在 platform.moonshot.cn 获取',
  yi: '在零一万物开放平台获取',
  deepseek: '在 platform.deepseek.com 获取',
  mistral: '在 console.mistral.ai 获取',
  ollama: '本地部署无需API Key'
}

// 提供商选项
const providerOptions = [
  { label: 'OpenAI (GPT系列)', value: 'openai', icon: '🤖' },
  { label: 'Anthropic (Claude系列)', value: 'anthropic', icon: '🔮' },
  { label: 'Mistral AI', value: 'mistral', icon: '🌬️' },
  { label: '阿里云通义千问 (Qwen)', value: 'qwen', icon: '☁️' },
  { label: '智谱AI (ChatGLM)', value: 'glm', icon: '🧠' },
  { label: '月之暗面 (Kimi)', value: 'moonshot', icon: '🌙' },
  { label: '零一万物 (Yi)', value: 'yi', icon: '🎯' },
  { label: '深度求索 (DeepSeek)', value: 'deepseek', icon: '🔍' },
  { label: 'Ollama (本地部署)', value: 'ollama', icon: '🏠' },
  { label: '自定义', value: 'custom', icon: '⚙️' }
]

// 计算属性
const currentProviderType = computed(() => formData.value.type)

const baseUrlPlaceholder = computed(() => {
  const type = currentProviderType.value
  const defaultUrl = DEFAULT_BASE_URLS[type]
  return defaultUrl ? `默认: ${defaultUrl}` : '请输入 Base URL（可选）'
})

const apiKeyHint = computed(() => {
  const type = currentProviderType.value
  return API_KEY_HINTS[type] || ''
})

// 表单规则
const rules = reactive({
  name: [{ required: true, message: '请输入提供商名称', trigger: 'blur' }],
  type: [{ required: true, message: '请选择提供商类型', trigger: 'change' }],
  'config.api_key': [{ required: true, message: '请输入 API Key', trigger: 'blur' }]
})

// 测试状态
const testLoading = ref(false)
const testStatus = ref<'idle' | 'success' | 'error'>('idle')

// 类型变化时自动填充默认URL
const handleTypeChange = (value: string) => {
  const defaultUrl = DEFAULT_BASE_URLS[value]
  if (defaultUrl && !formData.value.config.base_url) {
    formData.value.config.base_url = defaultUrl
  }
  testStatus.value = 'idle'
}

// 测试配置
const testConfig = async () => {
  if (!formData.value.type) {
    ElMessage.warning('请先选择提供商类型')
    return
  }

  if (!formData.value.config?.api_key) {
    ElMessage.warning('请先输入 API Key')
    return
  }

  testLoading.value = true
  testStatus.value = 'idle'
  try {
    const res = await testProviderConfigApi({
      provider_type: formData.value.type,
      config: formData.value.config || {}
    })
    if (res.code === 200) {
      const success = res.data?.success
      if (success) {
        ElMessage.success('配置测试成功')
        testStatus.value = 'success'
      } else {
        ElMessage.warning(res.data?.message || '配置测试失败')
        testStatus.value = 'error'
      }
    } else {
      ElMessage.error(res.msg || '测试失败')
      testStatus.value = 'error'
    }
  } catch (error: any) {
    ElMessage.error(error.message || '测试失败')
    testStatus.value = 'error'
  } finally {
    testLoading.value = false
  }
}

// 测试按钮类型
const getTestButtonType = () => {
  if (testStatus.value === 'success') return 'success'
  if (testStatus.value === 'error') return 'danger'
  return 'primary'
}

// 测试按钮文本
const getTestButtonText = () => {
  if (testStatus.value === 'success') return '测试通过'
  if (testStatus.value === 'error') return '测试失败'
  return '测试配置'
}

// 监听 currentRow 变化
watch(
  () => props.currentRow,
  async (currentRow) => {
    if (currentRow) {
      if (currentRow.id) {
        try {
          const res = await getProviderApi(currentRow.id)
          if (res.code === 200 && res.data) {
            formData.value = {
              id: res.data.id,
              name: res.data.name || '',
              type: res.data.type || 'openai',
              icon: res.data.icon || '',
              description: res.data.description || '',
              config: {
                api_key: res.data.config?.api_key || '',
                base_url: res.data.config?.base_url || '',
                organization_id: res.data.config?.organization_id || ''
              }
            }
          }
        } catch (error) {
          console.error('获取提供商详情失败:', error)
        }
      } else {
        formData.value = {
          ...formData.value,
          ...currentRow
        }
      }
    } else {
      formData.value = {
        id: undefined,
        name: '',
        type: 'openai',
        icon: '',
        description: '',
        config: {
          api_key: '',
          base_url: '',
          organization_id: ''
        }
      }
    }
    testStatus.value = 'idle'
  },
  { immediate: true }
)

// 提交
const submit = async () => {
  const valid = await formRef.value?.validate().catch(() => false)
  if (!valid) return false

  const submitData = {
    id: formData.value.id,
    name: formData.value.name,
    type: formData.value.type,
    icon: formData.value.icon,
    description: formData.value.description,
    config: {
      api_key: formData.value.config.api_key,
      base_url: formData.value.config.base_url || undefined,
      organization_id: formData.value.config.organization_id || undefined
    }
  }

  return submitData
}

defineExpose({ submit })
</script>

<template>
  <div class="provider-write">
    <el-form
      ref="formRef"
      :model="formData"
      :rules="rules"
      label-position="top"
      class="provider-form"
    >
      <!-- 基本信息区域 -->
      <div class="form-section">
        <div class="section-header">
          <div class="section-icon">
            <el-icon><Connection /></el-icon>
          </div>
          <div class="section-title">
            <h4>基本信息</h4>
            <p>设置提供商的名称和类型</p>
          </div>
        </div>
        <div class="section-content">
          <el-form-item label="提供商名称" prop="name">
            <el-input
              v-model="formData.name"
              placeholder="请输入提供商名称，如：我的 OpenAI"
              maxlength="100"
              show-word-limit
              clearable
            >
              <template #prefix>
                <el-icon><OfficeBuilding /></el-icon>
              </template>
            </el-input>
          </el-form-item>

          <el-form-item label="提供商类型" prop="type">
            <el-select
              v-model="formData.type"
              placeholder="请选择提供商类型"
              style="width: 100%"
              @change="handleTypeChange"
            >
              <el-option
                v-for="option in providerOptions"
                :key="option.value"
                :label="option.label"
                :value="option.value"
              >
                <span class="provider-option">
                  <span class="option-icon">{{ option.icon }}</span>
                  <span class="option-label">{{ option.label }}</span>
                </span>
              </el-option>
            </el-select>
          </el-form-item>

          <el-form-item label="描述">
            <el-input
              v-model="formData.description"
              type="textarea"
              :rows="2"
              placeholder="请输入描述（可选）"
              maxlength="500"
              show-word-limit
            />
          </el-form-item>
        </div>
      </div>

      <!-- API 配置区域 -->
      <div class="form-section">
        <div class="section-header">
          <div class="section-icon api-icon">
            <el-icon><Key /></el-icon>
          </div>
          <div class="section-title">
            <h4>API 配置</h4>
            <p>配置 API 密钥和接口地址</p>
          </div>
        </div>
        <div class="section-content">
          <el-form-item label="API Key" prop="config.api_key">
            <el-input
              v-model="formData.config.api_key"
              type="password"
              show-password
              placeholder="请输入 API Key"
              clearable
            >
              <template #prefix>
                <el-icon><Key /></el-icon>
              </template>
            </el-input>
            <div class="field-hint" v-if="apiKeyHint">
              <el-icon><InfoFilled /></el-icon>
              <span>{{ apiKeyHint }}</span>
            </div>
          </el-form-item>

          <el-form-item label="Base URL">
            <el-input
              v-model="formData.config.base_url"
              :placeholder="baseUrlPlaceholder"
              clearable
            >
              <template #prefix>
                <el-icon><Link /></el-icon>
              </template>
            </el-input>
          </el-form-item>

          <el-form-item label="Organization ID" v-if="formData.type === 'openai'">
            <el-input
              v-model="formData.config.organization_id"
              placeholder="请输入 Organization ID（可选）"
              clearable
            >
              <template #prefix>
                <el-icon><OfficeBuilding /></el-icon>
              </template>
            </el-input>
          </el-form-item>

          <!-- 测试按钮 -->
          <div class="test-section">
            <BaseButton :type="getTestButtonType()" :loading="testLoading" @click="testConfig">
              <el-icon v-if="testStatus === 'success'"><CircleCheck /></el-icon>
              <el-icon v-else-if="testStatus === 'error'"><Warning /></el-icon>
              <el-icon v-else><Setting /></el-icon>
              <span>{{ getTestButtonText() }}</span>
            </BaseButton>
            <span class="test-hint">在保存前测试配置是否正确</span>
          </div>
        </div>
      </div>
    </el-form>
  </div>
</template>

<style scoped lang="scss">
.provider-write {
  padding: 10px 0;
}

.provider-form {
  .form-section {
    background: #ffffff;
    border: 1px solid #e5e7eb;
    border-radius: 12px;
    padding: 24px;
    margin-bottom: 20px;

    &:last-child {
      margin-bottom: 0;
    }

    .section-header {
      display: flex;
      align-items: flex-start;
      gap: 16px;
      margin-bottom: 24px;
      padding-bottom: 16px;
      border-bottom: 1px solid #f3f4f6;

      .section-icon {
        width: 44px;
        height: 44px;
        border-radius: 10px;
        background: linear-gradient(135deg, #10b981 0%, #059669 100%);
        display: flex;
        align-items: center;
        justify-content: center;
        flex-shrink: 0;

        .el-icon {
          font-size: 22px;
          color: #ffffff;
        }

        &.api-icon {
          background: linear-gradient(135deg, #f59e0b 0%, #d97706 100%);
        }
      }

      .section-title {
        flex: 1;

        h4 {
          font-size: 16px;
          font-weight: 600;
          color: #111827;
          margin: 0 0 4px 0;
        }

        p {
          font-size: 13px;
          color: #6b7280;
          margin: 0;
        }
      }
    }

    .section-content {
      :deep(.el-form-item) {
        margin-bottom: 20px;

        &:last-child {
          margin-bottom: 0;
        }

        .el-form-item__label {
          font-weight: 500;
          color: #374151;
        }
      }

      :deep(.el-input__wrapper) {
        border-radius: 8px;
      }

      :deep(.el-select) {
        .el-input__wrapper {
          border-radius: 8px;
        }
      }

      :deep(.el-textarea__inner) {
        border-radius: 8px;
      }
    }
  }

  .provider-option {
    display: flex;
    align-items: center;
    gap: 10px;

    .option-icon {
      font-size: 18px;
    }

    .option-label {
      color: #374151;
    }
  }

  .field-hint {
    display: flex;
    align-items: center;
    gap: 6px;
    margin-top: 8px;
    font-size: 12px;
    color: #6b7280;

    .el-icon {
      color: #9ca3af;
    }
  }

  .test-section {
    display: flex;
    align-items: center;
    gap: 16px;
    margin-top: 24px;
    padding-top: 20px;
    border-top: 1px solid #f3f4f6;

    .test-hint {
      font-size: 13px;
      color: #9ca3af;
    }
  }
}
</style>
