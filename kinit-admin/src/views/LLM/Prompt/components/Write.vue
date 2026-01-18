<script setup lang="ts">
import { PropType, watch, ref, computed } from 'vue'
import {
  ElForm,
  ElFormItem,
  ElInput,
  ElRadioGroup,
  ElRadioButton,
  ElIcon,
  ElTag,
  ElDivider,
  ElMessage
} from 'element-plus'
import {
  ChatLineSquare,
  Edit,
  Setting,
  User,
  Document,
  View,
  Check,
  Warning
} from '@element-plus/icons-vue'
import { getPromptApi, testPromptApi } from '@/api/llm/prompt'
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
  content: '',
  is_system: false
})

const formRef = ref()

// 表单规则
const rules = {
  name: [{ required: true, message: '请输入模板名称', trigger: 'blur' }],
  content: [{ required: true, message: '请输入 Prompt 内容', trigger: 'blur' }]
}

// 变量相关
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

// 提取变量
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

    if (!testVariables.value) {
      testVariables.value = {}
    }

    variables.forEach((v) => {
      if (!(v in testVariables.value)) {
        testVariables.value[v] = ''
      }
    })

    Object.keys(testVariables.value).forEach((v) => {
      if (!variables.includes(v)) {
        delete testVariables.value[v]
      }
    })
  } catch (error) {
    console.error('extractVariables error:', error)
  }
}

// 内容变化时提取变量
const handleContentChange = (value: string) => {
  extractVariables(value || '')
}

// 测试 Prompt
const handleTest = async () => {
  if (!formData.value.content) {
    ElMessage.warning('请先输入 Prompt 内容')
    return
  }

  testLoading.value = true
  try {
    const res = await testPromptApi({
      content: formData.value.content,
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

// 监听 currentRow 变化
watch(
  () => props.currentRow,
  async (currentRow) => {
    if (currentRow) {
      if (currentRow.id) {
        try {
          const res = await getPromptApi(currentRow.id)
          if (res.code === 200 && res.data) {
            formData.value = {
              id: res.data.id,
              name: res.data.name || '',
              content: res.data.content || '',
              is_system: res.data.is_system || false
            }
            extractVariables(res.data.content || '')
            if (res.data.variables) {
              res.data.variables.forEach((v: string) => {
                testVariables.value[v] = ''
              })
            }
          }
        } catch (error) {
          console.error('获取提示词模板详情失败:', error)
        }
      } else {
        formData.value = { ...formData.value, ...currentRow }
        extractVariables(currentRow.content || '')
      }
    } else {
      formData.value = {
        id: undefined,
        name: '',
        content: '',
        is_system: false
      }
      extractedVariables.value = []
      testVariables.value = {}
      testResult.value = null
    }
  },
  { immediate: true }
)

// 提交
const submit = async () => {
  const valid = await formRef.value?.validate().catch(() => false)
  if (!valid) return false

  const submitData: any = {
    name: formData.value.name,
    content: formData.value.content,
    is_system: formData.value.is_system
  }

  if (formData.value.id) {
    submitData.id = formData.value.id
  }

  if (extractedVariables.value.length > 0) {
    submitData.variables = extractedVariables.value
  }

  return submitData
}

defineExpose({ submit })
</script>

<template>
  <div class="prompt-write">
    <el-form
      ref="formRef"
      :model="formData"
      :rules="rules"
      label-position="top"
      class="prompt-form"
    >
      <!-- 基本信息区域 -->
      <div class="form-section">
        <div class="section-header">
          <div class="section-icon">
            <el-icon><ChatLineSquare /></el-icon>
          </div>
          <div class="section-title">
            <h4>基本信息</h4>
            <p>设置提示词模板的名称和类型</p>
          </div>
        </div>
        <div class="section-content">
          <el-form-item label="模板名称" prop="name">
            <el-input
              v-model="formData.name"
              placeholder="请输入模板名称"
              maxlength="100"
              show-word-limit
              clearable
            >
              <template #prefix>
                <el-icon><Document /></el-icon>
              </template>
            </el-input>
          </el-form-item>

          <el-form-item label="提示词类型">
            <div class="type-selector">
              <div
                class="type-card"
                :class="{ active: formData.is_system }"
                @click="formData.is_system = true"
              >
                <div class="type-icon system">
                  <el-icon><Setting /></el-icon>
                </div>
                <div class="type-info">
                  <span class="type-name">系统提示词</span>
                  <span class="type-desc">定义 AI 的角色和行为</span>
                </div>
                <el-icon v-if="formData.is_system" class="check-icon"><Check /></el-icon>
              </div>
              <div
                class="type-card"
                :class="{ active: !formData.is_system }"
                @click="formData.is_system = false"
              >
                <div class="type-icon user">
                  <el-icon><User /></el-icon>
                </div>
                <div class="type-info">
                  <span class="type-name">用户提示词</span>
                  <span class="type-desc">用户输入的消息模板</span>
                </div>
                <el-icon v-if="!formData.is_system" class="check-icon"><Check /></el-icon>
              </div>
            </div>
          </el-form-item>
        </div>
      </div>

      <!-- Prompt 内容区域 -->
      <div class="form-section">
        <div class="section-header">
          <div class="section-icon content-icon">
            <el-icon><Edit /></el-icon>
          </div>
          <div class="section-title">
            <h4>Prompt 内容</h4>
            <p>使用 {{ formatVariable('variable') }} 格式定义变量</p>
          </div>
        </div>
        <div class="section-content">
          <el-form-item prop="content">
            <el-input
              v-model="formData.content"
              type="textarea"
              :rows="12"
              placeholder="请输入 Prompt 内容，例如：你好 {{name}}，今天是 {{date}}"
              @input="handleContentChange"
              class="prompt-textarea"
            />
          </el-form-item>
        </div>
      </div>

      <!-- 变量预览区域 -->
      <div class="form-section">
        <div class="section-header">
          <div class="section-icon variable-icon">
            <el-icon><View /></el-icon>
          </div>
          <div class="section-title">
            <h4>变量预览与测试</h4>
            <p>检测到的变量将在此处显示</p>
          </div>
          <BaseButton type="primary" :loading="testLoading" size="small" @click="handleTest">
            <el-icon><View /></el-icon>
            测试渲染
          </BaseButton>
        </div>
        <div class="section-content">
          <div v-if="extractedVariables.length > 0" class="variables-panel">
            <!-- 变量标签 -->
            <div class="variables-tags">
              <span class="label">检测到的变量 ({{ extractedVariables.length }})：</span>
              <div class="tags-wrapper">
                <el-tag
                  v-for="varName in extractedVariables"
                  :key="varName"
                  type="primary"
                  effect="light"
                >
                  {{ formatVariable(varName) }}
                </el-tag>
              </div>
            </div>

            <el-divider />

            <!-- 变量输入 -->
            <div class="variables-inputs">
              <div v-for="varName in extractedVariables" :key="varName" class="variable-input-row">
                <label class="variable-label">{{ varName }}:</label>
                <el-input
                  v-model="testVariables[varName]"
                  :placeholder="`请输入 ${varName} 的值`"
                  size="default"
                  clearable
                />
              </div>
            </div>
          </div>
          <div v-else class="no-variables">
            <el-icon><Warning /></el-icon>
            <span>未检测到变量。使用 {{ formatVariable('variable') }} 格式定义变量。</span>
          </div>

          <!-- 测试结果 -->
          <div v-if="testResult" class="test-result">
            <el-divider />
            <div class="result-header">
              <el-icon><Check /></el-icon>
              <span>渲染结果</span>
            </div>
            <div class="result-content">
              {{ testResult.rendered_content }}
            </div>
            <div v-if="testResult.missing_variables.length > 0" class="missing-vars">
              <span class="missing-label">缺失变量：</span>
              <el-tag v-for="varName in testResult.missing_variables" :key="varName" type="warning">
                {{ formatVariable(varName) }}
              </el-tag>
            </div>
          </div>
        </div>
      </div>
    </el-form>
  </div>
</template>

<style scoped lang="scss">
.prompt-write {
  padding: 10px 0;
}

.prompt-form {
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
        background: linear-gradient(135deg, #ec4899 0%, #be185d 100%);
        display: flex;
        align-items: center;
        justify-content: center;
        flex-shrink: 0;

        .el-icon {
          font-size: 22px;
          color: #ffffff;
        }

        &.content-icon {
          background: linear-gradient(135deg, #6366f1 0%, #4f46e5 100%);
        }

        &.variable-icon {
          background: linear-gradient(135deg, #14b8a6 0%, #0d9488 100%);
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

      .prompt-textarea {
        :deep(.el-textarea__inner) {
          border-radius: 8px;
          font-family: 'Monaco', 'Menlo', 'Ubuntu Mono', monospace;
          font-size: 14px;
          line-height: 1.6;
        }
      }
    }
  }

  .type-selector {
    display: grid;
    grid-template-columns: 1fr 1fr;
    gap: 16px;

    .type-card {
      display: flex;
      align-items: center;
      gap: 12px;
      padding: 16px;
      border: 2px solid #e5e7eb;
      border-radius: 12px;
      cursor: pointer;
      transition: all 0.3s ease;
      position: relative;

      &:hover {
        border-color: #d1d5db;
        background: #f9fafb;
      }

      &.active {
        border-color: #ec4899;
        background: linear-gradient(135deg, #fdf2f8 0%, #fce7f3 100%);

        .type-name {
          color: #ec4899;
        }
      }

      .type-icon {
        width: 40px;
        height: 40px;
        border-radius: 10px;
        display: flex;
        align-items: center;
        justify-content: center;
        flex-shrink: 0;

        .el-icon {
          font-size: 20px;
          color: #ffffff;
        }

        &.system {
          background: linear-gradient(135deg, #f59e0b 0%, #d97706 100%);
        }

        &.user {
          background: linear-gradient(135deg, #3b82f6 0%, #2563eb 100%);
        }
      }

      .type-info {
        flex: 1;

        .type-name {
          display: block;
          font-size: 14px;
          font-weight: 600;
          color: #374151;
          margin-bottom: 2px;
        }

        .type-desc {
          display: block;
          font-size: 12px;
          color: #6b7280;
        }
      }

      .check-icon {
        position: absolute;
        top: 12px;
        right: 12px;
        color: #ec4899;
        font-size: 18px;
      }
    }
  }

  .variables-panel {
    .variables-tags {
      .label {
        display: block;
        font-size: 14px;
        font-weight: 500;
        color: #374151;
        margin-bottom: 12px;
      }

      .tags-wrapper {
        display: flex;
        flex-wrap: wrap;
        gap: 8px;
      }
    }

    .variables-inputs {
      .variable-input-row {
        display: flex;
        align-items: center;
        gap: 12px;
        margin-bottom: 12px;

        &:last-child {
          margin-bottom: 0;
        }

        .variable-label {
          width: 120px;
          font-size: 14px;
          font-weight: 500;
          color: #374151;
          flex-shrink: 0;
        }

        .el-input {
          flex: 1;
        }
      }
    }
  }

  .no-variables {
    display: flex;
    align-items: center;
    justify-content: center;
    gap: 8px;
    padding: 32px;
    color: #9ca3af;
    font-size: 14px;

    .el-icon {
      font-size: 18px;
    }
  }

  .test-result {
    .result-header {
      display: flex;
      align-items: center;
      gap: 8px;
      font-size: 14px;
      font-weight: 600;
      color: #10b981;
      margin-bottom: 12px;
    }

    .result-content {
      padding: 16px;
      background: #f0fdf4;
      border: 1px solid #bbf7d0;
      border-radius: 8px;
      font-family: 'Monaco', 'Menlo', 'Ubuntu Mono', monospace;
      font-size: 14px;
      line-height: 1.6;
      white-space: pre-wrap;
      max-height: 200px;
      overflow-y: auto;
    }

    .missing-vars {
      display: flex;
      align-items: center;
      gap: 8px;
      margin-top: 12px;
      flex-wrap: wrap;

      .missing-label {
        font-size: 13px;
        font-weight: 500;
        color: #f59e0b;
      }
    }
  }
}
</style>
