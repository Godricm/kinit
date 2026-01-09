<script setup lang="tsx">
import { Form, FormSchema } from '@/components/Form'
import { useForm } from '@/hooks/web/useForm'
import { PropType, reactive, watch, ref, onMounted } from 'vue'
import { useValidator } from '@/hooks/web/useValidator'
import { getAppApi } from '@/api/llm/app'
import { getProviderListApi } from '@/api/llm/provider'
import { ElMessage } from 'element-plus'

const { required } = useValidator()

const props = defineProps({
  currentRow: {
    type: Object as PropType<any>,
    default: () => null
  }
})

const { formRegister, formMethods } = useForm()
const { setValues, getFormData, getElFormExpose } = formMethods

const providerOptions = ref<Array<{ label: string; value: number }>>([])

// 加载提供商列表
const loadProviders = async () => {
  try {
    const res = await getProviderListApi({ page: 1, limit: 100 })
    if (res.code === 200 && res.data) {
      providerOptions.value = res.data.map((p: any) => ({
        label: `${p.name} (${p.type})`,
        value: p.id
      }))

      // 更新 formSchema 中的 options
      const providerField = formSchema.find((f) => f.field === 'config.provider_id')
      if (providerField && providerField.componentProps) {
        providerField.componentProps.options = providerOptions.value
      }
    }
  } catch (error) {
    console.error('加载提供商列表失败:', error)
  }
}

onMounted(() => {
  loadProviders()
})

const formSchema = reactive<FormSchema[]>([
  {
    field: 'name',
    label: '应用名称',
    colProps: {
      span: 24
    },
    component: 'Input',
    componentProps: {
      placeholder: '请输入应用名称'
    },
    rules: required()
  },
  {
    field: 'mode',
    label: '应用模式',
    colProps: {
      span: 24
    },
    component: 'Select',
    componentProps: {
      placeholder: '请选择应用模式',
      options: [
        { label: '对话', value: 'chat' },
        { label: '补全', value: 'completion' },
        { label: '智能体', value: 'agent' },
        { label: '工作流', value: 'workflow' }
      ]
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
    label: '应用描述',
    colProps: {
      span: 24
    },
    component: 'Input',
    componentProps: {
      type: 'textarea',
      rows: 3,
      placeholder: '请输入应用描述（可选）'
    }
  },
  {
    field: 'is_public',
    label: '是否公开',
    colProps: {
      span: 24
    },
    component: 'RadioGroup',
    componentProps: {
      options: [
        { label: '公开', value: true },
        { label: '私有', value: false }
      ]
    },
    value: false
  },
  {
    field: 'config',
    label: '应用配置',
    colProps: {
      span: 24
    },
    component: 'Divider'
  },
  {
    field: 'config.provider_id',
    label: '提供商',
    colProps: {
      span: 24
    },
    component: 'Select',
    componentProps: {
      placeholder: '请选择提供商',
      options: providerOptions,
      filterable: true
    }
  },
  {
    field: 'config.model_id',
    label: '模型ID',
    colProps: {
      span: 24
    },
    component: 'Input',
    componentProps: {
      placeholder: '请输入模型ID，如：gpt-4, claude-3-sonnet'
    }
  },
  {
    field: 'config.temperature',
    label: '温度参数',
    colProps: {
      span: 12
    },
    component: 'InputNumber',
    componentProps: {
      placeholder: '0.0 - 2.0',
      min: 0,
      max: 2,
      step: 0.1,
      precision: 1
    },
    value: 0.7
  },
  {
    field: 'config.max_tokens',
    label: '最大Token数',
    colProps: {
      span: 12
    },
    component: 'InputNumber',
    componentProps: {
      placeholder: '最大token数',
      min: 1,
      max: 100000
    }
  }
])

watch(
  () => props.currentRow,
  async (currentRow) => {
    // 每次打开对话框时加载提供商列表
    await loadProviders()

    if (currentRow) {
      // 如果是编辑，需要获取完整数据
      if (currentRow.id) {
        try {
          const res = await getAppApi(currentRow.id)
          if (res.code === 200 && res.data) {
            setValues(res.data)
          }
        } catch (error) {
          console.error('获取应用详情失败:', error)
          setValues(currentRow)
        }
      } else {
        setValues(currentRow)
      }
    } else {
      setValues({
        mode: 'chat',
        status: 'draft',
        is_public: false,
        config: {
          temperature: 0.7
        }
      })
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

  // 处理配置数据
  const config: any = {}
  if (formData['config.provider_id']) {
    config.provider_id = formData['config.provider_id']
  }
  if (formData['config.model_id']) {
    config.model_id = formData['config.model_id']
  }
  if (formData['config.temperature'] !== undefined) {
    config.temperature = formData['config.temperature']
  }
  if (formData['config.max_tokens']) {
    config.max_tokens = formData['config.max_tokens']
  }

  return {
    ...formData,
    id: props.currentRow?.id,
    config: Object.keys(config).length > 0 ? config : {}
  }
}

defineExpose({
  submit
})
</script>

<template>
  <Form :schema="formSchema" @register="formRegister" class="app-form" label-width="120px" />
</template>

<style scoped>
.app-form {
  padding: 20px 0;
}
</style>
