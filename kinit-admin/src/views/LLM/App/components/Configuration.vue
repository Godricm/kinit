<script setup lang="tsx">
import { Form, FormSchema } from '@/components/Form'
import { useForm } from '@/hooks/web/useForm'
import { PropType, reactive, watch, ref, onMounted, computed, unref, nextTick } from 'vue'
import { getAppApi, putAppApi, addAppApi } from '@/api/llm/app'
import { getProviderListApi } from '@/api/llm/provider'
import { getPromptListApi, getPromptApi, testPromptApi } from '@/api/llm/prompt'
import { ElMessage, ElInput, ElButton, ElCard } from 'element-plus'

const props = defineProps<{
  appDetail: any
  appId: string | number
}>()

const isCreateMode = computed(() => {
  // 检查是否为空字符串、null 或 undefined
  const hasNoAppDetail = !props.appDetail || props.appDetail === null
  const hasNoAppId =
    !props.appId || props.appId === '' || props.appId === null || props.appId === undefined
  return hasNoAppDetail && hasNoAppId
})

const emit = defineEmits<{
  refresh: []
}>()

const { formRegister, formMethods } = useForm()
const { setValues, setValue, getFormData, getElFormExpose, getFormExpose } = formMethods

const providerOptions = ref<Array<{ label: string; value: number }>>([])
const promptTemplateOptions = ref<Array<{ label: string; value: number }>>([])
const selectedPromptTemplate = ref<any>(null)
const promptVariables = ref<Record<string, string>>({})
const renderedPromptContent = ref<string>('')
const renderLoading = ref(false)
const saveLoading = ref(false)

// 加载提供商列表
const loadProviders = async () => {
  try {
    const res = await getProviderListApi({ page: 1, limit: 100 })
    if (res.code === 200 && res.data) {
      providerOptions.value = res.data.map((p: any) => ({
        label: `${p.name} (${p.type})`,
        value: p.id
      }))

      // providerOptions 是 ref，formSchema 中直接引用会自动更新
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

      // promptTemplateOptions 是 ref，formSchema 中直接引用会自动更新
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
      if (res.data.content) {
        await setValue('config.prompt_content', res.data.content)
      }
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

// 保存配置
const handleSave = async () => {
  const elForm = await getElFormExpose()
  const valid = await elForm?.validate().catch(() => {})
  if (!valid) return

  const formInstance = await getFormExpose()
  if (!formInstance || !formInstance.formModel) {
    ElMessage.error('表单数据获取失败')
    return
  }

  const formModel = formInstance.formModel
  const formConfig = formModel.config || {}
  const config: any = {}

  // 构建配置对象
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
    if (Object.keys(promptVariables.value).length > 0) {
      config.prompt_variables = promptVariables.value
    }
  }
  if ('prompt_content' in formConfig) {
    config.prompt_content = formConfig.prompt_content
  }

  saveLoading.value = true
  try {
    let res
    if (isCreateMode.value) {
      // 创建模式：需要包含名称和模式等必填字段
      if (!formModel.name || !formModel.name.trim()) {
        ElMessage.error('请输入应用名称')
        return
      }
      if (!formModel.mode) {
        ElMessage.error('请选择应用模式')
        return
      }

      const submitData: any = {
        name: formModel.name.trim(),
        mode: formModel.mode,
        description: formModel.description?.trim() || '',
        config: config
      }
      res = await addAppApi(submitData)
      if (res.code === 200) {
        ElMessage.success('应用创建成功')
        emit('refresh')
      } else {
        ElMessage.error(res.msg || '创建失败')
      }
    } else {
      // 编辑模式
      const submitData: any = {
        id: props.appDetail?.id || props.appId,
        config: config
      }
      res = await putAppApi(submitData)
      if (res.code === 200) {
        ElMessage.success('配置保存成功')
        emit('refresh')
      } else {
        ElMessage.error(res.msg || '保存失败')
      }
    }
  } catch (error: any) {
    ElMessage.error(error.message || (isCreateMode.value ? '创建失败' : '保存失败'))
  } finally {
    saveLoading.value = false
  }
}

// 监听变量变化
watch(
  promptVariables,
  () => {
    renderedPromptContent.value = ''
  },
  { deep: true }
)

// 监听 appDetail 变化，加载配置
watch(
  () => props.appDetail,
  async (appDetail) => {
    if (appDetail && appDetail.id) {
      await loadProviders()
      await loadPromptTemplates()

      try {
        const res = await getAppApi(appDetail.id)
        if (res.code === 200 && res.data) {
          // 只设置配置相关字段
          setValues({
            config: res.data.config || {}
          })
          // 如果已有 prompt_template_id，加载模板详情
          if (res.data.config?.prompt_template_id) {
            await handlePromptTemplateChange(res.data.config.prompt_template_id)
            if (res.data.config?.prompt_variables) {
              promptVariables.value = { ...res.data.config.prompt_variables }
            }
          }
        }
      } catch (error) {
        console.error('获取应用配置失败:', error)
      }
    }
  },
  {
    immediate: true,
    deep: true
  }
)

onMounted(async () => {
  await Promise.all([loadProviders(), loadPromptTemplates()])
  // 数据加载后更新表单
  await nextTick()
  updateFormSchema()
})

// 基础表单配置（公共字段）- 使用 computed 以便访问 ref
const baseFormSchema = computed<FormSchema[]>(() => [
  {
    field: 'config.provider_id',
    label: '提供商',
    colProps: {
      span: 24
    },
    component: 'Select',
    componentProps: {
      placeholder: '请选择提供商',
      options: providerOptions.value || [],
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
      options: promptTemplateOptions.value || [],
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

// 创建模式下需要的额外字段
const createModeFields: FormSchema[] = [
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
    rules: [{ required: true, message: '请输入应用名称', trigger: 'blur' }]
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
        { label: '对话型', value: 'chat' },
        { label: '文本生成', value: 'completion' },
        { label: '工作流', value: 'workflow' },
        { label: '智能体', value: 'agent' }
      ]
    },
    value: 'chat',
    rules: [{ required: true, message: '请选择应用模式', trigger: 'change' }]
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
    field: 'config',
    label: '模型配置',
    colProps: {
      span: 24
    },
    component: 'Divider'
  }
]

// 动态生成表单配置 - 使用 reactive 数组（与其他组件保持一致）
const formSchema = reactive<FormSchema[]>([])

// 更新表单配置的函数
const updateFormSchema = () => {
  const newSchema: FormSchema[] = isCreateMode.value
    ? [...createModeFields, ...unref(baseFormSchema)]
    : [
        {
          field: 'config',
          label: '模型配置',
          colProps: {
            span: 24
          },
          component: 'Divider'
        },
        ...unref(baseFormSchema)
      ]

  // 清空并重新填充 reactive 数组
  formSchema.length = 0
  formSchema.push(...newSchema)
}

// 监听创建模式和基础配置变化，更新表单配置
watch(
  () => [isCreateMode.value, baseFormSchema.value],
  () => {
    updateFormSchema()
  },
  { immediate: true, deep: true }
)
</script>

<template>
  <div class="configuration-page">
    <Form
      v-if="formSchema.length > 0"
      :schema="formSchema"
      @register="formRegister"
      class="config-form"
      label-width="120px"
    />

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

    <!-- 保存按钮 -->
    <div class="config-actions">
      <el-button type="primary" :loading="saveLoading" @click="handleSave">
        {{ isCreateMode ? '创建应用' : '保存配置' }}
      </el-button>
    </div>
  </div>
</template>

<style scoped lang="scss">
.configuration-page {
  .config-form {
    padding: 20px 0;
  }

  .config-actions {
    margin-top: 24px;
    padding-top: 24px;
    border-top: 1px solid var(--border-light, #e5e7eb);
    text-align: right;
  }
}
</style>
