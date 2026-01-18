<template>
  <div class="prompt-list-page">
    <!-- 顶部导航栏 -->
    <div class="page-header">
      <div class="header-top">
        <div class="header-left">
          <div class="icon-wrapper">
            <el-icon class="page-icon"><ChatLineSquare /></el-icon>
          </div>
          <div class="title-group">
            <h1 class="page-title">Prompt IDE</h1>
            <p class="page-subtitle">管理和设计您的提示词模板</p>
          </div>
        </div>
        <div class="header-actions">
          <el-button type="primary" size="large" @click="addAction" class="create-btn">
            <el-icon><Plus /></el-icon>
            <span>新建提示词</span>
          </el-button>
        </div>
      </div>

      <!-- 数据统计 -->
      <div class="stats-overview" v-if="!loading && total > 0">
        <div class="stat-card">
          <div class="stat-icon-wrapper prompts">
            <el-icon><ChatLineSquare /></el-icon>
          </div>
          <div class="stat-content">
            <div class="stat-value">{{ total }}</div>
            <div class="stat-label">提示词总数</div>
          </div>
        </div>
        <div class="stat-card">
          <div class="stat-icon-wrapper system">
            <el-icon><Setting /></el-icon>
          </div>
          <div class="stat-content">
            <div class="stat-value">{{ systemCount }}</div>
            <div class="stat-label">系统提示词</div>
          </div>
        </div>
        <div class="stat-card">
          <div class="stat-icon-wrapper user">
            <el-icon><User /></el-icon>
          </div>
          <div class="stat-content">
            <div class="stat-value">{{ userCount }}</div>
            <div class="stat-label">用户提示词</div>
          </div>
        </div>
      </div>
    </div>

    <!-- 筛选工具栏 -->
    <div class="filter-section">
      <div class="search-wrapper">
        <el-input
          v-model="searchName"
          placeholder="搜索提示词..."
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
          v-model="filterIsSystem"
          placeholder="类型筛选"
          clearable
          size="large"
          class="filter-select"
          @change="handleFilterChange"
        >
          <el-option label="系统提示词" :value="true" />
          <el-option label="用户提示词" :value="false" />
        </el-select>
      </div>
    </div>

    <!-- 提示词卡片网格 -->
    <div class="prompt-content" v-loading="loading">
      <div class="prompt-grid">
        <!-- 新建卡片 -->
        <div class="prompt-card create-card" @click="addAction">
          <div class="create-card-content">
            <div class="create-icon-bg">
              <el-icon class="create-icon"><Plus /></el-icon>
            </div>
            <h3 class="create-title">创建新提示词</h3>
            <p class="create-desc">设计可复用的提示词模板</p>
          </div>
        </div>

        <!-- 提示词卡片 -->
        <div
          v-for="prompt in dataList"
          :key="prompt.id"
          class="prompt-card"
          @click="handleEdit(prompt)"
        >
          <div class="card-header">
            <div class="card-icon" :class="prompt.is_system ? 'system' : 'user'">
              <el-icon v-if="prompt.is_system"><Setting /></el-icon>
              <el-icon v-else><User /></el-icon>
            </div>
            <div class="card-actions">
              <el-button type="primary" link size="small" @click.stop="handleEdit(prompt)">
                <el-icon><Edit /></el-icon>
              </el-button>
              <el-button type="danger" link size="small" @click.stop="handleDelete(prompt)">
                <el-icon><Delete /></el-icon>
              </el-button>
            </div>
          </div>
          <div class="card-body">
            <h3 class="card-title">{{ prompt.name }}</h3>
            <p class="card-content">{{ truncateContent(prompt.content) }}</p>
          </div>
          <div class="card-footer">
            <el-tag :type="prompt.is_system ? 'warning' : 'primary'" size="small">
              {{ prompt.is_system ? '系统提示词' : '用户提示词' }}
            </el-tag>
            <div class="card-vars" v-if="prompt.variables && prompt.variables.length > 0">
              <el-tag
                v-for="(v, idx) in prompt.variables.slice(0, 2)"
                :key="idx"
                size="small"
                type="info"
              >
                {{ formatVar(v) }}
              </el-tag>
              <el-tag v-if="prompt.variables.length > 2" size="small" type="info">
                +{{ prompt.variables.length - 2 }}
              </el-tag>
            </div>
          </div>
        </div>
      </div>
    </div>

    <!-- 空状态 -->
    <el-empty
      v-if="!loading && dataList.length === 0 && !searchName && filterIsSystem === null"
      class="empty-state"
      description="暂无提示词模板"
    >
      <el-button type="primary" @click="addAction">创建第一个提示词</el-button>
    </el-empty>

    <!-- 搜索结果为空 -->
    <el-empty
      v-if="!loading && dataList.length === 0 && (searchName || filterIsSystem !== null)"
      class="empty-state"
      description="未找到匹配的提示词"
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
    <Dialog v-model="dialogVisible" :title="dialogTitle" width="1000px" :height="700">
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
import { ref, computed, unref, onMounted } from 'vue'
import {
  ElMessage,
  ElMessageBox,
  ElButton,
  ElIcon,
  ElInput,
  ElSelect,
  ElOption,
  ElTag,
  ElPagination,
  ElEmpty
} from 'element-plus'
import { Plus, Search, ChatLineSquare, Setting, User, Edit, Delete } from '@element-plus/icons-vue'
import { getPromptListApi, addPromptApi, delPromptApi, putPromptApi } from '@/api/llm/prompt'
import { Dialog } from '@/components/Dialog'
import { BaseButton } from '@/components/Button'
import { useI18n } from '@/hooks/web/useI18n'
import Write from './components/Write.vue'

defineOptions({
  name: 'LLMPrompt'
})

const { t } = useI18n()

// 数据
const dataList = ref<any[]>([])
const loading = ref(false)
const total = ref(0)
const currentPage = ref(1)
const pageSize = ref(12)

// 搜索和筛选
const searchName = ref('')
const filterIsSystem = ref<boolean | undefined>(undefined)

// 统计数据
const systemCount = computed(() => {
  return dataList.value.filter((p) => p.is_system).length
})

const userCount = computed(() => {
  return dataList.value.filter((p) => !p.is_system).length
})

// 截断内容
const truncateContent = (content: string) => {
  if (!content) return ''
  return content.length > 100 ? content.substring(0, 100) + '...' : content
}

// 格式化变量显示
const formatVar = (v: string) => {
  return `{{${v}}}`
}

// 获取列表
const getList = async () => {
  loading.value = true
  try {
    const params: any = {
      page: currentPage.value,
      limit: pageSize.value
    }
    if (searchName.value) {
      params.name = searchName.value
    }
    if (filterIsSystem.value !== null) {
      params.is_system = filterIsSystem.value
    }
    const res = await getPromptListApi(params)
    if (res.code === 200) {
      dataList.value = res.data || []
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
  searchName.value = ''
  handleSearch()
}

// 筛选
const handleFilterChange = () => {
  currentPage.value = 1
  getList()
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
    await ElMessageBox.confirm('确定要删除该提示词模板吗？', '确认删除', {
      confirmButtonText: '确定',
      cancelButtonText: '取消',
      type: 'warning'
    })
    const res = await delPromptApi({ ids: [Number(row.id)] })
    if (res.code === 200) {
      ElMessage.success('删除成功')
      getList()
    }
  } catch (error: any) {
    if (error !== 'cancel') {
      ElMessage.error(error.message || '删除失败')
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
        if (!formData.id) {
          ElMessage.error('缺少模板ID')
          return
        }
        res = await putPromptApi(formData)
      }
      if (res && res.code === 200) {
        ElMessage.success(actionType.value === 'add' ? '创建成功' : '更新成功')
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
onMounted(() => {
  getList()
})
</script>

<style scoped lang="scss">
.prompt-list-page {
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
          background: linear-gradient(135deg, #ec4899 0%, #be185d 100%);
          display: flex;
          align-items: center;
          justify-content: center;
          box-shadow: 0 8px 16px rgba(236, 72, 153, 0.25);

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
          background: linear-gradient(135deg, #ec4899 0%, #be185d 100%);
          border: none;
          box-shadow: 0 4px 12px rgba(236, 72, 153, 0.25);
          transition: all 0.3s ease;

          &:hover {
            transform: translateY(-2px);
            box-shadow: 0 6px 16px rgba(236, 72, 153, 0.35);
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

          &.prompts {
            background: linear-gradient(135deg, #ec4899 0%, #be185d 100%);
          }

          &.system {
            background: linear-gradient(135deg, #f59e0b 0%, #d97706 100%);
          }

          &.user {
            background: linear-gradient(135deg, #3b82f6 0%, #2563eb 100%);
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
      max-width: 400px;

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
            border-color: #ec4899;
            box-shadow: 0 4px 12px rgba(236, 72, 153, 0.15);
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

  .prompt-content {
    padding: 0 40px 40px;

    .prompt-grid {
      display: grid;
      grid-template-columns: repeat(auto-fill, minmax(300px, 1fr));
      gap: 24px;

      .create-card {
        background: linear-gradient(135deg, #ec489915 0%, #be185d15 100%);
        border: 2px dashed #cbd5e1;
        border-radius: 16px;
        min-height: 200px;
        cursor: pointer;
        transition: all 0.3s cubic-bezier(0.4, 0, 0.2, 1);
        display: flex;
        align-items: center;
        justify-content: center;

        &:hover {
          border-color: #ec4899;
          background: linear-gradient(135deg, #ec489925 0%, #be185d25 100%);
          transform: translateY(-4px);
          box-shadow: 0 12px 24px rgba(236, 72, 153, 0.15);

          .create-icon-bg {
            background: linear-gradient(135deg, #ec4899 0%, #be185d 100%);
            transform: scale(1.1) rotate(5deg);

            .create-icon {
              color: #ffffff;
            }
          }

          .create-title {
            color: #ec4899;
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

      .prompt-card {
        background: #ffffff;
        border: 1px solid #e5e7eb;
        border-radius: 16px;
        padding: 20px;
        cursor: pointer;
        transition: all 0.3s ease;

        &:hover {
          transform: translateY(-4px);
          box-shadow: 0 12px 24px rgba(0, 0, 0, 0.1);
          border-color: #d1d5db;
        }

        .card-header {
          display: flex;
          justify-content: space-between;
          align-items: center;
          margin-bottom: 16px;

          .card-icon {
            width: 40px;
            height: 40px;
            border-radius: 10px;
            display: flex;
            align-items: center;
            justify-content: center;

            .el-icon {
              font-size: 20px;
              color: #ffffff;
            }

            &.system {
              background: linear-gradient(135deg, #f59e0b 0%, #d97706 100%);
            }

            &.user {
              background: linear-gradient(135deg, #3b82f6 0%, #2563eb 100%);
            }
          }

          .card-actions {
            display: flex;
            gap: 4px;
            opacity: 0;
            transition: opacity 0.2s ease;
          }
        }

        &:hover .card-actions {
          opacity: 1;
        }

        .card-body {
          margin-bottom: 16px;

          .card-title {
            font-size: 16px;
            font-weight: 600;
            color: #111827;
            margin: 0 0 8px 0;
          }

          .card-content {
            font-size: 13px;
            color: #6b7280;
            margin: 0;
            line-height: 1.6;
            display: -webkit-box;
            -webkit-line-clamp: 3;
            -webkit-box-orient: vertical;
            overflow: hidden;
          }
        }

        .card-footer {
          display: flex;
          justify-content: space-between;
          align-items: center;

          .card-vars {
            display: flex;
            gap: 4px;
          }
        }
      }
    }
  }

  .empty-state {
    padding: 60px 40px;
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
          background: linear-gradient(135deg, #ec4899 0%, #be185d 100%);
          border-color: transparent;
          color: #ffffff;
        }
      }
    }
  }
}

@media (max-width: 767px) {
  .prompt-list-page {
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

        .filter-select {
          width: 100%;
        }
      }
    }

    .prompt-content {
      padding: 0 20px 20px;

      .prompt-grid {
        grid-template-columns: 1fr;
        gap: 16px;
      }
    }
  }
}
</style>
