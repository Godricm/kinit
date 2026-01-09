<template>
  <ContentWrap>
    <Search :schema="searchSchema" @search="handleSearch" @reset="handleReset" />
    <div class="mb-10px">
      <ElButton type="primary" @click="handleAdd">新增知识库</ElButton>
      <ElButton :disabled="!selections.length" type="danger" @click="handleBatchDelete"
        >批量删除</ElButton
      >
    </div>
    <Table
      v-model:current-page="currentPage"
      v-model:page-size="pageSize"
      :columns="columns"
      :data="dataList"
      :loading="loading"
      :pagination="{ total }"
      @selection-change="handleSelectionChange"
      @register="tableRegister"
    />
    <Write ref="writeRef" @refresh="getList" />
    <Documents ref="documentsRef" />
  </ContentWrap>
</template>

<script setup lang="tsx">
import { reactive, ref, unref } from 'vue'
import { ElButton, ElMessage, ElMessageBox, ElTag } from 'element-plus'
import { ContentWrap } from '@/components/ContentWrap'
import { Search } from '@/components/Search'
import { Table, TableColumn } from '@/components/Table'
import { useTable } from '@/hooks/web/useTable'
import { getDatasetListApi, delDatasetApi } from '@/api/rag/dataset'
import Write from './components/Write.vue'
import Documents from './components/Documents.vue'

const writeRef = ref()
const documentsRef = ref()

// 搜索配置
const searchSchema = reactive([
  {
    field: 'name',
    label: '知识库名称',
    component: 'Input',
    componentProps: {
      placeholder: '请输入知识库名称'
    }
  },
  {
    field: 'indexing_technique',
    label: '索引技术',
    component: 'Select',
    componentProps: {
      options: [
        { label: '高质量', value: 'high_quality' },
        { label: '经济型', value: 'economy' }
      ]
    }
  },
  {
    field: 'permission',
    label: '权限',
    component: 'Select',
    componentProps: {
      options: [
        { label: '仅自己', value: 'only_me' },
        { label: '团队全部', value: 'all_team' },
        { label: '部分团队', value: 'partial' }
      ]
    }
  }
])

// 表格列配置
const columns: TableColumn[] = [
  { field: 'selection', type: 'selection', width: 50 },
  { field: 'id', label: 'ID', width: 80 },
  { field: 'name', label: '知识库名称', minWidth: 180 },
  {
    field: 'description',
    label: '描述',
    minWidth: 200,
    formatter: (row) => row.description || '-'
  },
  {
    field: 'indexing_technique',
    label: '索引技术',
    width: 120,
    formatter: (row) => {
      const map = { high_quality: '高质量', economy: '经济型' }
      return map[row.indexing_technique] || row.indexing_technique || '-'
    }
  },
  {
    field: 'embedding_model',
    label: '嵌入模型',
    width: 150,
    formatter: (row) => row.embedding_model || '-'
  },
  {
    field: 'document_count',
    label: '文档数',
    width: 100,
    align: 'center'
  },
  {
    field: 'word_count',
    label: '总字数',
    width: 120,
    align: 'center',
    formatter: (row) => (row.word_count || 0).toLocaleString()
  },
  {
    field: 'permission',
    label: '权限',
    width: 100,
    formatter: (row) => {
      const typeMap = {
        only_me: 'info',
        all_team: 'success',
        partial: 'warning'
      }
      const labelMap = {
        only_me: '仅自己',
        all_team: '团队全部',
        partial: '部分团队'
      }
      return <ElTag type={typeMap[row.permission]}>{labelMap[row.permission]}</ElTag>
    }
  },
  {
    field: 'create_datetime',
    label: '创建时间',
    width: 180
  },
  {
    field: 'action',
    label: '操作',
    width: 250,
    fixed: 'right',
    formatter: (row) => {
      return (
        <>
          <ElButton type="primary" link size="small" onClick={() => handleViewDocuments(row)}>
            查看文档
          </ElButton>
          <ElButton type="primary" link size="small" onClick={() => handleEdit(row)}>
            编辑
          </ElButton>
          <ElButton type="danger" link size="small" onClick={() => handleDelete(row)}>
            删除
          </ElButton>
        </>
      )
    }
  }
]

// 表格相关
const { tableRegister, tableState, tableMethods } = useTable({
  fetchDataApi: async () => {
    const { currentPage, pageSize } = tableState
    const params = {
      page: unref(currentPage),
      limit: unref(pageSize),
      ...unref(searchParams)
    }
    const res = await getDatasetListApi(params)
    return {
      list: res?.data || [],
      total: res?.count || 0
    }
  },
  fetchDelApi: async (ids: number[]) => {
    try {
      const res = await delDatasetApi(ids)
      if (res?.code === 200) {
        ElMessage.success(res?.message || '删除成功')
        return true
      } else {
        ElMessage.error(res?.message || '删除失败')
        return false
      }
    } catch (error) {
      ElMessage.error('删除失败')
      return false
    }
  }
})

const { dataList, loading, currentPage, pageSize, total } = tableState
const { getList, delList } = tableMethods

// 搜索参数
const searchParams = ref({})

const handleSearch = (params: any) => {
  searchParams.value = params
  currentPage.value = 1
  getList()
}

const handleReset = () => {
  searchParams.value = {}
  currentPage.value = 1
  getList()
}

// 选择
const selections = ref<any[]>([])

const handleSelectionChange = (selection: any[]) => {
  selections.value = selection
}

// 新增
const handleAdd = () => {
  writeRef.value.open('create')
}

// 编辑
const handleEdit = (row: any) => {
  writeRef.value.open('edit', row)
}

// 删除
const handleDelete = async (row: any) => {
  try {
    await ElMessageBox.confirm('确定要删除此知识库吗？此操作将删除所有关联文档！', '提示', {
      type: 'warning'
    })
    await delList([Number(row.id)])
  } catch (error) {
    // 用户取消删除
  }
}

// 批量删除
const handleBatchDelete = async () => {
  if (!selections.value.length) {
    ElMessage.warning('请选择需要删除的数据')
    return
  }
  try {
    await ElMessageBox.confirm('确定要删除选中的知识库吗？此操作将删除所有关联文档！', '提示', {
      type: 'warning'
    })
    const ids = selections.value.map((item) => Number(item.id))
    await delList(ids)
    selections.value = []
  } catch (error) {
    // 用户取消删除
  }
}

// 查看文档
const handleViewDocuments = (row: any) => {
  documentsRef.value.open(row)
}

// 初始化
getList()
</script>

