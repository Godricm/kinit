<template>
  <div class="provider-list-page">
    <!-- 顶部导航栏 -->
    <div class="page-header">
      <div class="header-top">
        <div class="header-left">
          <div class="icon-wrapper">
            <el-icon class="page-icon"><Connection /></el-icon>
          </div>
          <div class="title-group">
            <h1 class="page-title">模型提供商</h1>
            <p class="page-subtitle">管理和配置您的 LLM 模型提供商</p>
          </div>
        </div>
        <div class="header-actions">
          <el-button type="primary" size="large" @click="addAction" class="create-btn">
            <el-icon><Plus /></el-icon>
            <span>添加提供商</span>
          </el-button>
        </div>
      </div>

      <!-- 数据统计 -->
      <div class="stats-overview" v-if="!loading && total > 0">
        <div class="stat-card">
          <div class="stat-icon-wrapper provider">
            <el-icon><Connection /></el-icon>
          </div>
          <div class="stat-content">
            <div class="stat-value">{{ total }}</div>
            <div class="stat-label">提供商</div>
          </div>
        </div>
        <div class="stat-card">
          <div class="stat-icon-wrapper active">
            <el-icon><CircleCheck /></el-icon>
          </div>
          <div class="stat-content">
            <div class="stat-value">{{ activeCount }}</div>
            <div class="stat-label">已激活</div>
          </div>
        </div>
        <div class="stat-card">
          <div class="stat-icon-wrapper models">
            <el-icon><Cpu /></el-icon>
          </div>
          <div class="stat-content">
            <div class="stat-value">{{ totalModels }}</div>
            <div class="stat-label">可用模型</div>
          </div>
        </div>
      </div>
    </div>

    <!-- 筛选工具栏 -->
    <div class="filter-section" v-if="total > 0 || searchKeyword || filterType || filterStatus">
      <div class="search-wrapper">
        <el-input
          v-model="searchKeyword"
          placeholder="搜索提供商..."
          clearable
          size="large"
          class="search-input"
          @input="handleSearch"
          @clear="handleSearchClear"
        >
          <template #prefix>
            <el-icon><Search /></el-icon>
          </template>
        </el-input>
      </div>
      <div class="filter-group">
        <el-select
          v-model="filterType"
          placeholder="提供商类型"
          clearable
          size="large"
          class="filter-select"
          @change="handleFilterChange"
        >
          <el-option label="OpenAI" value="openai" />
          <el-option label="Anthropic" value="anthropic" />
          <el-option label="自定义" value="custom" />
        </el-select>
        <el-select
          v-model="filterStatus"
          placeholder="状态"
          clearable
          size="large"
          class="filter-select"
          @change="handleFilterChange"
        >
          <el-option label="有效" :value="true" />
          <el-option label="无效" :value="false" />
        </el-select>
      </div>
    </div>

    <!-- 提供商卡片网格 -->
    <div class="provider-content" v-loading="loading">
      <div class="provider-grid">
        <!-- 新建卡片 -->
        <div class="provider-card create-card" @click="addAction">
          <div class="create-card-content">
            <div class="create-icon-bg">
              <el-icon class="create-icon"><Plus /></el-icon>
            </div>
            <h3 class="create-title">添加新提供商</h3>
            <p class="create-desc">接入更多 LLM 模型能力</p>
          </div>
        </div>

        <!-- 提供商卡片 -->
        <ProviderCard
          v-for="provider in filteredProviderList"
          :key="provider.id"
          :provider="provider"
          @edit="handleEdit"
          @test="handleTest"
          @delete="handleDelete"
        />
      </div>
    </div>

    <!-- 空状态 -->
    <EmptyState
      v-if="
        !loading &&
        filteredProviderList.length === 0 &&
        !searchKeyword &&
        !filterType &&
        !filterStatus
      "
      type="empty"
      title="暂无提供商"
      description="添加您的第一个 LLM 模型提供商"
      action-text="添加提供商"
      :can-action="true"
      @action="addAction"
    />

    <!-- 搜索结果为空 -->
    <EmptyState
      v-if="
        !loading &&
        filteredProviderList.length === 0 &&
        (searchKeyword || filterType || filterStatus)
      "
      type="search"
      title="未找到匹配的提供商"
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
        background
      />
    </div>

    <!-- 编辑对话框 -->
    <Dialog v-model="dialogVisible" :title="dialogTitle" width="800px">
      <Write ref="writeRef" :current-row="currentRow" />

      <template #footer>
        <BaseButton type="primary" :loading="saveLoading" @click="save">
          {{ t('exampleDemo.save') }}
        </BaseButton>
        <BaseButton @click="dialogVisible = false">{{ t('dialogDemo.close') }}</BaseButton>
      </template>
    </Dialog>
  </div>
</template>

<script setup lang="ts">
import { ref, computed, unref } from 'vue'
import { Plus, Search, Connection, CircleCheck, Cpu } from '@element-plus/icons-vue'
import {
  ElMessage,
  ElMessageBox,
  ElButton,
  ElIcon,
  ElSelect,
  ElOption,
  ElPagination,
  ElInput
} from 'element-plus'
import {
  getProviderListApi,
  addProviderApi,
  delProviderApi,
  putProviderApi,
  testProviderConnectionApi
} from '@/api/llm/provider'
import { Dialog } from '@/components/Dialog'
import { BaseButton } from '@/components/Button'
import { EmptyState } from '@/components/Common'
import { useI18n } from '@/hooks/web/useI18n'
import Write from './components/Write.vue'
import ProviderCard from '@/components/LLM/ProviderCard.vue'

defineOptions({
  name: 'LLMProvider'
})

const { t } = useI18n()

// 数据
const providerList = ref<any[]>([])
const loading = ref(false)
const total = ref(0)
const currentPage = ref(1)
const pageSize = ref(12)

// 搜索和筛选
const searchKeyword = ref('')
const filterType = ref<string | undefined>(undefined)
const filterStatus = ref<boolean | undefined>(undefined)

// 统计数据
const activeCount = computed(() => {
  return providerList.value.filter((p) => p.is_valid).length
})

const totalModels = computed(() => {
  return providerList.value.reduce((sum, p) => sum + (p.models?.length || 0), 0)
})

// 过滤后的列表
const filteredProviderList = computed(() => {
  return providerList.value.filter((provider) => {
    if (searchKeyword.value) {
      const keyword = searchKeyword.value.toLowerCase()
      const matchName = provider.name?.toLowerCase().includes(keyword)
      const matchDescription = provider.description?.toLowerCase().includes(keyword)
      if (!matchName && !matchDescription) {
        return false
      }
    }

    if (filterType.value && provider.type !== filterType.value) {
      return false
    }

    if (filterStatus.value !== null && provider.is_valid !== filterStatus.value) {
      return false
    }

    return true
  })
})

// 获取列表
const getList = async () => {
  loading.value = true
  try {
    const res = await getProviderListApi({
      page: currentPage.value,
      limit: pageSize.value
    })
    if (res.code === 200) {
      providerList.value = res.data || []
      total.value = res.count || 0
    }
  } catch (error: any) {
    ElMessage.error(error.message || '获取列表失败')
  } finally {
    loading.value = false
  }
}

// 搜索
const handleSearch = () => {
  currentPage.value = 1
  getList()
}

const handleSearchClear = () => {
  searchKeyword.value = ''
  handleSearch()
}

// 筛选
const handleFilterChange = () => {
  currentPage.value = 1
}

// 分页
const handleSizeChange = (size: number) => {
  pageSize.value = size
  currentPage.value = 1
  getList()
}

const handlePageChange = (page: number) => {
  currentPage.value = page
  getList()
}

// 对话框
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

const handleEdit = (provider: any) => {
  dialogTitle.value = '编辑提供商'
  actionType.value = 'edit'
  currentRow.value = { ...provider }
  dialogVisible.value = true
}

const handleDelete = async (provider: any) => {
  try {
    await ElMessageBox.confirm(
      `确定要删除提供商"${provider.name}"吗？删除后无法恢复。`,
      '确认删除',
      {
        confirmButtonText: '确定',
        cancelButtonText: '取消',
        type: 'warning'
      }
    )

    const res = await delProviderApi({ ids: [provider.id] })
    if (res && res.code === 200) {
      ElMessage.success('删除成功')
      getList()
    } else {
      ElMessage.error(res?.message || '删除失败')
    }
  } catch (error: any) {
    if (error !== 'cancel') {
      ElMessage.error(error.message || '删除失败')
    }
  }
}

const handleTest = async (provider: any) => {
  try {
    const res = await testProviderConnectionApi(provider.id)
    if (res.code === 200) {
      const success = res.data?.success
      if (success) {
        ElMessage.success('连接测试成功')
        getList()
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
        ElMessage.success('保存成功')
        dialogVisible.value = false
        getList()
      }
    } catch (error: any) {
      ElMessage.error(error.message || '保存失败')
    } finally {
      saveLoading.value = false
    }
  }
}

// 初始化
getList()
</script>

<style scoped lang="scss">
.provider-list-page {
  min-height: 100vh;
  background: linear-gradient(180deg, #f8f9fb 0%, #ffffff 100%);
  padding: 0;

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
          background: linear-gradient(135deg, #10b981 0%, #059669 100%);
          display: flex;
          align-items: center;
          justify-content: center;
          box-shadow: 0 8px 16px rgba(16, 185, 129, 0.25);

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
          background: linear-gradient(135deg, #10b981 0%, #059669 100%);
          border: none;
          box-shadow: 0 4px 12px rgba(16, 185, 129, 0.25);
          transition: all 0.3s ease;

          &:hover {
            transform: translateY(-2px);
            box-shadow: 0 6px 16px rgba(16, 185, 129, 0.35);
          }

          .el-icon {
            margin-right: 6px;
            font-size: 18px;
          }
        }
      }
    }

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

          &.provider {
            background: linear-gradient(135deg, #10b981 0%, #059669 100%);
          }

          &.active {
            background: linear-gradient(135deg, #3b82f6 0%, #2563eb 100%);
          }

          &.models {
            background: linear-gradient(135deg, #8b5cf6 0%, #7c3aed 100%);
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
            border-color: #10b981;
            box-shadow: 0 4px 12px rgba(16, 185, 129, 0.15);
          }
        }
      }
    }

    .filter-group {
      display: flex;
      gap: 12px;

      .filter-select {
        width: 140px;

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

  .provider-content {
    padding: 0 40px 40px;

    .provider-grid {
      display: grid;
      grid-template-columns: repeat(auto-fill, minmax(320px, 1fr));
      gap: 24px;

      .create-card {
        background: linear-gradient(135deg, #10b98115 0%, #05966915 100%);
        border: 2px dashed #cbd5e1;
        border-radius: 16px;
        min-height: 200px;
        cursor: pointer;
        transition: all 0.3s cubic-bezier(0.4, 0, 0.2, 1);
        display: flex;
        align-items: center;
        justify-content: center;

        &:hover {
          border-color: #10b981;
          background: linear-gradient(135deg, #10b98125 0%, #05966925 100%);
          transform: translateY(-4px);
          box-shadow: 0 12px 24px rgba(16, 185, 129, 0.15);

          .create-icon-bg {
            background: linear-gradient(135deg, #10b981 0%, #059669 100%);
            transform: scale(1.1) rotate(5deg);

            .create-icon {
              color: #ffffff;
            }
          }

          .create-title {
            color: #10b981;
          }
        }

        .create-card-content {
          text-align: center;
          padding: 32px;

          .create-icon-bg {
            width: 64px;
            height: 64px;
            border-radius: 16px;
            background: #f3f4f6;
            display: flex;
            align-items: center;
            justify-content: center;
            margin: 0 auto 16px;
            transition: all 0.4s cubic-bezier(0.4, 0, 0.2, 1);

            .create-icon {
              font-size: 32px;
              color: #9ca3af;
              transition: all 0.3s ease;
            }
          }

          .create-title {
            font-size: 16px;
            font-weight: 600;
            color: #374151;
            margin: 0 0 8px 0;
            transition: all 0.3s ease;
          }

          .create-desc {
            font-size: 13px;
            color: #9ca3af;
            margin: 0;
          }
        }
      }
    }
  }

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
          background: linear-gradient(135deg, #10b981 0%, #059669 100%);
          border-color: transparent;
          color: #ffffff;
        }
      }
    }
  }
}

@media (max-width: 767px) {
  .provider-list-page {
    .page-header {
      padding: 20px;

      .header-top {
        flex-direction: column;
        gap: 16px;
        margin-bottom: 24px;
        align-items: flex-start;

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

    .provider-content {
      padding: 0 20px 20px;

      .provider-grid {
        grid-template-columns: 1fr;
        gap: 16px;
      }
    }
  }
}
</style>
