<template>
  <div class="app-list-page">
    <ContentWrap>
      <!-- 页面头部 -->
      <PageHeader title="应用管理" description="创建和管理您的LLM应用" />

      <!-- 标签页过滤和搜索工具栏 -->
      <div class="filter-section">
        <!-- 标签页 -->
        <el-tabs v-model="activeTab" @tab-change="handleTabChange" class="category-tabs">
          <el-tab-pane label="全部" name="all">
            <template #label>
              <span class="tab-label">
                <el-icon><Grid /></el-icon>
                <span>全部</span>
              </span>
            </template>
          </el-tab-pane>
          <el-tab-pane label="工作流" name="workflow">
            <template #label>
              <span class="tab-label">
                <el-icon><Connection /></el-icon>
                <span>工作流</span>
              </span>
            </template>
          </el-tab-pane>
          <el-tab-pane label="对话" name="chat">
            <template #label>
              <span class="tab-label">
                <el-icon><ChatDotRound /></el-icon>
                <span>对话</span>
              </span>
            </template>
          </el-tab-pane>
          <el-tab-pane label="智能体" name="agent">
            <template #label>
              <span class="tab-label">
                <el-icon><ChatDotRound /></el-icon>
                <span>智能体</span>
              </span>
            </template>
          </el-tab-pane>
          <el-tab-pane label="补全" name="completion">
            <template #label>
              <span class="tab-label">
                <el-icon><Document /></el-icon>
                <span>补全</span>
              </span>
            </template>
          </el-tab-pane>
        </el-tabs>

        <!-- 搜索和过滤器 -->
        <div class="filter-controls">
          <el-checkbox v-model="isCreatedByMe" @change="handleFilterChange" class="created-by-me">
            我创建的
          </el-checkbox>
          <el-select
            v-model="filterStatus"
            placeholder="状态"
            clearable
            style="width: 120px"
            @change="handleFilterChange"
          >
            <el-option label="草稿" value="draft" />
            <el-option label="已发布" value="published" />
            <el-option label="已归档" value="archived" />
          </el-select>
          <el-select
            v-model="filterPublic"
            placeholder="公开"
            clearable
            style="width: 120px"
            @change="handleFilterChange"
          >
            <el-option label="公开" :value="true" />
            <el-option label="私有" :value="false" />
          </el-select>
          <el-input
            v-model="searchKeyword"
            placeholder="搜索应用..."
            clearable
            style="width: 200px"
            @input="handleSearch"
            @clear="handleSearchClear"
          >
            <template #prefix>
              <el-icon><Search /></el-icon>
            </template>
          </el-input>
        </div>
      </div>

      <!-- 应用卡片网格 -->
      <div class="app-grid-wrapper" v-loading="loading">
        <div class="app-grid">
          <!-- 新建卡片 -->
          <NewAppCard
            @create-blank="addAction"
            @create-from-template="handleCreateFromTemplate"
            @import-dsl="handleImportDSL"
          />

          <!-- 应用卡片 -->
          <AppCard
            v-for="app in filteredAppList"
            :key="app.id"
            :app="app"
            @click="handleClick"
            @edit="handleEdit"
            @publish="handlePublish"
            @archive="handleArchive"
            @delete="handleDelete"
          />
        </div>
      </div>

      <!-- 空状态 -->
      <div
        v-if="
          !loading &&
          filteredAppList.length === 0 &&
          !searchKeyword &&
          activeTab === 'all' &&
          !isCreatedByMe &&
          !filterStatus &&
          !filterPublic
        "
        class="empty-state"
      >
        <el-empty description="暂无应用">
          <el-button type="primary" @click="addAction">创建应用</el-button>
        </el-empty>
      </div>

      <!-- 搜索结果为空 -->
      <div
        v-if="
          !loading &&
          filteredAppList.length === 0 &&
          (searchKeyword || activeTab !== 'all' || isCreatedByMe || filterStatus || filterPublic)
        "
        class="empty-state"
      >
        <el-empty description="未找到匹配的应用，请尝试调整搜索条件" />
      </div>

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
    </ContentWrap>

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
import { Grid, Connection, ChatDotRound, Document, Search } from '@element-plus/icons-vue'
import {
  ElMessage,
  ElMessageBox,
  ElButton,
  ElIcon,
  ElSelect,
  ElOption,
  ElPagination,
  ElTabs,
  ElTabPane,
  ElCheckbox,
  ElInput,
  ElEmpty
} from 'element-plus'
import {
  getAppListApi,
  addAppApi,
  delAppApi,
  putAppApi,
  publishAppApi,
  archiveAppApi
} from '@/api/llm/app'
import { ContentWrap } from '@/components/ContentWrap'
import { Dialog } from '@/components/Dialog'
import { BaseButton } from '@/components/Button'
import { useI18n } from '@/hooks/web/useI18n'
import { useRouter } from 'vue-router'
import Write from './components/Write.vue'

defineOptions({
  name: 'LLMApp'
})

const { t } = useI18n()
const router = useRouter()

// 数据
const appList = ref<any[]>([])
const loading = ref(false)
const total = ref(0)
const currentPage = ref(1)
const pageSize = ref(12)

// 标签页和筛选
const activeTab = ref('all')
const searchKeyword = ref('')
const isCreatedByMe = ref(false)
const filterStatus = ref<string | undefined>(undefined)
const filterPublic = ref<boolean | undefined>(undefined)

// 过滤后的列表
const filteredAppList = computed(() => {
  return appList.value.filter((app) => {
    // 标签页过滤
    if (activeTab.value !== 'all' && app.mode !== activeTab.value) {
      return false
    }

    // 我创建的过滤
    if (isCreatedByMe.value && app.is_created_by_me !== true) {
      return false
    }

    // 搜索过滤
    if (searchKeyword.value) {
      const keyword = searchKeyword.value.toLowerCase()
      const matchName = app.name?.toLowerCase().includes(keyword)
      const matchDescription = app.description?.toLowerCase().includes(keyword)
      if (!matchName && !matchDescription) {
        return false
      }
    }

    // 状态过滤
    if (filterStatus.value && app.status !== filterStatus.value) {
      return false
    }

    // 公开过滤
    if (filterPublic.value !== undefined && app.is_public !== filterPublic.value) {
      return false
    }

    return true
  })
})

// 获取列表
const getList = async () => {
  loading.value = true
  try {
    const res = await getAppListApi({
      page: currentPage.value,
      limit: pageSize.value
    })
    if (res.code === 200) {
      appList.value = res.data || []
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

// 标签页切换
const handleTabChange = (tab: string) => {
  activeTab.value = tab
  currentPage.value = 1
  // 筛选在客户端进行，不需要重新请求
}

// 筛选
const handleFilterChange = () => {
  currentPage.value = 1
  // 筛选在客户端进行，不需要重新请求
}

// 创建相关方法
const handleCreateFromTemplate = () => {
  ElMessage.info('从模板创建功能开发中...')
  // TODO: 实现从模板创建
}

const handleImportDSL = () => {
  ElMessage.info('导入 DSL 功能开发中...')
  // TODO: 实现导入 DSL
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
  dialogTitle.value = '新增应用'
  actionType.value = 'add'
  currentRow.value = undefined
  dialogVisible.value = true
}

const handleClick = (app: any, event?: Event) => {
  // 如果事件目标在下拉菜单或操作按钮区域内，不执行跳转
  if (event) {
    const target = event.target as HTMLElement
    if (
      target.closest('.el-dropdown') ||
      target.closest('.more-btn') ||
      target.closest('.footer-right')
    ) {
      return
    }
  }
  // 点击卡片，跳转到应用详情或编辑页面
  router.push(`/llm/app/${app.id}`)
}

const handleEdit = (app: any) => {
  dialogTitle.value = '编辑应用'
  actionType.value = 'edit'
  currentRow.value = { ...app }
  dialogVisible.value = true
}

const handleDelete = async (app: any) => {
  try {
    await ElMessageBox.confirm(`确定要删除应用"${app.name}"吗？删除后无法恢复。`, '确认删除', {
      confirmButtonText: '确定',
      cancelButtonText: '取消',
      type: 'warning'
    })

    const res = await delAppApi({ ids: [app.id] })
    if (res.code === 200) {
      ElMessage.success('删除成功')
      getList()
    } else {
      ElMessage.error(res.msg || '删除失败')
    }
  } catch (error: any) {
    if (error !== 'cancel') {
      ElMessage.error(error.message || '删除失败')
    }
  }
}

const handlePublish = async (app: any) => {
  try {
    await ElMessageBox.confirm('确定要发布该应用吗？发布后用户可以使用。', '确认发布', {
      confirmButtonText: '确定',
      cancelButtonText: '取消',
      type: 'info'
    })

    const res = await publishAppApi(app.id)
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

const handleArchive = async (app: any) => {
  try {
    await ElMessageBox.confirm('确定要归档该应用吗？归档后用户将无法使用。', '确认归档', {
      confirmButtonText: '确定',
      cancelButtonText: '取消',
      type: 'warning'
    })

    const res = await archiveAppApi(app.id)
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
.app-list-page {
  // 减少 ContentWrap 的内边距
  :deep(.content-wrap) {
    padding-top: 0;

    .el-card__body {
      padding-top: 12px;
      padding-bottom: 12px;
    }
  }

  // 减少 PageHeader 的上下边距和留白
  :deep(.page-header) {
    margin-bottom: 8px;
    padding: 8px 0 0 0;

    .page-title {
      font-size: 18px;
      margin: 0 0 4px 0 !important;
    }

    .page-description {
      font-size: 13px;
      margin: 0 !important;
    }
  }

  .filter-section {
    display: flex;
    flex-direction: column;
    gap: 8px;
    margin-bottom: 12px;
    padding: 0;

    .category-tabs {
      :deep(.el-tabs__header) {
        margin: 0 0 4px 0;
      }

      :deep(.el-tabs__nav-wrap::after) {
        height: 1px;
      }

      .tab-label {
        display: flex;
        align-items: center;
        gap: 6px;

        .el-icon {
          font-size: 14px;
        }
      }
    }

    .filter-controls {
      display: flex;
      align-items: center;
      gap: 12px;
      flex-wrap: wrap;

      .created-by-me {
        margin-right: 8px;
      }
    }
  }

  .app-grid-wrapper {
    min-height: 400px;
  }

  .app-grid {
    display: grid;
    grid-template-columns: repeat(auto-fill, minmax(280px, 1fr));
    gap: 16px;
    padding: 0;

    @media (min-width: 640px) {
      grid-template-columns: repeat(2, 1fr);
    }

    @media (min-width: 1024px) {
      grid-template-columns: repeat(3, 1fr);
    }

    @media (min-width: 1280px) {
      grid-template-columns: repeat(4, 1fr);
    }

    @media (min-width: 1536px) {
      grid-template-columns: repeat(5, 1fr);
    }

    @media (min-width: 1920px) {
      grid-template-columns: repeat(6, 1fr);
    }
  }

  .pagination-wrapper {
    display: flex;
    justify-content: center;
    padding: 24px 0;
    margin-top: 24px;
  }
}
</style>
