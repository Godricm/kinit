<template>
  <Dialog v-model="dialogVisible" :title="dialogTitle" width="1200px" @closed="handleClosed">
    <div class="mb-10px">
      <ElButton type="primary" @click="handleUpload">上传文档</ElButton>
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
    <input
      ref="fileInputRef"
      type="file"
      accept=".pdf,.docx,.doc,.txt,.md"
      style="display: none"
      @change="handleFileChange"
    />
  </Dialog>
</template>

<script setup lang="tsx">
import { ref, unref } from 'vue'
import { ElButton, ElMessage, ElMessageBox, ElTag, ElProgress } from 'element-plus'
import { Dialog } from '@/components/Dialog'
import { Table, TableColumn } from '@/components/Table'
import { useTable } from '@/hooks/web/useTable'
import {
  getDocumentListApi,
  uploadDocumentApi,
  delDocumentApi,
  startIndexingApi
} from '@/api/rag/dataset'

const dialogVisible = ref(false)
const dialogTitle = ref('')
const currentDataset = ref<any>(null)
const fileInputRef = ref<HTMLInputElement>()

// 表格列配置
const columns: TableColumn[] = [
  { field: 'selection', type: 'selection', width: 50 },
  { field: 'id', label: 'ID', width: 80 },
  { field: 'name', label: '文档名称', minWidth: 200 },
  {
    field: 'file_type',
    label: '文件类型',
    width: 100,
    formatter: (row) => {
      const typeMap = {
        pdf: 'danger',
        docx: 'primary',
        doc: 'primary',
        txt: 'info',
        md: 'success'
      }
      return <ElTag type={typeMap[row.file_type]}>{row.file_type?.toUpperCase()}</ElTag>
    }
  },
  {
    field: 'file_size',
    label: '文件大小',
    width: 120,
    formatter: (row) => {
      const size = row.file_size
      if (size < 1024) return `${size} B`
      if (size < 1024 * 1024) return `${(size / 1024).toFixed(2)} KB`
      return `${(size / 1024 / 1024).toFixed(2)} MB`
    }
  },
  {
    field: 'indexing_status',
    label: '索引状态',
    width: 120,
    formatter: (row) => {
      const statusMap = {
        waiting: { type: 'info', text: '等待中' },
        indexing: { type: 'warning', text: '索引中' },
        indexed: { type: 'success', text: '已完成' },
        error: { type: 'danger', text: '失败' }
      }
      const status = statusMap[row.indexing_status] || { type: 'info', text: row.indexing_status }
      return <ElTag type={status.type}>{status.text}</ElTag>
    }
  },
  {
    field: 'word_count',
    label: '字数',
    width: 100,
    align: 'center',
    formatter: (row) => (row.word_count || 0).toLocaleString()
  },
  {
    field: 'chunk_count',
    label: '分段数',
    width: 100,
    align: 'center'
  },
  {
    field: 'create_datetime',
    label: '上传时间',
    width: 180
  },
  {
    field: 'action',
    label: '操作',
    width: 180,
    fixed: 'right',
    formatter: (row) => {
      return (
        <>
          {row.indexing_status === 'waiting' && (
            <ElButton type="primary" link size="small" onClick={() => handleStartIndexing(row)}>
              开始索引
            </ElButton>
          )}
          {row.indexing_status === 'error' && (
            <ElButton type="warning" link size="small" onClick={() => handleRetryIndexing(row)}>
              重试
            </ElButton>
          )}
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
    if (!currentDataset.value) return { list: [], total: 0 }

    const { currentPage, pageSize } = tableState
    const params = {
      page: unref(currentPage),
      limit: unref(pageSize)
    }
    const res = await getDocumentListApi(currentDataset.value.id, params)
    return {
      list: res?.data || [],
      total: res?.count || 0
    }
  },
  fetchDelApi: async (ids: number[]) => {
    try {
      const res = await delDocumentApi(ids)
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

// 选择
const selections = ref<any[]>([])

const handleSelectionChange = (selection: any[]) => {
  selections.value = selection
}

const open = (dataset: any) => {
  currentDataset.value = dataset
  dialogTitle.value = `文档管理 - ${dataset.name}`
  dialogVisible.value = true
  getList()
}

const handleClosed = () => {
  currentDataset.value = null
  selections.value = []
}

// 上传文档
const handleUpload = () => {
  fileInputRef.value?.click()
}

const handleFileChange = async (event: Event) => {
  const target = event.target as HTMLInputElement
  const file = target.files?.[0]
  if (!file) return

  // 验证文件大小（限制 50MB）
  if (file.size > 50 * 1024 * 1024) {
    ElMessage.error('文件大小不能超过 50MB')
    return
  }

  try {
    loading.value = true
    const res = await uploadDocumentApi(currentDataset.value.id, file)
    if (res?.code === 200) {
      ElMessage.success('文件上传成功')
      getList()
    } else {
      ElMessage.error(res?.message || '文件上传失败')
    }
  } catch (error) {
    ElMessage.error('文件上传失败')
  } finally {
    loading.value = false
    // 清空文件输入
    if (target) target.value = ''
  }
}

// 开始索引
const handleStartIndexing = async (row: any) => {
  try {
    const res = await startIndexingApi(row.id)
    if (res?.code === 200) {
      ElMessage.success('索引任务已启动')
      getList()
    } else {
      ElMessage.error(res?.message || '启动索引失败')
    }
  } catch (error) {
    ElMessage.error('启动索引失败')
  }
}

// 重试索引
const handleRetryIndexing = async (row: any) => {
  handleStartIndexing(row)
}

// 删除
const handleDelete = async (row: any) => {
  try {
    await ElMessageBox.confirm('确定要删除此文档吗？', '提示', {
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
    await ElMessageBox.confirm('确定要删除选中的文档吗？', '提示', {
      type: 'warning'
    })
    const ids = selections.value.map((item) => Number(item.id))
    await delList(ids)
    selections.value = []
  } catch (error) {
    // 用户取消删除
  }
}

defineExpose({ open })
</script>

