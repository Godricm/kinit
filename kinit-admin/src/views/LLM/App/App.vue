<script setup lang="tsx">
import { reactive, ref, unref } from 'vue'
import {
  getAppListApi,
  addAppApi,
  delAppApi,
  putAppApi,
  getAppApi,
  publishAppApi,
  archiveAppApi
} from '@/api/llm/app'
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
  name: 'LLMApp'
})

const { t } = useI18n()

const { tableRegister, tableState, tableMethods } = useTable({
  fetchDataApi: async () => {
    const { pageSize, currentPage } = tableState
    const res = await getAppListApi({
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
    const res = await delAppApi({ ids: value })
    return res.code === 200
  }
})

const { dataList, loading, total, pageSize, currentPage } = tableState
const { getList, delList, getSelections } = tableMethods

const searchSchema = reactive<FormSchema[]>([
  {
    field: 'name',
    label: '应用名称',
    component: 'Input',
    componentProps: {
      placeholder: '请输入应用名称'
    }
  },
  {
    field: 'mode',
    label: '应用模式',
    component: 'Select',
    componentProps: {
      placeholder: '请选择应用模式',
      options: [
        { label: '对话', value: 'chat' },
        { label: '补全', value: 'completion' },
        { label: '智能体', value: 'agent' },
        { label: '工作流', value: 'workflow' }
      ]
    }
  },
  {
    field: 'status',
    label: '应用状态',
    component: 'Select',
    componentProps: {
      placeholder: '请选择状态',
      options: [
        { label: '草稿', value: 'draft' },
        { label: '已发布', value: 'published' },
        { label: '已归档', value: 'archived' }
      ]
    }
  },
  {
    field: 'is_public',
    label: '是否公开',
    component: 'Select',
    componentProps: {
      placeholder: '请选择',
      options: [
        { label: '公开', value: true },
        { label: '私有', value: false }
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
    label: '应用名称',
    show: true
  },
  {
    field: 'mode',
    label: '模式',
    width: '120px',
    show: true,
    formatter: (row: any) => {
      const modeMap: Record<string, string> = {
        chat: '对话',
        completion: '补全',
        agent: '智能体',
        workflow: '工作流'
      }
      return modeMap[row.mode] || row.mode
    }
  },
  {
    field: 'status',
    label: '状态',
    width: '100px',
    show: true,
    formatter: (row: any) => {
      const statusMap: Record<string, { label: string; type: string }> = {
        draft: { label: '草稿', type: 'info' },
        published: { label: '已发布', type: 'success' },
        archived: { label: '已归档', type: 'warning' }
      }
      const status = statusMap[row.status] || { label: row.status, type: 'info' }
      return <ElTag type={status.type}>{status.label}</ElTag>
    }
  },
  {
    field: 'is_public',
    label: '公开',
    width: '80px',
    show: true,
    formatter: (row: any) => {
      return (
        <ElTag type={row.is_public ? 'success' : 'info'}>{row.is_public ? '公开' : '私有'}</ElTag>
      )
    }
  },
  {
    field: 'description',
    label: '描述',
    show: true,
    formatter: (row: any) => {
      return row.description || '-'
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
    width: '280px',
    label: '操作',
    show: true,
    slots: {
      default: (data: any) => {
        return (
          <>
            <BaseButton type="primary" link onClick={() => handleEdit(data.row)}>
              编辑
            </BaseButton>
            {data.row.status === 'draft' && (
              <BaseButton type="success" link onClick={() => handlePublish(data.row)}>
                发布
              </BaseButton>
            )}
            {data.row.status === 'published' && (
              <BaseButton type="warning" link onClick={() => handleArchive(data.row)}>
                归档
              </BaseButton>
            )}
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
  dialogTitle.value = '新增应用'
  actionType.value = 'add'
  currentRow.value = undefined
  dialogVisible.value = true
}

const handleEdit = (row: any) => {
  dialogTitle.value = '编辑应用'
  actionType.value = 'edit'
  currentRow.value = { ...row }
  dialogVisible.value = true
}

const handleDelete = async (row: any) => {
  try {
    await ElMessageBox.confirm('确定要删除该应用吗？', '提示', {
      confirmButtonText: '确定',
      cancelButtonText: '取消',
      type: 'warning'
    })
    await delList([row.id])
    getList()
  } catch (error: any) {
    // 用户取消删除
    if (error !== 'cancel') {
      console.error('删除失败:', error)
    }
  }
}

const handlePublish = async (row: any) => {
  try {
    await ElMessageBox.confirm('确定要发布该应用吗？', '提示', {
      confirmButtonText: '确定',
      cancelButtonText: '取消',
      type: 'info'
    })
    const res = await publishAppApi(row.id)
    if (res.code === 200) {
      ElMessage.success('发布成功')
      getList()
    } else {
      ElMessage.error(res.msg || '发布失败')
    }
  } catch (error: any) {
    if (error !== 'cancel') {
      ElMessage.error(error.message || '发布失败')
    }
  }
}

const handleArchive = async (row: any) => {
  try {
    await ElMessageBox.confirm('确定要归档该应用吗？归档后应用将不可用。', '提示', {
      confirmButtonText: '确定',
      cancelButtonText: '取消',
      type: 'warning'
    })
    const res = await archiveAppApi(row.id)
    if (res.code === 200) {
      ElMessage.success('归档成功')
      getList()
    } else {
      ElMessage.error(res.msg || '归档失败')
    }
  } catch (error: any) {
    if (error !== 'cancel') {
      ElMessage.error(error.message || '归档失败')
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
        res = await addAppApi(formData)
      } else if (actionType.value === 'edit') {
        res = await putAppApi(formData)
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
            <BaseButton type="primary" @click="addAction">新增应用</BaseButton>
            <BaseButton
              type="danger"
              @click="
                async () => {
                  await delList(getSelections())
                  getList()
                }
              "
            >
              批量删除
            </BaseButton>
          </ElCol>
        </ElRow>
      </template>
    </Table>
  </ContentWrap>

  <Dialog v-model="dialogVisible" :title="dialogTitle" width="800px">
    <Write ref="writeRef" :current-row="currentRow" />

    <template #footer>
      <BaseButton type="primary" :loading="saveLoading" @click="save">
        {{ t('exampleDemo.save') }}
      </BaseButton>
      <BaseButton @click="dialogVisible = false">{{ t('dialogDemo.close') }}</BaseButton>
    </template>
  </Dialog>
</template>
