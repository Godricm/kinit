<script setup lang="tsx">
import { Form, FormSchema } from '@/components/Form'
import { useForm } from '@/hooks/web/useForm'
import { PropType, reactive, watch, ref, computed } from 'vue'
import { useValidator } from '@/hooks/web/useValidator'
import { getProviderApi, testProviderConfigApi } from '@/api/llm/provider'
import { ElMessage } from 'element-plus'
import { BaseButton } from '@/components/Button'

const { required } = useValidator()

const props = defineProps({
  currentRow: {
    type: Object as PropType<any>,
    default: () => null
  }
})

const { formRegister, formMethods } = useForm()
const { setValues, getFormData, getElFormExpose, getValue } = formMethods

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
  openai: '在 https://platform.openai.com/api-keys 获取',
  anthropic: '在 https://console.anthropic.com 获取',
  qwen: '在阿里云DashScope控制台获取',
  glm: '在智谱AI开放平台 https://open.bigmodel.cn 获取',
  moonshot: '在 https://platform.moonshot.cn 获取',
  yi: '在零一万物开放平台 https://platform.01.ai 获取',
  deepseek: '在 https://platform.deepseek.com 获取',
  mistral: '在 https://console.mistral.ai 获取',
  ollama: '本地部署无需API Key，可留空'
}

// 动态获取当前提供商类型
const currentProviderType = ref<string>('openai')

// 计算Base URL的placeholder
const baseUrlPlaceholder = computed(() => {
  const type = currentProviderType.value
  const defaultUrl = DEFAULT_BASE_URLS[type]
  return defaultUrl ? `默认: ${defaultUrl}` : '请输入 Base URL（可选）'
})

// 计算API Key的placeholder
const apiKeyPlaceholder = computed(() => {
  const type = currentProviderType.value
  const hint = API_KEY_HINTS[type]
  return hint ? `请输入 API Key（${hint}）` : '请输入 API Key'
})

const formSchema = reactive<FormSchema[]>([
  {
    field: 'name',
    label: '提供商名称',
    colProps: {
      span: 24
    },
    component: 'Input',
    componentProps: {
      placeholder: '请输入提供商名称'
    },
    rules: required()
  },
  {
    field: 'type',
    label: '提供商类型',
    colProps: {
      span: 24
    },
    component: 'Select',
    componentProps: {
      placeholder: '请选择提供商类型',
      options: [
        // 国际提供商
        { label: 'OpenAI (GPT系列)', value: 'openai' },
        { label: 'Anthropic (Claude系列)', value: 'anthropic' },
        { label: 'Mistral AI', value: 'mistral' },

        // 国产LLM
        { label: '阿里云通义千问 (Qwen)', value: 'qwen' },
        { label: '智谱AI (ChatGLM)', value: 'glm' },
        { label: '月之暗面 (Kimi)', value: 'moonshot' },
        { label: '零一万物 (Yi)', value: 'yi' },
        { label: '深度求索 (DeepSeek)', value: 'deepseek' },

        // 本地部署
        { label: 'Ollama (本地部署)', value: 'ollama' },

        // 自定义
        { label: '自定义', value: 'custom' }
      ],
      onChange: (value: any) => {
        currentProviderType.value = value
        // 自动填充默认Base URL
        const defaultUrl = DEFAULT_BASE_URLS[value]
        if (defaultUrl) {
          // 如果用户未手动填写Base URL，则自动填充
          const currentBaseUrl = getValue('config.base_url')
          if (!currentBaseUrl) {
            setValues({ 'config.base_url': defaultUrl })
          }
        }
      }
    },
    rules: required()
  },
  {
    field: 'icon',
    label: '图标URL',
    colProps: {
      span: 24
    },
    component: 'Input',
    componentProps: {
      placeholder: '请输入图标URL（可选）'
    }
  },
  {
    field: 'description',
    label: '描述',
    colProps: {
      span: 24
    },
    component: 'Input',
    componentProps: {
      type: 'textarea',
      rows: 3,
      placeholder: '请输入描述（可选）'
    }
  },
  {
    field: 'config',
    label: '配置信息',
    colProps: {
      span: 24
    },
    component: 'Divider'
  },
  {
    field: 'config.api_key',
    label: 'API Key',
    colProps: {
      span: 24
    },
    component: 'Input',
    componentProps: {
      type: 'password',
      showPassword: true,
      get placeholder() {
        return apiKeyPlaceholder.value
      }
    },
    rules: required()
  },
  {
    field: 'config.base_url',
    label: 'Base URL',
    colProps: {
      span: 24
    },
    component: 'Input',
    componentProps: {
      get placeholder() {
        return baseUrlPlaceholder.value
      }
    }
  },
  {
    field: 'config.organization_id',
    label: 'Organization ID',
    colProps: {
      span: 24
    },
    component: 'Input',
    componentProps: {
      placeholder: '请输入 Organization ID（可选，仅 OpenAI 需要）'
    }
  }
])

const testLoading = ref(false)

const testConfig = async () => {
  const formData = await getFormData()
  if (!formData) {
    return
  }

  if (!formData.type) {
    ElMessage.warning('请先选择提供商类型')
    return
  }

  if (!formData.config?.api_key) {
    ElMessage.warning('请先输入 API Key')
    return
  }

  testLoading.value = true
  try {
    const res = await testProviderConfigApi({
      provider_type: formData.type,
      config: formData.config || {}
    })
    if (res.code === 200) {
      const success = res.data?.success
      if (success) {
        ElMessage.success('配置测试成功')
      } else {
        ElMessage.warning(res.data?.message || '配置测试失败')
      }
    } else {
      ElMessage.error(res.msg || '测试失败')
    }
  } catch (error: any) {
    ElMessage.error(error.message || '测试失败')
  } finally {
    testLoading.value = false
  }
}

watch(
  () => props.currentRow,
  async (currentRow) => {
    if (currentRow) {
      // 如果是编辑，需要获取完整数据（包含配置）
      if (currentRow.id) {
        try {
          const res = await getProviderApi(currentRow.id)
          if (res.code === 200 && res.data) {
            setValues(res.data)
            currentProviderType.value = res.data.type || 'openai'
          }
        } catch (error) {
          console.error('获取提供商详情失败:', error)
          setValues(currentRow)
          currentProviderType.value = currentRow.type || 'openai'
        }
      } else {
        setValues(currentRow)
        currentProviderType.value = currentRow.type || 'openai'
      }
    } else {
      setValues({
        type: 'openai',
        config: {}
      })
      currentProviderType.value = 'openai'
    }
  },
  {
    immediate: true
  }
)

const submit = async () => {
  const elForm = await getElFormExpose()
  const valid = await elForm?.validate().catch(() => {})
  if (!valid) return false

  const formData = await getFormData()
  if (!formData) return false

  // 处理配置数据 - 从嵌套的config对象或扁平的config.xxx字段中获取
  const config: any = {}
  
  // 尝试从嵌套对象获取
  if (formData.config?.api_key) {
    config.api_key = formData.config.api_key
  } else if (formData['config.api_key']) {
    // 兼容扁平结构
    config.api_key = formData['config.api_key']
  }
  
  if (formData.config?.base_url) {
    config.base_url = formData.config.base_url
  } else if (formData['config.base_url']) {
    config.base_url = formData['config.base_url']
  }
  
  if (formData.config?.organization_id) {
    config.organization_id = formData.config.organization_id
  } else if (formData['config.organization_id']) {
    config.organization_id = formData['config.organization_id']
  }

  // 构建提交数据（移除扁平的config.xxx字段）
  const submitData: any = {
    name: formData.name,
    type: formData.type,
    icon: formData.icon,
    description: formData.description,
    id: props.currentRow?.id,
    config: Object.keys(config).length > 0 ? config : {}
  }

  return submitData
}

defineExpose({
  submit
})
</script>

<template>
  <Form :schema="formSchema" @register="formRegister" class="provider-form" label-width="120px">
    <template #config>
      <div style="margin-top: 10px">
        <BaseButton type="primary" :loading="testLoading" @click="testConfig">
          测试配置
        </BaseButton>
        <span style="margin-left: 10px; color: #909399; font-size: 12px">
          在保存前测试配置是否正确
        </span>
      </div>
    </template>
  </Form>
</template>

<style scoped>
.provider-form {
  padding: 20px 0;
}
</style>
