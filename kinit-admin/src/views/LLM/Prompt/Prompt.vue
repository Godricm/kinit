<script setup lang="tsx">
import { reactive, ref, unref } from 'vue'
import {
  getPromptListApi,
  addPromptApi,
  delPromptApi,
  putPromptApi,
  getPromptApi
} from '@/api/llm/prompt'
import { getAppListApi } from '@/api/llm/app'
import { useTable } from '@/hooks/web/useTable'
import { useI18n } from '@/hooks/web/useI18n'
import { Table, TableColumn } from '@/components/Table'
import { ElRow, ElCol, ElMessage, ElMessageBox, ElTag } from 'element-plus'
import { Search } from '@/components/Search'
import { FormSchema } from '@/components/Form'
import { ContentWrap } from '@/components/ContentWrap'
import Write from './components/Write.vue'
import { Dialog } from '@/components/Dialog'
import { BaseButton } from '@/components/Button'

defineOptions({
  name: 'LLMPrompt'
})

const { t } = useI18n()

const { tableRegister, tableState, tableMethods } = useTable({
  fetchDataApi: async () => {
    const { pageSize, currentPage } = tableState
    const res = await getPromptListApi({
      page: unref(currentPage),
      limit: unref(pageSize),
      ...unref(searchParams)
    })
    return {
      list: res.data || [],
      total: res.count || 0
    }
  },
  fetchDelApi: async (value) => {
    const res = await delPromptApi({ ids: value })
    return res.code === 200
  }
})

const { dataList, loading, total, pageSize, currentPage } = tableState
const { getList, delList, getSelections } = tableMethods

// 加载应用列表
const appOptions = ref<Array<{ label: string; value: number }>>([])
const loadApps = async () => {
  try {
    const res = await getAppListApi({ page: 1, limit: 100 })
    if (res.code === 200 && res.data) {
      appOptions.value = res.data.map((app: any) => ({
        label: app.name,
        value: app.id
      }))
    }
  } catch (error) {
    console.error('加载应用列表失败:', error)
  }
}
loadApps()

const searchSchema = reactive<FormSchema[]>([
  {
    field: 'app_id',
    label: '应用',
    component: 'Select',
    componentProps: {
      placeholder: '请选择应用',
      options: appOptions,
      filterable: true
    }
  },
  {
    field: 'name',
    label: '模板名称',
    component: 'Input',
    componentProps: {
      placeholder: '请输入模板名称'
    }
  },
  {
    field: 'is_system',
    label: '是否系统提示词',
    component: 'Select',
    componentProps: {
      placeholder: '请选择',
      options: [
        { label: '是', value: true },
        { label: '否', value: false }
      ]
    }
  }
])

const searchParams = ref({})

const setSearchParams = (params: any) => {
  searchParams.value = params
  getList()
}

const tableColumns = reactive<TableColumn[]>([
  {
    field: 'selection',
    type: 'selection',
    show: true
  },
  {
    field: 'id',
    label: 'ID',
    width: '80px',
    show: false
  },
  {
    field: 'name',
    label: '模板名称',
    width: '200px',
    show: true
  },
  {
    field: 'app_id',
    label: '应用',
    width: '150px',
    show: true,
    formatter: (row: any) => {
      const app = appOptions.value.find((a) => a.value === row.app_id)
      return app?.label || row.app_id
    }
  },
  {
    field: 'is_system',
    label: '类型',
    width: '100px',
    show: true,
    formatter: (row: any) => {
      return (
        <ElTag type={row.is_system ? 'warning' : 'primary'}>
          {row.is_system ? '系统提示词' : '用户提示词'}
        </ElTag>
      )
    }
  },
  {
    field: 'variables',
    label: '变量',
    width: '200px',
    show: true,
    formatter: (row: any) => {
      if (!row.variables || row.variables.length === 0) {
        return <span style="color: #909399">无变量</span>
      }
      return (
        <div>
          {row.variables.slice(0, 3).map((v: string) => (
            <ElTag size="small" style="margin-right: 5px">
              {`{{${v}}}`}
            </ElTag>
          ))}
          {row.variables.length > 3 && (
            <ElTag size="small" type="info">
              +{row.variables.length - 3}
            </ElTag>
          )}
        </div>
      )
    }
  },
  {
    field: 'content',
    label: '内容预览',
    show: true,
    formatter: (row: any) => {
      const preview = row.content?.substring(0, 100) || ''
      return preview + (row.content?.length > 100 ? '...' : '')
    }
  },
  {
    field: 'create_datetime',
    label: '创建时间',
    width: '180px',
    show: true
  },
  {
    field: 'action',
    width: '150px',
    label: '操作',
    show: true,
    slots: {
      default: (data: any) => {
        return (
          <>
            <BaseButton type="primary" link onClick={() => handleEdit(data.row)}>
              编辑
            </BaseButton>
            <BaseButton type="danger" link onClick={() => handleDelete(data.row)}>
              删除
            </BaseButton>
          </>
        )
      }
    }
  }
])

const dialogVisible = ref(false)
const dialogTitle = ref('')
const actionType = ref('')
const currentRow = ref()
const writeRef = ref()
const saveLoading = ref(false)

const addAction = () => {
  dialogTitle.value = '新增提示词模板'
  actionType.value = 'add'
  currentRow.value = undefined
  dialogVisible.value = true
}

const handleEdit = (row: any) => {
  dialogTitle.value = '编辑提示词模板'
  actionType.value = 'edit'
  currentRow.value = { ...row }
  dialogVisible.value = true
}

const handleDelete = async (row: any) => {
  try {
    await ElMessageBox.confirm('确定要删除该提示词模板吗？', '提示', {
      confirmButtonText: '确定',
      cancelButtonText: '取消',
      type: 'warning'
    })
    // 确保 id 是整数类型
    await delList(false, [Number(row.id)], false)
    ElMessage.success('删除成功')
    getList()
  } catch (error: any) {
    // 用户取消删除
    if (error !== 'cancel') {
      console.error('删除失败:', error)
      ElMessage.error('删除失败')
    }
  }
}

const save = async () => {
  const write = unref(writeRef)
  const formData = await write?.submit()
  if (formData) {
    saveLoading.value = true
    try {
      let res
      if (actionType.value === 'add') {
        res = await addPromptApi(formData)
      } else if (actionType.value === 'edit') {
        res = await putPromptApi(formData)
      }
      if (res && res.code === 200) {
        dialogVisible.value = false
        getList()
      }
    } finally {
      saveLoading.value = false
    }
  }
}
</script>

<template>
  <ContentWrap>
    <Search :schema="searchSchema" @reset="setSearchParams" @search="setSearchParams" />
    <Table
      v-model:current-page="currentPage"
      v-model:page-size="pageSize"
      showAction
      :columns="tableColumns"
      :data="dataList"
      :loading="loading"
      :pagination="{
        total
      }"
      @register="tableRegister"
      @refresh="getList"
    >
      <template #toolbar>
        <ElRow :gutter="10">
          <ElCol :span="1.5">
            <BaseButton type="primary" @click="addAction">新增提示词模板</BaseButton>
            <BaseButton type="danger" @click="delList(true)"> 批量删除 </BaseButton>
          </ElCol>
        </ElRow>
      </template>
    </Table>
  </ContentWrap>

  <Dialog v-model="dialogVisible" :title="dialogTitle" width="1000px" :height="700">
    <Write ref="writeRef" :current-row="currentRow" />

    <template #footer>
      <BaseButton type="primary" :loading="saveLoading" @click="save">
        {{ t('exampleDemo.save') }}
      </BaseButton>
      <BaseButton @click="dialogVisible = false">{{ t('dialogDemo.close') }}</BaseButton>
    </template>
  </Dialog>
</template>
