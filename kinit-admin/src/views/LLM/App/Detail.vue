<template>
  <div class="app-detail-page">
    <ContentWrap v-loading="loading && !isCreateMode">
      <!-- 创建模式 -->
      <template v-if="isCreateMode">
        <div class="detail-header">
          <h1 class="app-name">新建应用</h1>
        </div>
        <el-tabs v-model="activeTab" class="detail-tabs">
          <el-tab-pane label="配置" name="configuration">
            <Configuration :app-detail="null" :app-id="''" @refresh="handleCreateSuccess" />
          </el-tab-pane>
        </el-tabs>
      </template>

      <!-- 编辑模式 -->
      <template v-else>
        <!-- 顶部栏 -->
        <div class="detail-header">
          <div class="header-left">
            <div class="app-icon-wrapper">
              <div class="app-icon" :style="getIconStyle()">
                <img v-if="appDetail?.icon" :src="appDetail.icon" :alt="appDetail.name" />
                <span v-else-if="appDetail?.icon_emoji" class="icon-emoji">{{
                  appDetail.icon_emoji
                }}</span>
                <el-icon v-else :size="32"><Grid /></el-icon>
              </div>
            </div>
            <div class="app-title-section">
              <div class="app-name-row">
                <h1 class="app-name" v-if="!isEditingName">{{ appDetail?.name || '加载中...' }}</h1>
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
                  v-if="!isEditingName"
                  link
                  type="primary"
                  @click="startEditName"
                  class="edit-name-btn"
                >
                  <el-icon><Edit /></el-icon>
                </el-button>
              </div>
              <div class="app-meta">
                <el-tag :type="getModeTagType(appDetail?.mode)" size="small" class="meta-tag">
                  {{ getModeText(appDetail?.mode) }}
                </el-tag>
                <el-tag :type="getStatusTagType(appDetail?.status)" size="small" class="meta-tag">
                  {{ getStatusText(appDetail?.status) }}
                </el-tag>
                <span class="meta-text" v-if="appDetail?.author_name">
                  创建者：{{ appDetail.author_name }}
                </span>
              </div>
            </div>
          </div>
          <div class="header-right">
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
            <el-button type="danger" @click="handleDelete" class="action-btn">
              <el-icon><Delete /></el-icon>
              <span>删除</span>
            </el-button>
          </div>
        </div>

        <!-- 标签页导航 -->
        <el-tabs v-model="activeTab" class="detail-tabs">
          <el-tab-pane label="概览" name="overview">
            <Overview :app-detail="appDetail" />
          </el-tab-pane>
          <el-tab-pane label="配置" name="configuration">
            <Configuration :app-detail="appDetail" :app-id="appId!" @refresh="fetchAppDetail" />
          </el-tab-pane>
          <!-- 未来扩展 -->
          <!-- <el-tab-pane label="对话" name="chat" :disabled="appDetail?.status !== 'published'">
            <ChatTest :app-id="appId" />
          </el-tab-pane> -->
        </el-tabs>
      </template>
    </ContentWrap>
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
import { Grid, Edit, MoreFilled, Delete, Upload, Box } from '@element-plus/icons-vue'
import { ContentWrap } from '@/components/ContentWrap'
import { getAppApi, putAppApi, publishAppApi, archiveAppApi, delAppApi } from '@/api/llm/app'
import Overview from './components/Overview.vue'
import Configuration from './components/Configuration.vue'

defineOptions({
  name: 'LLMAppDetail'
})

const route = useRoute()
const router = useRouter()

const appId = computed(() => route.params.id as string | undefined)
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
  // 创建模式下不需要获取详情
  if (isCreateMode.value || !appId.value) return
  loading.value = true
  try {
    const res = await getAppApi(parseInt(appId.value))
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
    const res = await publishAppApi(appId.value)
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
    const res = await archiveAppApi(appId.value)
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
    const res = await delAppApi({ ids: [appId.value] })
    if (res.code === 200) {
      ElMessage.success('删除成功')
      router.push('/llm/app')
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
  const background = appDetail.value?.icon_background || '#3b82f6'
  return {
    backgroundColor: background
  }
}

const getModeTagType = (mode?: string): string => {
  const typeMap: Record<string, 'primary' | 'success' | 'warning' | 'info'> = {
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

const getStatusTagType = (status?: string): string => {
  const typeMap: Record<string, 'primary' | 'success' | 'warning' | 'info'> = {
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
    activeTab.value = 'overview' // 编辑模式默认显示概览
    fetchAppDetail()
  } else {
    activeTab.value = 'configuration' // 创建模式默认显示配置
  }
})
</script>

<style scoped lang="scss">
.app-detail-page {
  .detail-header {
    display: flex;
    align-items: center;
    justify-content: space-between;
    padding: 24px 0;
    border-bottom: 1px solid var(--border-light, #e5e7eb);
    margin-bottom: 24px;

    .header-left {
      display: flex;
      align-items: center;
      gap: 16px;
      flex: 1;

      .app-icon-wrapper {
        flex-shrink: 0;

        .app-icon {
          width: 64px;
          height: 64px;
          border-radius: 12px;
          display: flex;
          align-items: center;
          justify-content: center;
          overflow: hidden;
          background: var(--color-primary-light-9, #dbeafe);

          img {
            width: 100%;
            height: 100%;
            object-fit: cover;
          }

          .icon-emoji {
            font-size: 36px;
            line-height: 1;
          }
        }
      }

      .app-title-section {
        flex: 1;
        min-width: 0;

        .app-name-row {
          display: flex;
          align-items: center;
          gap: 12px;
          margin-bottom: 8px;

          .app-name {
            font-size: 24px;
            font-weight: 600;
            color: var(--text-primary, #111827);
            margin: 0;
            line-height: 32px;
          }

          .name-input {
            max-width: 400px;
          }

          .edit-name-btn {
            padding: 4px;
          }
        }

        .app-meta {
          display: flex;
          align-items: center;
          gap: 8px;

          .meta-tag {
            font-size: 12px;
          }

          .meta-text {
            font-size: 12px;
            color: var(--text-tertiary, #9ca3af);
          }
        }
      }
    }

    .header-right {
      display: flex;
      align-items: center;
      gap: 10px;
      flex-shrink: 0;

      .action-btn {
        display: inline-flex;
        align-items: center;
        gap: 6px;
        font-weight: 500;
        padding: 10px 20px;
        border-radius: 8px;
        transition: all 0.3s ease;
        box-shadow: 0 2px 4px rgba(0, 0, 0, 0.08);

        &:hover {
          transform: translateY(-2px);
          box-shadow: 0 4px 8px rgba(0, 0, 0, 0.12);
        }

        &:active {
          transform: translateY(0);
          box-shadow: 0 2px 4px rgba(0, 0, 0, 0.08);
        }

        .el-icon {
          font-size: 16px;
        }
      }
    }
  }

  .detail-tabs {
    :deep(.el-tabs__header) {
      margin-bottom: 24px;
    }
  }
}
</style>
