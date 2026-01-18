<template>
  <el-dialog
    v-model="dialogVisible"
    :title="dialogTitle"
    width="1200px"
    :close-on-click-modal="false"
    class="document-list-dialog"
    @closed="handleClosed"
  >
    <!-- 知识库信息卡片 -->
    <DatasetInfoCard v-if="currentDataset" :dataset="currentDataset" />

    <!-- 工具栏 -->
    <div class="toolbar">
      <div class="toolbar-left">
        <el-button type="primary" @click="handleUpload">
          <el-icon><Upload /></el-icon>
          上传文档
        </el-button>
        <el-button type="danger" :disabled="!selections.length" @click="handleBatchDelete">
          <el-icon><Delete /></el-icon>
          批量删除
        </el-button>
        <el-button @click="handleRefresh" :loading="loading">
          <el-icon><Refresh /></el-icon>
          刷新
        </el-button>
      </div>
      <div class="toolbar-right">
        <el-select
          v-model="statusFilter"
          placeholder="索引状态"
          clearable
          style="width: 120px"
          @change="handleFilterChange"
        >
          <el-option label="等待中" value="waiting" />
          <el-option label="索引中" value="indexing" />
          <el-option label="已完成" value="indexed" />
          <el-option label="失败" value="error" />
        </el-select>
        <el-input
          v-model="searchKeyword"
          placeholder="搜索文档..."
          clearable
          style="width: 240px; margin-left: 12px"
          @input="handleSearchInput"
          @clear="handleSearchClear"
        >
          <template #prefix>
            <el-icon><Search /></el-icon>
          </template>
        </el-input>
      </div>
    </div>

    <!-- 文档表格 -->
    <el-table
      :data="filteredDocumentList"
      v-loading="loading"
      stripe
      border
      style="margin-top: 16px"
      @selection-change="handleSelectionChange"
      :header-cell-style="{ background: '#F5F7FA', color: '#606266' }"
    >
      <el-table-column type="selection" width="55" />
      <el-table-column prop="name" label="文档名称" min-width="200">
        <template #default="{ row }">
          <div class="document-name">
            <el-icon class="file-icon">
              <Document />
            </el-icon>
            <span :title="row.name">{{ row.name }}</span>
          </div>
        </template>
      </el-table-column>
      <el-table-column prop="file_type" label="类型" width="100">
        <template #default="{ row }">
          <el-tag :type="getFileTypeTag(row.file_type)" size="small">
            {{ row.file_type?.toUpperCase() }}
          </el-tag>
        </template>
      </el-table-column>
      <el-table-column prop="file_size" label="大小" width="120">
        <template #default="{ row }">
          {{ formatFileSize(row.file_size) }}
        </template>
      </el-table-column>
      <el-table-column prop="indexing_status" label="索引状态" width="150">
        <template #default="{ row }">
          <div class="status-cell">
            <el-tag :type="getStatusType(row.indexing_status)" size="small">
              {{ getStatusText(row.indexing_status) }}
            </el-tag>
            <el-progress
              v-if="row.indexing_status === 'indexing'"
              :percentage="row.indexing_progress || 0"
              :show-text="false"
              style="margin-top: 4px; width: 100px"
            />
          </div>
        </template>
      </el-table-column>
      <el-table-column prop="word_count" label="字数" width="100" align="center">
        <template #default="{ row }">
          {{ formatNumber(row.word_count || 0) }}
        </template>
      </el-table-column>
      <el-table-column prop="chunk_count" label="分段数" width="100" align="center">
        <template #default="{ row }">
          {{ row.chunk_count || 0 }}
        </template>
      </el-table-column>
      <el-table-column prop="create_datetime" label="上传时间" width="180">
        <template #default="{ row }">
          {{ formatDateTime(row.create_datetime) }}
        </template>
      </el-table-column>
      <el-table-column label="操作" width="200" fixed="right">
        <template #default="{ row }">
          <el-button
            v-if="row.indexing_status === 'waiting'"
            type="primary"
            link
            size="small"
            @click="handleStartIndexing(row)"
          >
            开始索引
          </el-button>
          <el-button
            v-if="row.indexing_status === 'error'"
            type="warning"
            link
            size="small"
            @click="handleRetryIndexing(row)"
          >
            重试
          </el-button>
          <el-button type="danger" link size="small" @click="handleDelete(row)"> 删除 </el-button>
        </template>
      </el-table-column>
    </el-table>

    <!-- 分页 -->
    <div class="pagination-wrapper" v-if="total > 0">
      <el-pagination
        v-model:current-page="currentPage"
        v-model:page-size="pageSize"
        :total="total"
        :page-sizes="[10, 20, 50, 100]"
        layout="total, sizes, prev, pager, next, jumper"
        @size-change="handleSizeChange"
        @current-change="handlePageChange"
      />
    </div>

    <!-- 空状态 -->
    <el-empty
      v-if="!loading && filteredDocumentList.length === 0"
      :description="
        searchKeyword || statusFilter ? '未找到匹配的文档' : '暂无文档，点击上传开始使用'
      "
      style="padding: 48px 0"
    />

    <!-- 文件上传输入 -->
    <input
      ref="fileInputRef"
      type="file"
      accept=".pdf,.docx,.doc,.txt,.md"
      multiple
      style="display: none"
      @change="handleFileChange"
    />
  </el-dialog>
</template>

<script setup lang="ts">
import { ref, computed } from 'vue'
import {
  ElButton,
  ElInput,
  ElSelect,
  ElOption,
  ElMessage,
  ElMessageBox,
  ElTag,
  ElProgress,
  ElIcon,
  ElTable,
  ElTableColumn,
  ElPagination,
  ElEmpty,
  ElDialog
} from 'element-plus'
import { Document, Upload, Delete, Search, Refresh } from '@element-plus/icons-vue'
import { useDebounceFn } from '@vueuse/core'
import { DatasetInfoCard } from '@/components/Dataset'
import {
  getDocumentListApi,
  uploadDocumentApi,
  delDocumentApi,
  startIndexingApi,
  type Dataset,
  type DatasetDocument
} from '@/api/rag/dataset'
import { formatFileSize, formatNumber } from '@/utils/format'
import { formatDateTime } from '@/utils/time'
import {
  INDEXING_STATUS_TEXT,
  INDEXING_STATUS_TAG_TYPE,
  FILE_TYPE_TAG_TYPE
} from '@/utils/constants'

const dialogVisible = ref(false)
const dialogTitle = ref('')
const currentDataset = ref<Dataset | null>(null)
const fileInputRef = ref<HTMLInputElement>()

// 数据状态
const loading = ref(false)
const documentList = ref<DatasetDocument[]>([])
const total = ref(0)
const currentPage = ref(1)
const pageSize = ref(10)

// 搜索和筛选
const searchKeyword = ref('')
const statusFilter = ref<string>('')

// 获取列表数据
const getList = async () => {
  if (!currentDataset.value) {
    documentList.value = []
    total.value = 0
    return
  }

  try {
    loading.value = true
    const params = {
      page: currentPage.value,
      limit: pageSize.value
    }
    const res = await getDocumentListApi(currentDataset.value.id, params)
    if (res?.code === 200) {
      documentList.value = res.data || []
      total.value = res.count || 0
    } else {
      ElMessage.error(res?.message || '获取列表失败')
    }
  } catch (error) {
    ElMessage.error('获取列表失败')
  } finally {
    loading.value = false
  }
}

// 过滤后的文档列表
const filteredDocumentList = computed(() => {
  let list = documentList.value

  // 按状态筛选
  if (statusFilter.value) {
    list = list.filter((doc) => doc.indexing_status === statusFilter.value)
  }

  // 按关键词搜索
  if (searchKeyword.value) {
    const keyword = searchKeyword.value.toLowerCase()
    list = list.filter(
      (doc) =>
        doc.name?.toLowerCase().includes(keyword) || doc.file_name?.toLowerCase().includes(keyword)
    )
  }

  return list
})

// 删除文档
const delList = async (ids: number[]) => {
  try {
    const res = await delDocumentApi(ids)
    if (res?.code === 200) {
      ElMessage.success(res?.message || '删除成功')
      getList()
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

// 搜索防抖
const handleSearchInput = useDebounceFn(() => {
  // 搜索是客户端过滤，不需要重新请求
}, 300)

// 清空搜索
const handleSearchClear = () => {
  searchKeyword.value = ''
}

// 筛选变化
const handleFilterChange = () => {
  // 筛选是客户端过滤，不需要重新请求
}

// 刷新列表
const handleRefresh = () => {
  getList()
}

// 分页变化
const handleSizeChange = (size: number) => {
  pageSize.value = size
  currentPage.value = 1
  getList()
}

const handlePageChange = (page: number) => {
  currentPage.value = page
  getList()
}

// 工具函数
import type { ElTagType } from '@/utils/constants'

const getFileTypeTag = (fileType?: string): ElTagType => {
  if (!fileType) return 'info'
  return FILE_TYPE_TAG_TYPE[fileType.toLowerCase()] || 'info'
}

const getStatusType = (status?: string): ElTagType => {
  if (!status) return 'info'
  return INDEXING_STATUS_TAG_TYPE[status] || 'info'
}

const getStatusText = (status?: string): string => {
  if (!status) return '-'
  return INDEXING_STATUS_TEXT[status] || status
}

// 选择
const selections = ref<DatasetDocument[]>([])

const handleSelectionChange = (selection: DatasetDocument[]) => {
  selections.value = selection
}

const open = (dataset: Dataset) => {
  currentDataset.value = dataset
  dialogTitle.value = `文档管理 - ${dataset.name}`
  dialogVisible.value = true
  // 重置状态
  searchKeyword.value = ''
  statusFilter.value = ''
  currentPage.value = 1
  selections.value = []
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
  const files = target.files
  if (!files || files.length === 0) return

  if (!currentDataset.value) {
    ElMessage.error('请先选择知识库')
    return
  }

  // 验证每个文件
  const validFiles: File[] = []
  for (let i = 0; i < files.length; i++) {
    const file = files[i]
    // 验证文件大小（限制 50MB）
    if (file.size > 50 * 1024 * 1024) {
      ElMessage.error(`文件 ${file.name} 大小不能超过 50MB`)
      continue
    }
    validFiles.push(file)
  }

  if (validFiles.length === 0) return

  try {
    loading.value = true
    let successCount = 0
    let failCount = 0

    // 逐个上传文件
    for (const file of validFiles) {
      try {
        const res = await uploadDocumentApi(currentDataset.value.id, file)
        if (res?.code === 200) {
          successCount++
        } else {
          failCount++
          ElMessage.error(`${file.name}: ${res?.message || '上传失败'}`)
        }
      } catch (error) {
        failCount++
        ElMessage.error(`${file.name}: 上传失败`)
      }
    }

    if (successCount > 0) {
      ElMessage.success(`成功上传 ${successCount} 个文件`)
      getList()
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
const handleStartIndexing = async (row: DatasetDocument) => {
  try {
    const res = await startIndexingApi(row.id)
    if (res?.code === 200) {
      ElMessage.success('索引任务已启动')
      // 延迟刷新，让后端有时间更新状态
      setTimeout(() => {
        getList()
      }, 1000)
    } else {
      ElMessage.error(res?.message || '启动索引失败')
    }
  } catch (error) {
    ElMessage.error('启动索引失败')
  }
}

// 重试索引
const handleRetryIndexing = async (row: DatasetDocument) => {
  handleStartIndexing(row)
}

// 删除
const handleDelete = async (row: DatasetDocument) => {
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
    await ElMessageBox.confirm(`确定要删除选中的 ${selections.value.length} 个文档吗？`, '提示', {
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

<style scoped lang="scss">
.document-list-dialog {
  .toolbar {
    display: flex;
    justify-content: space-between;
    align-items: center;
    margin-top: 16px;
    margin-bottom: 16px;
    padding: 16px;
    background: var(--bg-secondary);
    border-radius: var(--border-radius-base);

    .toolbar-left {
      display: flex;
      gap: 8px;
    }

    .toolbar-right {
      display: flex;
      align-items: center;
    }
  }

  .document-name {
    display: flex;
    align-items: center;
    gap: 8px;

    .file-icon {
      color: var(--color-primary);
      font-size: 18px;
    }

    span {
      overflow: hidden;
      text-overflow: ellipsis;
      white-space: nowrap;
    }
  }

  .status-cell {
    display: flex;
    flex-direction: column;
    align-items: flex-start;
    gap: 4px;
  }

  .pagination-wrapper {
    display: flex;
    justify-content: flex-end;
    padding: 16px 0;
    margin-top: 16px;
  }
}

:deep(.el-dialog__body) {
  padding: 20px;
  max-height: 70vh;
  overflow-y: auto;
}
</style>
