<template>
  <div class="app-detail-page">
    <!-- 顶部导航栏 -->
    <div class="page-header">
      <div class="header-top">
        <div class="header-left">
          <div class="icon-wrapper" :style="getIconStyle()">
            <img
              v-if="appDetail?.icon"
              :src="appDetail.icon"
              :alt="appDetail.name"
              class="app-img"
            />
            <span v-else-if="appDetail?.icon_emoji" class="icon-emoji">
              {{ appDetail.icon_emoji }}
            </span>
            <el-icon v-else class="page-icon"><Grid /></el-icon>
          </div>
          <div class="title-group">
            <div class="title-row">
              <h1 class="page-title" v-if="!isEditingName">
                {{ isCreateMode ? '新建应用' : appDetail?.name || '加载中...' }}
              </h1>
              <el-input
                v-else
                v-model="editingName"
                ref="nameInputRef"
                @blur="handleSaveName"
                @keyup.enter="handleSaveName"
                @keyup.esc="cancelEditName"
                class="name-input"
                size="large"
              />
              <el-button
                v-if="!isCreateMode && !isEditingName"
                link
                type="primary"
                @click="startEditName"
                class="edit-name-btn"
              >
                <el-icon><Edit /></el-icon>
              </el-button>
            </div>
            <div class="meta-row" v-if="!isCreateMode && appDetail">
              <el-tag :type="getModeTagType(appDetail?.mode)" size="small" effect="light">
                {{ getModeText(appDetail?.mode) }}
              </el-tag>
              <el-tag :type="getStatusTagType(appDetail?.status)" size="small" effect="light">
                {{ getStatusText(appDetail?.status) }}
              </el-tag>
              <span class="meta-text" v-if="appDetail?.author_name">
                <el-icon><User /></el-icon>
                {{ appDetail.author_name }}
              </span>
            </div>
          </div>
        </div>
        <div class="header-actions" v-if="!isCreateMode">
          <el-button
            v-if="appDetail?.status === 'draft'"
            type="success"
            @click="handlePublish"
            :loading="publishLoading"
            class="action-btn"
          >
            <el-icon><Upload /></el-icon>
            <span>发布</span>
          </el-button>
          <el-button
            v-if="appDetail?.status === 'published'"
            type="warning"
            @click="handleArchive"
            :loading="archiveLoading"
            class="action-btn"
          >
            <el-icon><Box /></el-icon>
            <span>归档</span>
          </el-button>
          <el-button type="danger" @click="handleDelete" class="action-btn delete-btn">
            <el-icon><Delete /></el-icon>
            <span>删除</span>
          </el-button>
        </div>
      </div>
    </div>

    <!-- 内容区域 -->
    <div class="content-wrapper" v-loading="loading && !isCreateMode">
      <el-tabs v-model="activeTab" class="detail-tabs">
        <el-tab-pane v-if="!isCreateMode" label="概览" name="overview">
          <Overview :app-detail="appDetail" />
        </el-tab-pane>
        <el-tab-pane label="配置" name="configuration">
          <Configuration
            :app-detail="isCreateMode ? null : appDetail"
            :app-id="isCreateMode ? '' : appId!"
            @refresh="isCreateMode ? handleCreateSuccess() : fetchAppDetail()"
          />
        </el-tab-pane>
      </el-tabs>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, computed, onMounted, nextTick } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import {
  ElMessage,
  ElMessageBox,
  ElIcon,
  ElButton,
  ElTag,
  ElTabs,
  ElTabPane,
  ElInput
} from 'element-plus'
import { Grid, Edit, Delete, Upload, Box, User } from '@element-plus/icons-vue'
import { getAppApi, putAppApi, publishAppApi, archiveAppApi, delAppApi } from '@/api/llm/app'
import Overview from './components/Overview.vue'
import Configuration from './components/Configuration.vue'

defineOptions({
  name: 'LLMAppDetail'
})

const route = useRoute()
const router = useRouter()

const appId = computed(() => {
  const id = route.params.id
  return id ? Number(id) : undefined
})
const isCreateMode = computed(() => route.path === '/llm/app/create' || !appId.value)
const loading = ref(false)
const publishLoading = ref(false)
const archiveLoading = ref(false)
const appDetail = ref<any>(null)
const activeTab = ref('configuration')

// 编辑名称相关
const isEditingName = ref(false)
const editingName = ref('')
const nameInputRef = ref()

const startEditName = () => {
  isEditingName.value = true
  editingName.value = appDetail.value?.name || ''
  nextTick(() => {
    nameInputRef.value?.focus()
  })
}

const handleSaveName = async () => {
  if (!editingName.value.trim()) {
    ElMessage.warning('应用名称不能为空')
    return
  }
  if (editingName.value === appDetail.value?.name) {
    isEditingName.value = false
    return
  }

  try {
    const res = await putAppApi({
      id: appDetail.value.id,
      name: editingName.value.trim()
    })
    if (res.code === 200) {
      ElMessage.success('名称修改成功')
      appDetail.value.name = editingName.value.trim()
      isEditingName.value = false
    } else {
      ElMessage.error(res.msg || '修改失败')
    }
  } catch (error: any) {
    ElMessage.error(error.message || '修改失败')
  }
}

const cancelEditName = () => {
  isEditingName.value = false
  editingName.value = appDetail.value?.name || ''
}

// 获取应用详情
const fetchAppDetail = async () => {
  if (isCreateMode.value || !appId.value) return
  loading.value = true
  try {
    const res = await getAppApi(appId.value)
    if (res.code === 200) {
      appDetail.value = res.data
    } else {
      ElMessage.error(res.msg || '获取应用详情失败')
      router.push('/llm/apps')
    }
  } catch (error: any) {
    ElMessage.error(error.message || '获取应用详情失败')
    router.push('/llm/apps')
  } finally {
    loading.value = false
  }
}

// 发布应用
const handlePublish = async () => {
  try {
    await ElMessageBox.confirm('确定要发布该应用吗？发布后用户可以使用。', '确认发布', {
      confirmButtonText: '确定',
      cancelButtonText: '取消',
      type: 'info'
    })
    publishLoading.value = true
    const res = await publishAppApi(appId.value!)
    if (res.code === 200) {
      ElMessage.success('发布成功')
      await fetchAppDetail()
    } else {
      ElMessage.error(res.msg || '发布失败')
    }
  } catch (error: any) {
    if (error !== 'cancel') {
      ElMessage.error(error.message || '发布失败')
    }
  } finally {
    publishLoading.value = false
  }
}

// 归档应用
const handleArchive = async () => {
  try {
    await ElMessageBox.confirm('确定要归档该应用吗？归档后应用将不可用。', '确认归档', {
      confirmButtonText: '确定',
      cancelButtonText: '取消',
      type: 'warning'
    })
    archiveLoading.value = true
    const res = await archiveAppApi(appId.value!)
    if (res.code === 200) {
      ElMessage.success('归档成功')
      await fetchAppDetail()
    } else {
      ElMessage.error(res.msg || '归档失败')
    }
  } catch (error: any) {
    if (error !== 'cancel') {
      ElMessage.error(error.message || '归档失败')
    }
  } finally {
    archiveLoading.value = false
  }
}

// 删除应用
const handleDelete = async () => {
  try {
    await ElMessageBox.confirm(
      `确定要删除应用"${appDetail.value?.name}"吗？删除后无法恢复。`,
      '确认删除',
      {
        confirmButtonText: '确定',
        cancelButtonText: '取消',
        type: 'warning'
      }
    )
    const res = await delAppApi({ ids: [appId.value!] })
    if (res.code === 200) {
      ElMessage.success('删除成功')
      router.push('/llm/apps')
    } else {
      ElMessage.error(res.msg || '删除失败')
    }
  } catch (error: any) {
    if (error !== 'cancel') {
      ElMessage.error(error.message || '删除失败')
    }
  }
}

// 工具函数
const getIconStyle = () => {
  if (isCreateMode.value) {
    return { background: 'linear-gradient(135deg, #f59e0b 0%, #d97706 100%)' }
  }
  const background = appDetail.value?.icon_background || '#f59e0b'
  return { backgroundColor: background }
}

type ElTagType = 'primary' | 'success' | 'warning' | 'info' | 'danger'

const getModeTagType = (mode?: string): ElTagType => {
  const typeMap: Record<string, ElTagType> = {
    chat: 'primary',
    completion: 'success',
    agent: 'warning',
    workflow: 'info'
  }
  return typeMap[mode || ''] || 'info'
}

const getModeText = (mode?: string): string => {
  const textMap: Record<string, string> = {
    chat: '对话',
    completion: '补全',
    agent: '智能体',
    workflow: '工作流'
  }
  return textMap[mode || ''] || mode || ''
}

const getStatusTagType = (status?: string): ElTagType => {
  const typeMap: Record<string, ElTagType> = {
    draft: 'info',
    published: 'success',
    archived: 'warning'
  }
  return typeMap[status || ''] || 'info'
}

const getStatusText = (status?: string): string => {
  const textMap: Record<string, string> = {
    draft: '草稿',
    published: '已发布',
    archived: '已归档'
  }
  return textMap[status || ''] || status || ''
}

// 创建成功后的处理
const handleCreateSuccess = () => {
  ElMessage.success('应用创建成功')
  router.push('/llm/apps')
}

onMounted(() => {
  if (!isCreateMode.value) {
    activeTab.value = 'overview'
    fetchAppDetail()
  } else {
    activeTab.value = 'configuration'
  }
})
</script>

<style scoped lang="scss">
.app-detail-page {
  min-height: 100vh;
  background: linear-gradient(180deg, #f8f9fb 0%, #ffffff 100%);

  .page-header {
    background: #ffffff;
    border-bottom: 1px solid #e5e7eb;
    padding: 32px 40px;

    .header-top {
      display: flex;
      justify-content: space-between;
      align-items: center;

      .header-left {
        display: flex;
        align-items: center;
        gap: 20px;

        .icon-wrapper {
          width: 64px;
          height: 64px;
          border-radius: 16px;
          background: linear-gradient(135deg, #f59e0b 0%, #d97706 100%);
          display: flex;
          align-items: center;
          justify-content: center;
          box-shadow: 0 8px 16px rgba(245, 158, 11, 0.25);
          overflow: hidden;

          .page-icon {
            font-size: 32px;
            color: #ffffff;
          }

          .app-img {
            width: 100%;
            height: 100%;
            object-fit: cover;
          }

          .icon-emoji {
            font-size: 36px;
            line-height: 1;
          }
        }

        .title-group {
          .title-row {
            display: flex;
            align-items: center;
            gap: 12px;
            margin-bottom: 8px;

            .page-title {
              font-size: 28px;
              font-weight: 700;
              color: #111827;
              margin: 0;
              letter-spacing: -0.5px;
            }

            .name-input {
              max-width: 400px;
              font-size: 24px;
            }

            .edit-name-btn {
              padding: 4px 8px;
              color: #9ca3af;

              &:hover {
                color: #f59e0b;
              }
            }
          }

          .meta-row {
            display: flex;
            align-items: center;
            gap: 10px;

            .el-tag {
              font-size: 12px;
            }

            .meta-text {
              display: flex;
              align-items: center;
              gap: 4px;
              font-size: 13px;
              color: #6b7280;

              .el-icon {
                font-size: 14px;
              }
            }
          }
        }
      }

      .header-actions {
        display: flex;
        align-items: center;
        gap: 12px;

        .action-btn {
          display: inline-flex;
          align-items: center;
          gap: 6px;
          height: 40px;
          padding: 0 20px;
          border-radius: 10px;
          font-weight: 500;
          transition: all 0.3s ease;

          &:hover {
            transform: translateY(-2px);
          }

          .el-icon {
            font-size: 16px;
          }
        }

        .delete-btn {
          background: transparent;
          border: 1px solid #fecaca;
          color: #ef4444;

          &:hover {
            background: #fef2f2;
            border-color: #ef4444;
          }
        }
      }
    }
  }

  .content-wrapper {
    padding: 32px 40px;

    .detail-tabs {
      :deep(.el-tabs__header) {
        margin-bottom: 24px;
        background: #ffffff;
        border-radius: 12px;
        padding: 4px;
        border: 1px solid #e5e7eb;
      }

      :deep(.el-tabs__nav-wrap::after) {
        display: none;
      }

      :deep(.el-tabs__active-bar) {
        display: none;
      }

      :deep(.el-tabs__item) {
        padding: 12px 24px;
        margin: 0 4px;
        border-radius: 8px;
        font-weight: 500;
        color: #6b7280;
        transition: all 0.3s ease;

        &:hover {
          color: #f59e0b;
          background: #fffbeb;
        }

        &.is-active {
          color: #ffffff;
          background: linear-gradient(135deg, #f59e0b 0%, #d97706 100%);
        }
      }
    }
  }
}

@media (max-width: 767px) {
  .app-detail-page {
    .page-header {
      padding: 20px;

      .header-top {
        flex-direction: column;
        gap: 20px;
        align-items: flex-start;

        .header-left {
          gap: 16px;

          .icon-wrapper {
            width: 56px;
            height: 56px;

            .page-icon {
              font-size: 28px;
            }
          }

          .title-group {
            .title-row {
              .page-title {
                font-size: 22px;
              }
            }
          }
        }

        .header-actions {
          width: 100%;

          .action-btn {
            flex: 1;
          }
        }
      }
    }

    .content-wrapper {
      padding: 20px;
    }
  }
}
</style>
