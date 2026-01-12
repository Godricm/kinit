<template>
  <Dialog v-model="dialogVisible" :title="dialogTitle" width="600px" @closed="handleClosed">
    <Form ref="formRef" :rules="rules" :schema="formSchema" @register="formRegister" />
    <template #footer>
      <ElButton @click="dialogVisible = false">取消</ElButton>
      <ElButton :loading="loading" type="primary" @click="handleSubmit">确定</ElButton>
    </template>
  </Dialog>
</template>

<script setup lang="tsx">
import { reactive, ref, unref } from 'vue'
import { ElButton, ElMessage } from 'element-plus'
import { Dialog } from '@/components/Dialog'
import { Form, FormSchema } from '@/components/Form'
import { useForm } from '@/hooks/web/useForm'
import { createDatasetApi, updateDatasetApi } from '@/api/rag/dataset'

const emit = defineEmits(['refresh'])

const dialogVisible = ref(false)
const dialogTitle = ref('')
const actionType = ref<'create' | 'edit'>('create')
const loading = ref(false)
const currentRow = ref<any>(null)

// 表单配置
const formSchema = reactive<FormSchema[]>([
  {
    field: 'name',
    label: '知识库名称',
    component: 'Input',
    componentProps: {
      placeholder: '请输入知识库名称',
      maxlength: 255
    },
    colProps: { span: 24 }
  },
  {
    field: 'description',
    label: '知识库描述',
    component: 'Input',
    componentProps: {
      type: 'textarea',
      placeholder: '请输入知识库描述',
      rows: 3
    },
    colProps: { span: 24 }
  },
  {
    field: 'indexing_technique',
    label: '索引技术',
    component: 'Select',
    value: 'high_quality',
    componentProps: {
      placeholder: '请选择索引技术',
      options: [
        { label: '高质量（精确匹配，适合复杂查询）', value: 'high_quality' },
        { label: '经济型（快速匹配，适合简单查询）', value: 'economy' }
      ]
    },
    colProps: { span: 24 }
  },
  {
    field: 'embedding_model',
    label: '嵌入模型',
    component: 'Input',
    componentProps: {
      placeholder: '例如：text-embedding-ada-002'
    },
    colProps: { span: 24 }
  },
  {
    field: 'embedding_model_provider',
    label: '模型提供商',
    component: 'Select',
    componentProps: {
      placeholder: '请选择提供商',
      options: [
        { label: 'OpenAI', value: 'openai' },
        { label: 'Anthropic', value: 'anthropic' },
        { label: '其他', value: 'other' }
      ]
    },
    colProps: { span: 24 }
  },
  {
    field: 'permission',
    label: '权限',
    component: 'Select',
    value: 'only_me',
    componentProps: {
      placeholder: '请选择权限',
      options: [
        { label: '仅自己', value: 'only_me' },
        { label: '团队全部', value: 'all_team' },
        { label: '部分团队', value: 'partial' }
      ]
    },
    colProps: { span: 24 }
  },
  {
    field: 'data_source_type',
    label: '数据源类型',
    component: 'Select',
    value: 'manual',
    componentProps: {
      placeholder: '请选择数据源类型',
      options: [
        { label: '手动上传', value: 'manual' },
        { label: '网站抓取', value: 'website' },
        { label: 'API 导入', value: 'api' }
      ]
    },
    colProps: { span: 24 }
  }
])

// 表单验证规则
const rules = reactive({
  name: [{ required: true, message: '请输入知识库名称', trigger: 'blur' }],
  indexing_technique: [{ required: true, message: '请选择索引技术', trigger: 'change' }],
  permission: [{ required: true, message: '请选择权限', trigger: 'change' }],
  data_source_type: [{ required: true, message: '请选择数据源类型', trigger: 'change' }]
})

const { formRegister, formMethods } = useForm()
const { setValues, getFormData, getElFormExpose } = formMethods

const open = async (type: 'create' | 'edit', row?: any) => {
  actionType.value = type
  dialogTitle.value = type === 'create' ? '新增知识库' : '编辑知识库'
  dialogVisible.value = true
  currentRow.value = row

  if (type === 'edit' && row) {
    await setValues(row)
  }
}

const handleSubmit = async () => {
  const formRef = await getElFormExpose()
  await formRef?.validate(async (valid) => {
    if (valid) {
      loading.value = true
      try {
        const formData = await getFormData()
        // 将空字符串转换为 null，避免 Pydantic 验证失败
        const cleanedData = Object.keys(formData).reduce((acc, key) => {
          const value = formData[key]
          acc[key] = value === '' ? null : value
          return acc
        }, {} as any)

        let res
        if (actionType.value === 'create') {
          res = await createDatasetApi(cleanedData)
        } else {
          res = await updateDatasetApi(currentRow.value.id, cleanedData)
        }

        if (res?.code === 200) {
          ElMessage.success(res?.message || '操作成功')
          dialogVisible.value = false
          emit('refresh')
        } else {
          ElMessage.error(res?.message || '操作失败')
        }
      } catch (error: any) {
        ElMessage.error(error?.response?.data?.message || error?.message || '操作失败')
      } finally {
        loading.value = false
      }
    }
  })
}

const handleClosed = async () => {
  currentRow.value = null
  // 重置表单
  const formRef = await getElFormExpose()
  formRef?.resetFields()
  // 重新设置默认值
  await setValues({
    indexing_technique: 'high_quality',
    permission: 'only_me',
    data_source_type: 'manual'
  })
}

defineExpose({ open })
</script>
