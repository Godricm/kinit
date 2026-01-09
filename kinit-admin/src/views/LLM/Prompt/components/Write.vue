<script setup lang="tsx">
import { Form, FormSchema } from '@/components/Form'
import { useForm } from '@/hooks/web/useForm'
import { PropType, reactive, watch, ref, computed, onMounted } from 'vue'
import { useValidator } from '@/hooks/web/useValidator'
import { getPromptApi, testPromptApi } from '@/api/llm/prompt'
import { getAppListApi } from '@/api/llm/app'
import { ElMessage, ElCard, ElDivider, ElTag, ElInput } from 'element-plus'
import { BaseButton } from '@/components/Button'

const { required } = useValidator()

const props = defineProps({
  currentRow: {
    type: Object as PropType<any>,
    default: () => null
  }
})

const { formRegister, formMethods } = useForm()
const { setValues, getFormData, getElFormExpose } = formMethods

const appOptions = ref<Array<{ label: string; value: number }>>([])
const extractedVariables = ref<string[]>([])
const testVariables = ref<Record<string, string>>({})
const testResult = ref<{
  rendered_content: string
  variables: string[]
  missing_variables: string[]
} | null>(null)
const testLoading = ref(false)

// 格式化变量显示
const formatVariable = (varName: string) => {
  return `{{${varName}}}`
}

// 加载应用列表
const loadApps = async () => {
  try {
    const res = await getAppListApi({ page: 1, limit: 100 })
    if (res.code === 200 && res.data) {
      appOptions.value = res.data.map((app: any) => ({
        label: app.name,
        value: app.id
      }))

      // 更新 formSchema 中的 options
      const appField = formSchema.find((f) => f.field === 'app_id')
      if (appField && appField.componentProps) {
        appField.componentProps.options = appOptions.value
      }
    }
  } catch (error) {
    console.error('加载应用列表失败:', error)
  }
}

// 提取变量（简单的正则匹配，与后端保持一致）
const extractVariables = (content: string) => {
  try {
    const pattern = /\{\{\s*([a-zA-Z_][a-zA-Z0-9_]*)\s*\}\}/g
    const variables: string[] = []
    const seen = new Set<string>()
    let match
    while ((match = pattern.exec(content)) !== null) {
      const varName = match[1]
      if (!seen.has(varName)) {
        seen.add(varName)
        variables.push(varName)
      }
    }
    extractedVariables.value = variables

    // 确保 testVariables.value 已初始化
    if (!testVariables.value) {
      testVariables.value = {}
    }

    // 同步到测试变量
    variables.forEach((v) => {
      if (!(v in testVariables.value)) {
        testVariables.value[v] = ''
      }
    })
    // 删除不存在的变量
    Object.keys(testVariables.value).forEach((v) => {
      if (!variables.includes(v)) {
        delete testVariables.value[v]
      }
    })
  } catch (error) {
    console.error('extractVariables error:', error)
  }
}

// 测试 Prompt
const handleTest = async () => {
  const formData = await getFormData()
  if (!formData || !formData.content) {
    ElMessage.warning('请先输入 Prompt 内容')
    return
  }

  testLoading.value = true
  try {
    const res = await testPromptApi({
      content: formData.content,
      variables: testVariables.value
    })
    if (res.code === 200 && res.data) {
      testResult.value = res.data
      if (res.data.missing_variables.length > 0) {
        ElMessage.warning(`缺少变量: ${res.data.missing_variables.join(', ')}`)
      } else {
        ElMessage.success('测试成功')
      }
    }
  } catch (error: any) {
    ElMessage.error(error.message || '测试失败')
  } finally {
    testLoading.value = false
  }
}

const formSchema = reactive<FormSchema[]>([
  {
    field: 'app_id',
    label: '所属应用',
    colProps: {
      span: 24
    },
    component: 'Select',
    componentProps: {
      placeholder: '请选择应用',
      options: appOptions,
      filterable: true
    },
    rules: required()
  },
  {
    field: 'name',
    label: '模板名称',
    colProps: {
      span: 24
    },
    component: 'Input',
    componentProps: {
      placeholder: '请输入模板名称'
    },
    rules: required()
  },
  {
    field: 'content',
    label: 'Prompt 内容',
    colProps: {
      span: 24
    },
    component: 'Input',
    componentProps: {
      type: 'textarea',
      rows: 15,
      placeholder:
        '请输入 Prompt 内容，使用 {{variable}} 格式定义变量，例如：你好 {{name}}，今天是 {{date}}',
      style: {
        fontFamily: 'monospace',
        fontSize: '14px'
      },
      onChange: (value: string) => {
        extractVariables(value || '')
      }
    },
    rules: required()
  },
  {
    field: 'is_system',
    label: '是否系统提示词',
    colProps: {
      span: 24
    },
    component: 'RadioGroup',
    componentProps: {
      options: [
        { label: '是', value: true },
        { label: '否', value: false }
      ]
    },
    value: false
  }
])

watch(
  () => props.currentRow,
  async (currentRow) => {
    // 每次打开对话框时加载应用列表
    await loadApps()

    if (currentRow) {
      if (currentRow.id) {
        try {
          const res = await getPromptApi(currentRow.id)
          if (res.code === 200 && res.data) {
            setValues(res.data)
            extractVariables(res.data.content || '')
            // 初始化测试变量
            if (res.data.variables) {
              res.data.variables.forEach((v: string) => {
                testVariables.value[v] = ''
              })
            }
          }
        } catch (error) {
          console.error('获取提示词模板详情失败:', error)
          setValues(currentRow)
          extractVariables(currentRow.content || '')
        }
      } else {
        setValues(currentRow)
        extractVariables(currentRow.content || '')
      }
    } else {
      setValues({
        is_system: false
      })
      extractedVariables.value = []
      testVariables.value = {}
      testResult.value = null
    }
  },
  {
    immediate: true
  }
)

onMounted(() => {
  loadApps()
})

// 监听 props.currentRow 的变化，提取变量
watch(
  () => props.currentRow,
  (newRow) => {
    if (newRow && newRow.content) {
      extractVariables(newRow.content)
    } else {
      extractedVariables.value = []
      testVariables.value = {}
    }
  },
  { immediate: true }
)

const submit = async () => {
  const elForm = await getElFormExpose()
  const valid = await elForm?.validate().catch(() => {})
  if (!valid) return false

  const formData = await getFormData()
  if (!formData) return false

  return {
    ...formData,
    id: props.currentRow?.id,
    variables: extractedVariables.value.length > 0 ? extractedVariables.value : undefined
  }
}

defineExpose({
  submit
})
</script>

<template>
  <div class="prompt-editor">
    <Form :schema="formSchema" @register="formRegister" class="prompt-form" label-width="120px" />

    <ElDivider />

    <!-- 变量预览和测试区域 -->
    <ElCard shadow="never" class="variable-section">
      <template #header>
        <div style="display: flex; justify-content: space-between; align-items: center">
          <span>变量预览与测试</span>
          <BaseButton type="primary" :loading="testLoading" size="small" @click="handleTest">
            测试渲染
          </BaseButton>
        </div>
      </template>

      <!-- 变量列表 -->
      <div v-if="extractedVariables.length > 0" class="variables-list">
        <div style="margin-bottom: 15px">
          <strong>检测到的变量 ({{ extractedVariables.length }})：</strong>
          <div style="margin-top: 10px">
            <ElTag
              v-for="varName in extractedVariables"
              :key="varName"
              style="margin-right: 8px; margin-bottom: 8px"
            >
              {{ formatVariable(varName) }}
            </ElTag>
          </div>
        </div>

        <ElDivider />

        <!-- 变量值输入 -->
        <div class="variable-inputs">
          <div v-for="varName in extractedVariables" :key="varName" style="margin-bottom: 12px">
            <label style="display: inline-block; width: 120px; font-weight: 500">
              {{ varName }}:
            </label>
            <ElInput
              v-model="testVariables[varName]"
              :placeholder="`请输入 ${varName} 的值`"
              style="width: calc(100% - 130px); display: inline-block"
              clearable
            />
          </div>
        </div>
      </div>
      <div v-else style="color: #909399; text-align: center; padding: 20px">
        未检测到变量。使用 {{ formatVariable('variable') }} 格式定义变量。
      </div>

      <!-- 测试结果 -->
      <div v-if="testResult" style="margin-top: 20px">
        <ElDivider />
        <div>
          <strong>渲染结果：</strong>
          <div
            style="
              margin-top: 10px;
              padding: 15px;
              background-color: #f5f7fa;
              border-radius: 4px;
              white-space: pre-wrap;
              font-family: monospace;
              font-size: 14px;
              line-height: 1.6;
              max-height: 300px;
              overflow-y: auto;
            "
          >
            {{ testResult.rendered_content }}
          </div>
        </div>
        <div v-if="testResult.missing_variables.length > 0" style="margin-top: 15px">
          <strong style="color: #e6a23c">缺失变量：</strong>
          <div style="margin-top: 8px">
            <ElTag
              v-for="varName in testResult.missing_variables"
              :key="varName"
              type="warning"
              style="margin-right: 8px"
            >
              {{ formatVariable(varName) }}
            </ElTag>
          </div>
        </div>
      </div>
    </ElCard>
  </div>
</template>

<style scoped>
.prompt-editor {
  padding: 10px 0;
}

.prompt-form {
  margin-bottom: 20px;
}

.variable-section {
  margin-top: 20px;
}

.variables-list {
  min-height: 100px;
}

.variable-inputs {
  margin-top: 15px;
}
</style>
