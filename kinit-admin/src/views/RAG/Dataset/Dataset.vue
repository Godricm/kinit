<template>
  <div class="dataset-list-page">
    <!-- 顶部工具栏 -->
    <div class="page-header">
      <div class="header-left">
        <h2 class="page-title">知识库</h2>
        <p class="page-description">管理和组织您的知识库文档</p>
      </div>
      <div class="header-right">
        <el-input
          v-model="searchKeyword"
          placeholder="搜索知识库..."
          clearable
          style="width: 240px"
          @input="handleSearchInput"
          @clear="handleSearchClear"
        >
          <template #prefix>
            <el-icon><Search /></el-icon>
          </template>
        </el-input>
        <el-select
          v-model="filterIndexing"
          placeholder="索引技术"
          clearable
          style="width: 120px; margin-left: 12px"
          @change="handleFilterChange"
        >
          <el-option label="高质量" value="high_quality" />
          <el-option label="经济型" value="economy" />
        </el-select>
        <el-select
          v-model="filterPermission"
          placeholder="权限"
          clearable
          style="width: 120px; margin-left: 12px"
          @change="handleFilterChange"
        >
          <el-option label="仅自己" value="only_me" />
          <el-option label="团队全部" value="all_team" />
          <el-option label="部分团队" value="partial" />
        </el-select>
        <el-button type="primary" style="margin-left: 12px" @click="handleAdd">
          <el-icon><Plus /></el-icon>
          创建知识库
        </el-button>
      </div>
    </div>

    <!-- 知识库卡片网格 -->
    <div class="dataset-grid" v-loading="loading">
      <!-- 新建卡片 -->
      <div class="dataset-card new-card" @click="handleAdd">
        <div class="new-card-content">
          <el-icon class="new-icon"><Plus /></el-icon>
          <p class="new-text">创建知识库</p>
        </div>
      </div>

      <!-- 知识库卡片 -->
      <DatasetCard
        v-for="dataset in datasetList"
        :key="dataset.id"
        :dataset="dataset"
        @edit="handleEdit"
        @delete="handleDelete"
        @view-documents="handleViewDocuments"
      />
    </div>

    <!-- 空状态 -->
    <EmptyState
      v-if="
        !loading &&
        datasetList.length === 0 &&
        !searchKeyword &&
        !filterIndexing &&
        !filterPermission
      "
      type="empty"
      title="暂无知识库"
      description="点击创建开始使用"
      action-text="创建知识库"
      :can-action="true"
      @action="handleAdd"
    />

    <!-- 搜索结果为空 -->
    <EmptyState
      v-if="
        !loading &&
        datasetList.length === 0 &&
        (searchKeyword || filterIndexing || filterPermission)
      "
      type="search"
      title="未找到匹配的知识库"
      description="请尝试调整搜索条件"
    />

    <!-- 分页 -->
    <div class="pagination-wrapper" v-if="total > 0">
      <el-pagination
        v-model:current-page="currentPage"
        v-model:page-size="pageSize"
        :total="total"
        :page-sizes="[12, 24, 48, 96]"
        layout="total, sizes, prev, pager, next, jumper"
        @size-change="handleSizeChange"
        @current-change="handlePageChange"
      />
    </div>

    <!-- 创建/编辑对话框 -->
    <Write ref="writeRef" @refresh="getList" />

    <!-- 文档管理对话框 -->
    <Documents ref="documentsRef" />
  </div>
</template>

<script setup lang="ts">
import { ref, computed, unref, onMounted } from 'vue'
import {
  ElButton,
  ElInput,
  ElSelect,
  ElOption,
  ElMessage,
  ElMessageBox,
  ElIcon,
  ElPagination
} from 'element-plus'
import { Search, Plus } from '@element-plus/icons-vue'
import { useDebounceFn } from '@vueuse/core'
import { DatasetCard } from '@/components/Dataset'
import { EmptyState } from '@/components/Common'
import { getDatasetListApi, delDatasetApi, type Dataset } from '@/api/rag/dataset'
import Write from './components/Write.vue'
import Documents from './components/Documents.vue'

const writeRef = ref()
const documentsRef = ref()

// 数据状态
const loading = ref(false)
const datasetList = ref<Dataset[]>([])
const total = ref(0)
const currentPage = ref(1)
const pageSize = ref(24)

// 搜索和筛选
const searchKeyword = ref('')
const filterIndexing = ref<string>('')
const filterPermission = ref<string>('')

// 搜索参数
const searchParams = computed(() => {
  const params: any = {
    page: currentPage.value,
    limit: pageSize.value
  }
  if (searchKeyword.value) {
    params.name = searchKeyword.value
  }
  if (filterIndexing.value) {
    params.indexing_technique = filterIndexing.value
  }
  if (filterPermission.value) {
    params.permission = filterPermission.value
  }
  return params
})

// 获取列表数据
const getList = async () => {
  try {
    loading.value = true
    const params = unref(searchParams)
    const res = await getDatasetListApi(params)
    if (res?.code === 200) {
      datasetList.value = res.data || []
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

// 删除单个知识库
const delList = async (ids: number[]) => {
  try {
    const res = await delDatasetApi(ids)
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
  currentPage.value = 1
  getList()
}, 500)

// 清空搜索
const handleSearchClear = () => {
  currentPage.value = 1
  getList()
}

// 筛选变化
const handleFilterChange = () => {
  currentPage.value = 1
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

// 新增
const handleAdd = () => {
  writeRef.value?.open('create')
}

// 编辑
const handleEdit = (dataset: Dataset) => {
  writeRef.value?.open('edit', dataset)
}

// 删除
const handleDelete = async (dataset: Dataset) => {
  try {
    await ElMessageBox.confirm('确定要删除此知识库吗？此操作将删除所有关联文档！', '提示', {
      type: 'warning'
    })
    await delList([Number(dataset.id)])
  } catch (error) {
    // 用户取消删除
  }
}

// 查看文档
const handleViewDocuments = (dataset: Dataset) => {
  documentsRef.value?.open(dataset)
}

// 初始化
onMounted(() => {
  getList()
})
</script>

<style scoped lang="scss">
.dataset-list-page {
  padding: 24px;
  background: var(--bg-body);
  min-height: calc(100vh - 60px);

  .page-header {
    display: flex;
    justify-content: space-between;
    align-items: flex-start;
    margin-bottom: 24px;
    padding: 24px;
    background: var(--bg-primary);
    border-radius: var(--border-radius-lg);
    box-shadow: var(--card-shadow);

    .header-left {
      .page-title {
        font-size: 24px;
        font-weight: 600;
        color: var(--text-primary);
        margin: 0 0 8px 0;
      }

      .page-description {
        font-size: 14px;
        color: var(--text-secondary);
        margin: 0;
      }
    }

    .header-right {
      display: flex;
      align-items: center;
    }
  }

  .dataset-grid {
    display: grid;
    grid-template-columns: repeat(auto-fill, minmax(320px, 1fr));
    gap: 20px;
    margin-bottom: 24px;

    .new-card {
      min-height: 240px;
      border: 2px dashed var(--border-base);
      border-radius: var(--border-radius-lg);
      cursor: pointer;
      transition: all var(--transition-duration-base) var(--transition-ease);
      background: var(--bg-primary);

      &:hover {
        border-color: var(--color-primary);
        background: var(--color-primary-light-9);
      }

      .new-card-content {
        display: flex;
        flex-direction: column;
        align-items: center;
        justify-content: center;
        height: 100%;
        color: var(--text-secondary);

        .new-icon {
          font-size: 48px;
          margin-bottom: 12px;
          color: var(--color-primary);
        }

        .new-text {
          font-size: 16px;
          margin: 0;
        }
      }
    }
  }

  .pagination-wrapper {
    display: flex;
    justify-content: center;
    padding: 24px 0;
  }
}

// 响应式设计
@media (max-width: 767px) {
  .dataset-list-page {
    padding: 16px;

    .page-header {
      flex-direction: column;
      gap: 16px;
      padding: 16px;

      .header-right {
        width: 100%;
        flex-wrap: wrap;
        gap: 8px;

        .el-input,
        .el-select {
          width: 100% !important;
          margin-left: 0 !important;
        }

        .el-button {
          width: 100%;
          margin-left: 0 !important;
        }
      }
    }

    .dataset-grid {
      grid-template-columns: 1fr;
    }
  }
}

@media (min-width: 768px) and (max-width: 1023px) {
  .dataset-grid {
    grid-template-columns: repeat(2, 1fr);
  }
}

@media (min-width: 1024px) and (max-width: 1279px) {
  .dataset-grid {
    grid-template-columns: repeat(3, 1fr);
  }
}

@media (min-width: 1280px) {
  .dataset-grid {
    grid-template-columns: repeat(4, 1fr);
  }
}
</style>
