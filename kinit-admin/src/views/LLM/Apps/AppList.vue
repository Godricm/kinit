<template>
  <div class="app-list-page">
    <!-- 顶部导航栏 -->
    <div class="page-header">
      <div class="header-top">
        <div class="header-left">
          <div class="icon-wrapper">
            <el-icon class="page-icon"><Grid /></el-icon>
          </div>
          <div class="title-group">
            <h1 class="page-title">我的应用</h1>
            <p class="page-subtitle">创建和管理您的 AI 智能应用</p>
          </div>
        </div>
        <div class="header-actions">
          <el-button type="primary" size="large" @click="handleCreateApp" class="create-btn">
            <el-icon><Plus /></el-icon>
            <span>新建应用</span>
          </el-button>
        </div>
      </div>

      <!-- 数据统计 -->
      <div class="stats-overview" v-if="!loading && apps.length > 0">
        <div class="stat-card">
          <div class="stat-icon-wrapper apps">
            <el-icon><Grid /></el-icon>
          </div>
          <div class="stat-content">
            <div class="stat-value">{{ apps.length }}</div>
            <div class="stat-label">应用总数</div>
          </div>
        </div>
        <div class="stat-card">
          <div class="stat-icon-wrapper published">
            <el-icon><SuccessFilled /></el-icon>
          </div>
          <div class="stat-content">
            <div class="stat-value">{{ publishedCount }}</div>
            <div class="stat-label">已发布</div>
          </div>
        </div>
        <div class="stat-card">
          <div class="stat-icon-wrapper draft">
            <el-icon><EditPen /></el-icon>
          </div>
          <div class="stat-content">
            <div class="stat-value">{{ draftCount }}</div>
            <div class="stat-label">草稿</div>
          </div>
        </div>
      </div>
    </div>

    <!-- 筛选工具栏 -->
    <div class="filter-section" v-if="apps.length > 0 || searchKeyword || filterStatus !== 'all'">
      <div class="search-wrapper">
        <el-input
          v-model="searchKeyword"
          placeholder="搜索应用..."
          clearable
          size="large"
          class="search-input"
        >
          <template #prefix>
            <el-icon><Search /></el-icon>
          </template>
        </el-input>
      </div>
      <div class="filter-group">
        <el-radio-group v-model="filterStatus" class="status-tabs" size="large">
          <el-radio-button label="all">全部</el-radio-button>
          <el-radio-button label="published">已发布</el-radio-button>
          <el-radio-button label="draft">草稿</el-radio-button>
          <el-radio-button label="archived">已归档</el-radio-button>
        </el-radio-group>
      </div>
    </div>

    <!-- 应用卡片网格 -->
    <div class="app-content" v-loading="loading">
      <div class="app-grid">
        <!-- 新建卡片 -->
        <div class="app-card create-card" @click="handleCreateApp">
          <div class="create-card-content">
            <div class="create-icon-bg">
              <el-icon class="create-icon"><Plus /></el-icon>
            </div>
            <h3 class="create-title">创建新应用</h3>
            <p class="create-desc">开始构建您的 AI 智能应用</p>
          </div>
        </div>

        <!-- 应用卡片 -->
        <AppCard
          v-for="app in filteredApps"
          :key="app.id"
          :app="app"
          @enter="handleEnterApp"
          @edit="handleEditApp"
          @delete="handleDeleteApp"
        />
      </div>
    </div>

    <!-- 空状态 -->
    <el-empty
      v-if="!loading && filteredApps.length === 0 && !searchKeyword && filterStatus === 'all'"
      class="empty-state"
      description="暂无应用"
    >
      <el-button type="primary" @click="handleCreateApp">创建第一个应用</el-button>
    </el-empty>

    <!-- 搜索结果为空 -->
    <el-empty
      v-if="!loading && filteredApps.length === 0 && (searchKeyword || filterStatus !== 'all')"
      class="empty-state"
      description="未找到匹配的应用"
    />
  </div>
</template>

<script setup lang="ts">
import { ref, computed, onMounted } from 'vue'
import { useRouter } from 'vue-router'
import {
  ElMessage,
  ElMessageBox,
  ElInput,
  ElRadioGroup,
  ElRadioButton,
  ElEmpty,
  ElButton,
  ElIcon
} from 'element-plus'
import { Plus, Search, Grid, SuccessFilled, EditPen } from '@element-plus/icons-vue'
import { getAppListApi, delAppApi, type AppForm } from '@/api/llm/app'
import AppCard from './components/AppCard.vue'

const router = useRouter()

const apps = ref<AppForm[]>([])
const loading = ref(false)
const searchKeyword = ref('')
const filterStatus = ref('all')

// 统计数据
const publishedCount = computed(() => {
  return apps.value.filter((app) => app.status === 'published').length
})

const draftCount = computed(() => {
  return apps.value.filter((app) => app.status === 'draft').length
})

// 过滤后的应用列表
const filteredApps = computed(() => {
  return apps.value.filter((app) => {
    if (searchKeyword.value) {
      const keyword = searchKeyword.value.toLowerCase()
      const matchName = app.name.toLowerCase().includes(keyword)
      const matchDesc = app.description?.toLowerCase().includes(keyword)
      if (!matchName && !matchDesc) {
        return false
      }
    }

    if (filterStatus.value !== 'all') {
      if (app.status !== filterStatus.value) {
        return false
      }
    }

    return true
  })
})

// 加载应用列表
const loadApps = async () => {
  loading.value = true
  try {
    const res = await getAppListApi({})
    if (res.code === 200) {
      apps.value = res.data || []
    }
  } catch (error: any) {
    ElMessage.error(error.message || '加载应用列表失败')
  } finally {
    loading.value = false
  }
}

// 进入应用
const handleEnterApp = (appId: number) => {
  router.push(`/llm/apps/${appId}/chat`)
}

// 创建应用
const handleCreateApp = () => {
  router.push('/llm/app/create')
}

// 编辑应用
const handleEditApp = (appId: number) => {
  router.push(`/llm/app/${appId}/edit`)
}

// 删除应用
const handleDeleteApp = async (appId: number) => {
  try {
    await ElMessageBox.confirm('确定要删除这个应用吗？删除后无法恢复。', '确认删除', {
      confirmButtonText: '确定',
      cancelButtonText: '取消',
      type: 'warning'
    })

    const res = await delAppApi({ ids: [appId] })
    if (res.code === 200) {
      ElMessage.success('删除成功')
      await loadApps()
    }
  } catch (error: any) {
    if (error !== 'cancel') {
      ElMessage.error(error.message || '删除失败')
    }
  }
}

onMounted(() => {
  loadApps()
})
</script>

<style scoped lang="scss">
.app-list-page {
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
          background: linear-gradient(135deg, #f59e0b 0%, #d97706 100%);
          display: flex;
          align-items: center;
          justify-content: center;
          box-shadow: 0 8px 16px rgba(245, 158, 11, 0.25);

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
          background: linear-gradient(135deg, #f59e0b 0%, #d97706 100%);
          border: none;
          box-shadow: 0 4px 12px rgba(245, 158, 11, 0.25);
          transition: all 0.3s ease;

          &:hover {
            transform: translateY(-2px);
            box-shadow: 0 6px 16px rgba(245, 158, 11, 0.35);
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

          &.apps {
            background: linear-gradient(135deg, #f59e0b 0%, #d97706 100%);
          }

          &.published {
            background: linear-gradient(135deg, #10b981 0%, #059669 100%);
          }

          &.draft {
            background: linear-gradient(135deg, #6366f1 0%, #4f46e5 100%);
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
            border-color: #f59e0b;
            box-shadow: 0 4px 12px rgba(245, 158, 11, 0.15);
          }
        }
      }
    }

    .filter-group {
      .status-tabs {
        :deep(.el-radio-button__inner) {
          border-radius: 8px;
          border: 1px solid #e5e7eb;
          padding: 10px 20px;
        }

        :deep(.el-radio-button__original-radio:checked + .el-radio-button__inner) {
          background: linear-gradient(135deg, #f59e0b 0%, #d97706 100%);
          border-color: transparent;
          box-shadow: none;
        }
      }
    }
  }

  .app-content {
    padding: 0 40px 40px;

    .app-grid {
      display: grid;
      grid-template-columns: repeat(auto-fill, minmax(320px, 1fr));
      gap: 24px;

      .create-card {
        background: linear-gradient(135deg, #f59e0b15 0%, #d9770615 100%);
        border: 2px dashed #cbd5e1;
        border-radius: 16px;
        min-height: 200px;
        cursor: pointer;
        transition: all 0.3s cubic-bezier(0.4, 0, 0.2, 1);
        display: flex;
        align-items: center;
        justify-content: center;

        &:hover {
          border-color: #f59e0b;
          background: linear-gradient(135deg, #f59e0b25 0%, #d9770625 100%);
          transform: translateY(-4px);
          box-shadow: 0 12px 24px rgba(245, 158, 11, 0.15);

          .create-icon-bg {
            background: linear-gradient(135deg, #f59e0b 0%, #d97706 100%);
            transform: scale(1.1) rotate(5deg);

            .create-icon {
              color: #ffffff;
            }
          }

          .create-title {
            color: #f59e0b;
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

  .empty-state {
    padding: 60px 40px;
  }
}

@media (max-width: 767px) {
  .app-list-page {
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
        overflow-x: auto;
      }
    }

    .app-content {
      padding: 0 20px 20px;

      .app-grid {
        grid-template-columns: 1fr;
        gap: 16px;
      }
    }
  }
}
</style>
