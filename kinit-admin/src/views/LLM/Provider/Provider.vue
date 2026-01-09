<script setup lang="tsx">
import { reactive, ref, unref } from 'vue'
import {
  getProviderListApi,
  addProviderApi,
  delProviderApi,
  putProviderApi,
  getProviderApi,
  testProviderConnectionApi
} from '@/api/llm/provider'
import { useTable } from '@/hooks/web/useTable'
import { useI18n } from '@/hooks/web/useI18n'
import { Table, TableColumn } from '@/components/Table'
import { ElSwitch, ElRow, ElCol, ElMessage, ElMessageBox, ElTag } from 'element-plus'
import { Search } from '@/components/Search'
import { FormSchema } from '@/components/Form'
import { ContentWrap } from '@/components/ContentWrap'
import Write from './components/Write.vue'
import { Dialog } from '@/components/Dialog'
import { BaseButton } from '@/components/Button'

defineOptions({
  name: 'LLMProvider'
})

const { t } = useI18n()

const { tableRegister, tableState, tableMethods } = useTable({
  fetchDataApi: async () => {
    const { pageSize, currentPage } = tableState
    const res = await getProviderListApi({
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
    try {
      // value 可能是数组或单个值
      const ids = Array.isArray(value) ? value : [value]
      const res = await delProviderApi({ ids: ids as number[] })
      if (res && res.code === 200) {
        return true
      } else {
        ElMessage.error(res?.message || '删除失败')
        return false
      }
    } catch (error: any) {
      console.error('删除失败:', error)
      ElMessage.error(error?.message || '删除失败')
      return false
    }
  }
})

const { dataList, loading, total, pageSize, currentPage } = tableState
const { getList, delList, getSelections } = tableMethods

const searchSchema = reactive<FormSchema[]>([
  {
    field: 'name',
    label: '提供商名称',
    component: 'Input',
    componentProps: {
      placeholder: '请输入提供商名称'
    }
  },
  {
    field: 'type',
    label: '提供商类型',
    component: 'Select',
    componentProps: {
      placeholder: '请选择提供商类型',
      options: [
        { label: 'OpenAI', value: 'openai' },
        { label: 'Anthropic', value: 'anthropic' },
        { label: '自定义', value: 'custom' }
      ]
    }
  },
  {
    field: 'is_valid',
    label: '是否有效',
    component: 'Select',
    componentProps: {
      placeholder: '请选择状态',
      options: [
        { label: '有效', value: true },
        { label: '无效', value: false }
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
    label: '提供商名称',
    show: true
  },
  {
    field: 'type',
    label: '类型',
    width: '120px',
    show: true,
    formatter: (row: any) => {
      const typeMap: Record<string, string> = {
        openai: 'OpenAI',
        anthropic: 'Anthropic',
        custom: '自定义'
      }
      return typeMap[row.type] || row.type
    }
  },
  {
    field: 'is_valid',
    label: '状态',
    width: '100px',
    show: true,
    formatter: (row: any) => {
      return (
        <ElTag type={row.is_valid ? 'success' : 'danger'}>{row.is_valid ? '有效' : '无效'}</ElTag>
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
    width: '200px',
    label: '操作',
    show: true,
    slots: {
      default: (data: any) => {
        return (
          <>
            <BaseButton type="primary" link onClick={() => handleEdit(data.row)}>
              编辑
            </BaseButton>
            <BaseButton type="primary" link onClick={() => handleTest(data.row)}>
              测试连接
            </BaseButton>
            <BaseButton
              type="danger"
              link
              loading={delLoading.value}
              onClick={() => handleDelete(data.row)}
            >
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
  dialogTitle.value = '新增提供商'
  actionType.value = 'add'
  currentRow.value = undefined
  dialogVisible.value = true
}

const handleEdit = (row: any) => {
  dialogTitle.value = '编辑提供商'
  actionType.value = 'edit'
  currentRow.value = { ...row }
  dialogVisible.value = true
}

const delLoading = ref(false)

const delData = async (row?: any) => {
  delLoading.value = true
  if (row) {
    await delList(true, [row.id]).finally(() => {
      delLoading.value = false
    })
  } else {
    await delList(true).finally(() => {
      delLoading.value = false
    })
  }
}

const handleDelete = async (row: any) => {
  await delData(row)
}

const handleTest = async (row: any) => {
  try {
    const res = await testProviderConnectionApi(row.id)
    if (res.code === 200) {
      const success = res.data?.success
      if (success) {
        ElMessage.success('连接测试成功')
        getList() // 刷新列表，更新状态
      } else {
        ElMessage.warning(res.data?.message || '连接测试失败')
      }
    } else {
      ElMessage.error(res.msg || '测试失败')
    }
  } catch (error: any) {
    ElMessage.error(error.message || '测试失败')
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
        res = await addProviderApi(formData)
      } else if (actionType.value === 'edit') {
        res = await putProviderApi(formData)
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
            <BaseButton type="primary" @click="addAction">新增提供商</BaseButton>
            <BaseButton type="danger" @click="delData(null)">批量删除</BaseButton>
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
