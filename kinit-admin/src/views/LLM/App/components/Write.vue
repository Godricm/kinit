<script setup lang="tsx">
import { Form, FormSchema } from '@/components/Form'
import { useForm } from '@/hooks/web/useForm'
import { PropType, reactive, watch, ref, onMounted } from 'vue'
import { useValidator } from '@/hooks/web/useValidator'
import { getAppApi } from '@/api/llm/app'
import { getProviderListApi } from '@/api/llm/provider'
import { getPromptListApi, getPromptApi, testPromptApi } from '@/api/llm/prompt'
import { ElMessage, ElInput, ElButton, ElCard } from 'element-plus'
import { get } from 'lodash-es'

const { required } = useValidator()

const props = defineProps({
  currentRow: {
    type: Object as PropType<any>,
    default: () => null
  }
})

const { formRegister, formMethods } = useForm()
const { setValues, setValue, getFormData, getElFormExpose, getFormExpose } = formMethods

const providerOptions = ref<Array<{ label: string; value: number }>>([])
const promptTemplateOptions = ref<Array<{ label: string; value: number }>>([])
const selectedPromptTemplate = ref<any>(null)
const promptVariables = ref<Record<string, string>>({})
const renderedPromptContent = ref<string>('')
const renderLoading = ref(false)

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

// 加载 Prompt 模板列表
const loadPromptTemplates = async () => {
  try {
    const res = await getPromptListApi({ page: 1, limit: 100 })
    if (res.code === 200 && res.data) {
      promptTemplateOptions.value = res.data.map((t: any) => ({
        label: `${t.name}${t.is_system ? ' (系统)' : ''}`,
        value: t.id
      }))

      // 更新 formSchema 中的 options
      const templateField = formSchema.find((f) => f.field === 'config.prompt_template_id')
      if (templateField && templateField.componentProps) {
        templateField.componentProps.options = promptTemplateOptions.value
      }
    }
  } catch (error) {
    console.error('加载 Prompt 模板列表失败:', error)
  }
}

// 当选择 Prompt 模板时，加载模板详情并提取变量
const handlePromptTemplateChange = async (value: string | number | boolean | Object | null) => {
  if (!value) {
    selectedPromptTemplate.value = null
    promptVariables.value = {}
    renderedPromptContent.value = ''
    return
  }

  // 将 value 转换为 number 类型
  const templateId =
    typeof value === 'number' ? value : typeof value === 'string' ? parseInt(value) : null
  if (!templateId || isNaN(templateId)) {
    ElMessage.error('无效的模板ID')
    return
  }

  try {
    const res = await getPromptApi(templateId)
    if (res.code === 200 && res.data) {
      selectedPromptTemplate.value = res.data
      // 将模板内容自动填充到自定义 Prompt 字段
      if (res.data.content) {
        await setValue('config.prompt_content', res.data.content)
      }
      // 初始化变量值
      if (res.data.variables && Array.isArray(res.data.variables)) {
        const vars: Record<string, string> = {}
        res.data.variables.forEach((v: string) => {
          vars[v] = ''
        })
        promptVariables.value = vars
      } else {
        promptVariables.value = {}
      }
      renderedPromptContent.value = ''
    }
  } catch (error: any) {
    console.error('加载 Prompt 模板详情失败:', error)
    const errorMsg =
      error?.response?.data?.msg ||
      error?.response?.data?.message ||
      error?.message ||
      '加载模板详情失败'
    ElMessage.error(errorMsg)
  }
}

// 渲染 Prompt 模板预览
const renderPromptPreview = async () => {
  if (!selectedPromptTemplate.value) {
    ElMessage.warning('请先选择 Prompt 模板')
    return
  }

  renderLoading.value = true
  try {
    const res = await testPromptApi({
      content: selectedPromptTemplate.value.content,
      variables: promptVariables.value
    })
    if (res.code === 200 && res.data) {
      renderedPromptContent.value = res.data.rendered_content
      if (res.data.missing_variables.length > 0) {
        ElMessage.warning(`缺少变量: ${res.data.missing_variables.join(', ')}`)
      } else {
        ElMessage.success('渲染成功')
      }
    }
  } catch (error: any) {
    ElMessage.error(error.message || '渲染失败')
    renderedPromptContent.value = ''
  } finally {
    renderLoading.value = false
  }
}

// 监听变量变化，自动清空预览
watch(
  promptVariables,
  () => {
    renderedPromptContent.value = ''
  },
  { deep: true }
)

onMounted(() => {
  loadProviders()
  loadPromptTemplates()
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
  },
  {
    field: 'config',
    label: 'Prompt 配置',
    colProps: {
      span: 24
    },
    component: 'Divider'
  },
  {
    field: 'config.prompt_template_id',
    label: 'Prompt 模板',
    colProps: {
      span: 24
    },
    component: 'Select',
    componentProps: {
      placeholder: '请选择 Prompt 模板（可选，也可以直接填写自定义 Prompt）',
      options: promptTemplateOptions,
      filterable: true,
      clearable: true,
      on: {
        change: (value: string | number | boolean | Object | null) => {
          handlePromptTemplateChange(value)
        }
      }
    }
  },
  {
    field: 'config.prompt_content',
    label: '自定义 Prompt',
    colProps: {
      span: 24
    },
    component: 'Input',
    componentProps: {
      type: 'textarea',
      rows: 8,
      placeholder:
        '如果未选择模板，可以在这里直接填写 Prompt 内容。如果选择了模板，这里可以留空或覆盖模板内容。'
    }
  }
])

watch(
  () => props.currentRow,
  async (currentRow) => {
    // 每次打开对话框时加载提供商列表和 Prompt 模板列表
    await loadProviders()
    await loadPromptTemplates()

    if (currentRow && currentRow.id) {
      // 如果是编辑，需要获取完整数据
      try {
        const appId = typeof currentRow.id === 'string' ? parseInt(currentRow.id) : currentRow.id
        const res = await getAppApi(appId)
        if (res.code === 200 && res.data) {
          setValues(res.data)
          // 如果已有 prompt_template_id，加载模板详情
          if (res.data.config?.prompt_template_id) {
            await handlePromptTemplateChange(res.data.config.prompt_template_id)
            // 如果已有 prompt_variables，恢复变量值
            if (res.data.config?.prompt_variables) {
              promptVariables.value = { ...res.data.config.prompt_variables }
            }
          }
        } else {
          // 如果获取失败，使用传入的数据
          setValues(currentRow)
        }
      } catch (error) {
        console.error('获取应用详情失败:', error)
        // 如果获取失败，使用传入的数据
        setValues(currentRow)
      }
    } else if (currentRow && !currentRow.id) {
      // 新增场景，使用传入的数据
      setValues(currentRow)
    } else {
      // 清空表单，初始化默认值
      setValues({
        mode: 'chat',
        status: 'draft',
        is_public: false,
        config: {
          temperature: 0.7
        }
      })
      selectedPromptTemplate.value = null
      promptVariables.value = {}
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

  // 直接获取 Form 组件的 formModel（这是最直接的方式）
  const formInstance = await getFormExpose()
  if (!formInstance || !formInstance.formModel) {
    ElMessage.error('表单数据获取失败')
    return false
  }

  const formModel = formInstance.formModel

  // 打印完整的 formModel 以便调试
  console.log('=== formModel 原始数据 ===')
  console.log(JSON.stringify(formModel, null, 2))
  console.log('formModel.config:', formModel.config)
  console.log('formModel.config?.prompt_content:', formModel.config?.prompt_content)

  // 构建提交数据 - 直接从 formModel 获取所有字段
  const submitData: any = {
    name: formModel.name,
    description: formModel.description,
    icon: formModel.icon,
    mode: formModel.mode || 'chat',
    status: formModel.status || 'draft',
    is_public: formModel.is_public ?? false
  }

  // 处理 config 对象 - 直接从 formModel.config 获取，确保获取到用户修改的值
  const formConfig = formModel.config || {}
  const config: any = {}

  // 逐个字段处理，确保所有字段都被正确获取
  if (formConfig.provider_id !== undefined) {
    config.provider_id = formConfig.provider_id
  }
  if (formConfig.model_id !== undefined) {
    config.model_id = formConfig.model_id
  }
  if (formConfig.temperature !== undefined) {
    config.temperature = formConfig.temperature
  }
  if (formConfig.max_tokens !== undefined) {
    config.max_tokens = formConfig.max_tokens
  }
  if (formConfig.prompt_template_id !== undefined) {
    config.prompt_template_id = formConfig.prompt_template_id
    // 如果有变量值，保存变量
    if (Object.keys(promptVariables.value).length > 0) {
      config.prompt_variables = promptVariables.value
    }
  }

  // 关键：prompt_content 必须直接从 formConfig 获取，无论值是什么（包括空字符串）
  // 使用 in 操作符检查字段是否存在，如果存在就保存
  if ('prompt_content' in formConfig) {
    config.prompt_content = formConfig.prompt_content
    console.log('找到 prompt_content 字段，值为:', formConfig.prompt_content)
  } else {
    console.warn('警告：formConfig 中没有 prompt_content 字段')
    console.log('formConfig 的所有键:', Object.keys(formConfig))
  }

  submitData.config = config

  // 如果是编辑，确保 id 存在且类型正确
  if (props.currentRow?.id) {
    submitData.id =
      typeof props.currentRow.id === 'string' ? parseInt(props.currentRow.id) : props.currentRow.id
  }

  // 最终调试日志
  console.log('=== 最终提交数据 ===')
  console.log('submitData:', JSON.stringify(submitData, null, 2))
  console.log('submitData.config.prompt_content:', submitData.config.prompt_content)

  return submitData
}

defineExpose({
  submit
})
</script>

<template>
  <Form :schema="formSchema" @register="formRegister" class="app-form" label-width="120px" />

  <!-- Prompt 模板变量配置区域 -->
  <ElCard
    v-if="selectedPromptTemplate"
    shadow="never"
    class="prompt-variables-section"
    style="margin-top: 20px"
  >
    <template #header>
      <div style="display: flex; justify-content: space-between; align-items: center">
        <span>Prompt 模板变量配置</span>
        <ElButton
          v-if="selectedPromptTemplate.variables && selectedPromptTemplate.variables.length > 0"
          type="primary"
          size="small"
          :loading="renderLoading"
          @click="renderPromptPreview"
        >
          预览渲染结果
        </ElButton>
      </div>
    </template>

    <div v-if="selectedPromptTemplate.variables && selectedPromptTemplate.variables.length > 0">
      <div
        v-for="varName in selectedPromptTemplate.variables"
        :key="varName"
        style="margin-bottom: 12px"
      >
        <label
          style="
            display: inline-block;
            width: 120px;
            font-weight: 500;
            color: #606266;
            vertical-align: top;
            padding-top: 8px;
          "
        >
          {{ varName }}:
        </label>
        <ElInput
          v-model="promptVariables[varName]"
          :placeholder="`请输入 ${varName} 的值`"
          style="width: calc(100% - 130px); display: inline-block"
          clearable
        />
      </div>

      <!-- 原始模板内容 -->
      <div style="margin-top: 20px; padding: 15px; background: #f5f7fa; border-radius: 4px">
        <div style="margin-bottom: 10px; font-weight: 500; color: #303133">原始模板内容：</div>
        <div
          style="
            white-space: pre-wrap;
            font-family: monospace;
            font-size: 13px;
            color: #606266;
            line-height: 1.6;
          "
        >
          {{ selectedPromptTemplate.content }}
        </div>
      </div>

      <!-- 渲染后的内容预览 -->
      <div
        v-if="renderedPromptContent"
        style="
          margin-top: 15px;
          padding: 15px;
          background: #ecf5ff;
          border: 1px solid #b3d8ff;
          border-radius: 4px;
        "
      >
        <div style="margin-bottom: 10px; font-weight: 500; color: #303133">渲染后的内容：</div>
        <div
          style="
            white-space: pre-wrap;
            font-family: monospace;
            font-size: 13px;
            color: #303133;
            line-height: 1.6;
          "
        >
          {{ renderedPromptContent }}
        </div>
      </div>
    </div>
    <div v-else style="color: #909399; text-align: center; padding: 20px">
      该模板没有变量，可以直接使用
    </div>
  </ElCard>
</template>

<style scoped>
.app-form {
  padding: 20px 0;
}
</style>
