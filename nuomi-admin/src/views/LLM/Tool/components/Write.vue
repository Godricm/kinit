<script setup lang="ts">
/**
 * 工具编辑弹窗
 */
import { ref, reactive, watch, computed } from 'vue'
import { ElMessage } from 'element-plus'
import {
  createToolApi,
  updateToolApi,
  type Tool,
  type ToolCreate,
  type ToolCategory
} from '@/api/llm/tool'

interface Props {
  visible: boolean
  tool: Tool | null
  categories: ToolCategory[]
}

const props = defineProps<Props>()
const emit = defineEmits(['update:visible', 'success'])

// 表单数据
const formData = reactive<ToolCreate>({
  name: '',
  label: '',
  description: '',
  icon: '',
  type: 'custom',
  category: 'general',
  parameters: {
    type: 'object',
    properties: {},
    required: []
  },
  runtime_config: {},
  is_enabled: true
})

// 表单ref
const formRef = ref()

// 参数JSON
const parametersJson = ref('')
const runtimeConfigJson = ref('')

// 是否编辑模式
const isEdit = computed(() => !!props.tool)

// 表单规则
const rules = {
  name: [
    { required: true, message: '请输入工具名称', trigger: 'blur' },
    { pattern: /^[a-z][a-z0-9_]*$/, message: '只能包含小写字母、数字和下划线，且以字母开头', trigger: 'blur' }
  ],
  label: [
    { required: true, message: '请输入显示名称', trigger: 'blur' }
  ],
  description: [
    { required: true, message: '请输入工具描述', trigger: 'blur' }
  ]
}

// 监听弹窗打开
watch(() => props.visible, (val) => {
  if (val) {
    if (props.tool) {
      // 编辑模式
      Object.assign(formData, {
        name: props.tool.name,
        label: props.tool.label,
        description: props.tool.description,
        icon: props.tool.icon || '',
        type: props.tool.type,
        category: props.tool.category,
        parameters: props.tool.parameters,
        runtime_config: props.tool.runtime_config,
        is_enabled: props.tool.is_enabled
      })
      parametersJson.value = JSON.stringify(props.tool.parameters, null, 2)
      runtimeConfigJson.value = JSON.stringify(props.tool.runtime_config, null, 2)
    } else {
      // 新增模式
      Object.assign(formData, {
        name: '',
        label: '',
        description: '',
        icon: '',
        type: 'custom',
        category: 'general',
        parameters: {
          type: 'object',
          properties: {},
          required: []
        },
        runtime_config: {},
        is_enabled: true
      })
      parametersJson.value = JSON.stringify({
        type: 'object',
        properties: {
          input: {
            type: 'string',
            description: '输入参数'
          }
        },
        required: ['input']
      }, null, 2)
      runtimeConfigJson.value = '{}'
    }
  }
})

// 关闭弹窗
const handleClose = () => {
  emit('update:visible', false)
}

// 提交
const handleSubmit = async () => {
  try {
    await formRef.value?.validate()
    
    // 解析 JSON
    try {
      formData.parameters = JSON.parse(parametersJson.value)
    } catch (e) {
      ElMessage.error('参数定义 JSON 格式错误')
      return
    }
    
    try {
      formData.runtime_config = JSON.parse(runtimeConfigJson.value)
    } catch (e) {
      ElMessage.error('运行时配置 JSON 格式错误')
      return
    }
    
    if (isEdit.value && props.tool) {
      await updateToolApi(props.tool.id, formData)
      ElMessage.success('更新成功')
    } else {
      await createToolApi(formData)
      ElMessage.success('创建成功')
    }
    
    emit('success')
  } catch (error) {
    console.error('保存失败:', error)
  }
}
</script>

<template>
  <el-dialog
    :model-value="visible"
    :title="isEdit ? '编辑工具' : '新增工具'"
    width="700px"
    destroy-on-close
    @close="handleClose"
  >
    <el-form
      ref="formRef"
      :model="formData"
      :rules="rules"
      label-width="100px"
    >
      <el-form-item label="工具名称" prop="name">
        <el-input
          v-model="formData.name"
          placeholder="请输入工具名称（英文标识符）"
          :disabled="isEdit"
        />
      </el-form-item>
      
      <el-form-item label="显示名称" prop="label">
        <el-input v-model="formData.label" placeholder="请输入显示名称" />
      </el-form-item>
      
      <el-form-item label="工具描述" prop="description">
        <el-input
          v-model="formData.description"
          type="textarea"
          :rows="3"
          placeholder="请输入工具描述（供 LLM 理解工具用途）"
        />
      </el-form-item>
      
      <el-row :gutter="20">
        <el-col :span="12">
          <el-form-item label="工具分类">
            <el-select v-model="formData.category" style="width: 100%">
              <el-option
                v-for="cat in categories"
                :key="cat.value"
                :label="cat.label"
                :value="cat.value"
              />
            </el-select>
          </el-form-item>
        </el-col>
        <el-col :span="12">
          <el-form-item label="是否启用">
            <el-switch v-model="formData.is_enabled" />
          </el-form-item>
        </el-col>
      </el-row>
      
      <el-form-item label="参数定义">
        <div class="json-editor-hint">
          使用 JSON Schema 格式定义工具参数
        </div>
        <el-input
          v-model="parametersJson"
          type="textarea"
          :rows="8"
          placeholder="JSON Schema 格式的参数定义"
        />
      </el-form-item>
      
      <el-form-item label="运行时配置">
        <div class="json-editor-hint">
          API 端点、超时时间等运行时配置
        </div>
        <el-input
          v-model="runtimeConfigJson"
          type="textarea"
          :rows="4"
          placeholder="运行时配置（JSON 格式）"
        />
      </el-form-item>
    </el-form>
    
    <template #footer>
      <el-button @click="handleClose">取消</el-button>
      <el-button type="primary" @click="handleSubmit">
        {{ isEdit ? '更新' : '创建' }}
      </el-button>
    </template>
  </el-dialog>
</template>

<style scoped lang="scss">
.json-editor-hint {
  font-size: 12px;
  color: var(--el-text-color-secondary);
  margin-bottom: 8px;
}
</style>

