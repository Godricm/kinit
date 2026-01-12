<template>
  <div class="dataset-list-page">
    <!-- 顶部导航栏 - 重新设计 -->
    <div class="page-header">
      <div class="header-top">
        <div class="header-left">
          <div class="icon-wrapper">
            <el-icon class="page-icon"><Collection /></el-icon>
          </div>
          <div class="title-group">
            <h1 class="page-title">知识库</h1>
            <p class="page-subtitle">构建专属知识库，增强 AI 智能对话能力</p>
          </div>
        </div>
        <div class="header-actions">
          <el-button type="primary" size="large" @click="handleAdd" class="create-btn">
            <el-icon><Plus /></el-icon>
            <span>新建知识库</span>
          </el-button>
        </div>
      </div>

      <!-- 数据统计 - 移到 header 内 -->
      <div class="stats-overview" v-if="!loading && total > 0">
        <div class="stat-card">
          <div class="stat-icon-wrapper database">
            <el-icon><FolderOpened /></el-icon>
          </div>
          <div class="stat-content">
            <div class="stat-value">{{ total }}</div>
            <div class="stat-label">知识库</div>
          </div>
        </div>
        <div class="stat-card">
          <div class="stat-icon-wrapper document">
            <el-icon><Document /></el-icon>
          </div>
          <div class="stat-content">
            <div class="stat-value">{{ totalDocuments }}</div>
            <div class="stat-label">文档</div>
          </div>
        </div>
        <div class="stat-card">
          <div class="stat-icon-wrapper words">
            <el-icon><EditPen /></el-icon>
          </div>
          <div class="stat-content">
            <div class="stat-value">{{ formatNumber(totalWords) }}</div>
            <div class="stat-label">总字数</div>
          </div>
        </div>
      </div>
    </div>

    <!-- 筛选工具栏 - 优化设计 -->
    <div
      class="filter-section"
      v-if="total > 0 || searchKeyword || filterIndexing || filterPermission"
    >
      <div class="search-wrapper">
        <el-input
          v-model="searchKeyword"
          placeholder="搜索知识库..."
          clearable
          size="large"
          class="search-input"
          @input="handleSearchInput"
          @clear="handleSearchClear"
        >
          <template #prefix>
            <el-icon><Search /></el-icon>
          </template>
        </el-input>
      </div>
      <div class="filter-group">
        <el-select
          v-model="filterIndexing"
          placeholder="索引技术"
          clearable
          size="large"
          class="filter-select"
          @change="handleFilterChange"
        >
          <el-option label="高质量索引" value="high_quality" />
          <el-option label="经济型索引" value="economy" />
        </el-select>
        <el-select
          v-model="filterPermission"
          placeholder="访问权限"
          clearable
          size="large"
          class="filter-select"
          @change="handleFilterChange"
        >
          <el-option label="仅自己" value="only_me" />
          <el-option label="团队全部" value="all_team" />
          <el-option label="部分团队" value="partial" />
        </el-select>
      </div>
    </div>

    <!-- 知识库卡片网格 - 优化布局 -->
    <div class="dataset-content" v-loading="loading">
      <div class="dataset-grid">
        <!-- 新建卡片 - 优化设计 -->
        <div class="dataset-card create-card" @click="handleAdd">
          <div class="create-card-content">
            <div class="create-icon-bg">
              <el-icon class="create-icon"><Plus /></el-icon>
            </div>
            <h3 class="create-title">创建新知识库</h3>
            <p class="create-desc">开始构建您的专属知识体系</p>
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
      description="创建您的第一个知识库，开始使用 RAG 功能"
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
      description="请尝试调整搜索条件或创建新的知识库"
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
        background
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
import { Search, Plus, Collection, FolderOpened, Document, EditPen } from '@element-plus/icons-vue'
import { useDebounceFn } from '@vueuse/core'
import { DatasetCard } from '@/components/Dataset'
import { EmptyState } from '@/components/Common'
import { getDatasetListApi, delDatasetApi, type Dataset } from '@/api/rag/dataset'
import { formatNumber } from '@/utils/format'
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

// 统计数据
const totalDocuments = computed(() => {
  return datasetList.value.reduce((sum, dataset) => sum + (dataset.document_count || 0), 0)
})

const totalWords = computed(() => {
  return datasetList.value.reduce((sum, dataset) => sum + (dataset.word_count || 0), 0)
})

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
  min-height: 100vh;
  background: linear-gradient(180deg, #f8f9fb 0%, #ffffff 100%);
  padding: 0;

  // 顶部导航栏 - 全新设计
  .page-header {
    background: #ffffff;
    border-bottom: 1px solid #e5e7eb;
    padding: 32px 40px;
    margin-bottom: 32px;

    .header-top {
      display: flex;
      justify-content: space-between;
      align-items: center;
      margin-bottom: 32px;

      .header-left {
        display: flex;
        align-items: center;
        gap: 20px;

        .icon-wrapper {
          width: 56px;
          height: 56px;
          border-radius: 16px;
          background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
          display: flex;
          align-items: center;
          justify-content: center;
          box-shadow: 0 8px 16px rgba(102, 126, 234, 0.25);

          .page-icon {
            font-size: 28px;
            color: #ffffff;
          }
        }

        .title-group {
          .page-title {
            font-size: 32px;
            font-weight: 700;
            color: #111827;
            margin: 0 0 4px 0;
            letter-spacing: -0.5px;
          }

          .page-subtitle {
            font-size: 15px;
            color: #6b7280;
            margin: 0;
            font-weight: 400;
          }
        }
      }

      .header-actions {
        .create-btn {
          height: 44px;
          padding: 0 24px;
          border-radius: 10px;
          font-size: 15px;
          font-weight: 500;
          box-shadow: 0 4px 12px rgba(64, 158, 255, 0.25);
          transition: all 0.3s ease;

          &:hover {
            transform: translateY(-2px);
            box-shadow: 0 6px 16px rgba(64, 158, 255, 0.35);
          }

          .el-icon {
            margin-right: 6px;
            font-size: 18px;
          }
        }
      }
    }

    // 统计卡片
    .stats-overview {
      display: grid;
      grid-template-columns: repeat(3, 1fr);
      gap: 20px;

      .stat-card {
        background: linear-gradient(135deg, #f6f8fb 0%, #ffffff 100%);
        border: 1px solid #e5e7eb;
        border-radius: 14px;
        padding: 20px 24px;
        display: flex;
        align-items: center;
        gap: 16px;
        transition: all 0.3s ease;

        &:hover {
          transform: translateY(-2px);
          box-shadow: 0 8px 20px rgba(0, 0, 0, 0.08);
          border-color: #d1d5db;
        }

        .stat-icon-wrapper {
          width: 48px;
          height: 48px;
          border-radius: 12px;
          display: flex;
          align-items: center;
          justify-content: center;
          flex-shrink: 0;

          .el-icon {
            font-size: 24px;
            color: #ffffff;
          }

          &.database {
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
          }

          &.document {
            background: linear-gradient(135deg, #f093fb 0%, #f5576c 100%);
          }

          &.words {
            background: linear-gradient(135deg, #4facfe 0%, #00f2fe 100%);
          }
        }

        .stat-content {
          flex: 1;

          .stat-value {
            font-size: 28px;
            font-weight: 700;
            color: #111827;
            line-height: 1;
            margin-bottom: 6px;
            letter-spacing: -0.5px;
          }

          .stat-label {
            font-size: 14px;
            color: #6b7280;
            font-weight: 500;
          }
        }
      }
    }
  }

  // 筛选工具栏 - 优化设计
  .filter-section {
    display: flex;
    align-items: center;
    gap: 16px;
    padding: 0 40px;
    margin-bottom: 32px;

    .search-wrapper {
      flex: 1;
      max-width: 480px;

      .search-input {
        :deep(.el-input__wrapper) {
          border-radius: 12px;
          box-shadow: 0 2px 8px rgba(0, 0, 0, 0.05);
          border: 1px solid #e5e7eb;
          transition: all 0.3s ease;

          &:hover {
            border-color: #d1d5db;
          }

          &.is-focus {
            border-color: var(--el-color-primary);
            box-shadow: 0 4px 12px rgba(64, 158, 255, 0.15);
          }
        }
      }
    }

    .filter-group {
      display: flex;
      gap: 12px;

      .filter-select {
        width: 160px;

        :deep(.el-input__wrapper) {
          border-radius: 12px;
          border: 1px solid #e5e7eb;
          transition: all 0.3s ease;

          &:hover {
            border-color: #d1d5db;
          }
        }
      }
    }
  }

  // 内容区域
  .dataset-content {
    padding: 0 40px 40px;

    .dataset-grid {
      display: grid;
      grid-template-columns: repeat(auto-fill, minmax(320px, 1fr));
      gap: 24px;

      // 新建卡片 - 全新设计
      .create-card {
        background: linear-gradient(135deg, #667eea15 0%, #764ba215 100%);
        border: 2px dashed #cbd5e1;
        border-radius: 16px;
        min-height: 260px;
        cursor: pointer;
        transition: all 0.3s cubic-bezier(0.4, 0, 0.2, 1);
        display: flex;
        align-items: center;
        justify-content: center;

        &:hover {
          border-color: #667eea;
          background: linear-gradient(135deg, #667eea25 0%, #764ba225 100%);
          transform: translateY(-4px);
          box-shadow: 0 12px 24px rgba(102, 126, 234, 0.15);

          .create-icon-bg {
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            transform: scale(1.1) rotate(5deg);

            .create-icon {
              color: #ffffff;
            }
          }

          .create-title {
            color: #667eea;
          }
        }

        .create-card-content {
          text-align: center;
          padding: 32px;

          .create-icon-bg {
            width: 72px;
            height: 72px;
            border-radius: 18px;
            background: #f3f4f6;
            display: flex;
            align-items: center;
            justify-content: center;
            margin: 0 auto 20px;
            transition: all 0.4s cubic-bezier(0.4, 0, 0.2, 1);

            .create-icon {
              font-size: 36px;
              color: #9ca3af;
              transition: all 0.3s ease;
            }
          }

          .create-title {
            font-size: 18px;
            font-weight: 600;
            color: #374151;
            margin: 0 0 8px 0;
            transition: all 0.3s ease;
          }

          .create-desc {
            font-size: 14px;
            color: #9ca3af;
            margin: 0;
            line-height: 1.5;
          }
        }
      }
    }
  }

  // 分页
  .pagination-wrapper {
    display: flex;
    justify-content: center;
    padding: 32px 40px;
    background: transparent;

    :deep(.el-pagination) {
      .btn-prev,
      .btn-next,
      .el-pager li {
        border-radius: 8px;
        background: #ffffff;
        border: 1px solid #e5e7eb;

        &:hover {
          background: #f9fafb;
        }

        &.is-active {
          background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
          border-color: transparent;
          color: #ffffff;
        }
      }
    }
  }
}

// 响应式设计
@media (max-width: 767px) {
  .dataset-list-page {
    .page-header {
      padding: 20px;

      .header-top {
        flex-direction: column;
        gap: 16px;
        margin-bottom: 24px;
        align-items: flex-start;

        .header-left {
          gap: 12px;

          .icon-wrapper {
            width: 48px;
            height: 48px;

            .page-icon {
              font-size: 24px;
            }
          }

          .title-group {
            .page-title {
              font-size: 24px;
            }

            .page-subtitle {
              font-size: 14px;
            }
          }
        }

        .header-actions {
          width: 100%;

          .create-btn {
            width: 100%;
          }
        }
      }

      .stats-overview {
        grid-template-columns: 1fr;
        gap: 12px;
      }
    }

    .filter-section {
      flex-direction: column;
      padding: 0 20px;
      margin-bottom: 20px;

      .search-wrapper {
        width: 100%;
        max-width: none;
      }

      .filter-group {
        width: 100%;
        flex-direction: column;

        .filter-select {
          width: 100%;
        }
      }
    }

    .dataset-content {
      padding: 0 20px 20px;

      .dataset-grid {
        grid-template-columns: 1fr;
        gap: 16px;
      }
    }

    .pagination-wrapper {
      padding: 20px;
    }
  }
}

@media (min-width: 768px) and (max-width: 1023px) {
  .dataset-list-page {
    .page-header {
      padding: 24px 32px;

      .stats-overview {
        grid-template-columns: repeat(3, 1fr);
      }
    }

    .filter-section {
      padding: 0 32px;
    }

    .dataset-content {
      padding: 0 32px 32px;

      .dataset-grid {
        grid-template-columns: repeat(2, 1fr);
      }
    }
  }
}

@media (min-width: 1024px) and (max-width: 1439px) {
  .dataset-content {
    .dataset-grid {
      grid-template-columns: repeat(3, 1fr);
    }
  }
}

@media (min-width: 1440px) {
  .dataset-content {
    .dataset-grid {
      grid-template-columns: repeat(4, 1fr);
    }
  }
}
</style>
