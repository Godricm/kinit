<template>
  <ContentWrap>
    <!-- 头部 -->
    <div class="app-list-header">
      <h2 class="page-title">我的应用</h2>
      <BaseButton type="primary" @click="handleCreateApp">
        <Icon icon="mdi:plus" />
        新建应用
      </BaseButton>
    </div>

    <!-- 搜索和筛选 -->
    <div class="app-list-toolbar">
      <ElInput v-model="searchKeyword" placeholder="搜索应用..." clearable style="width: 300px">
        <template #prefix>
          <Icon icon="mdi:magnify" />
        </template>
      </ElInput>

      <ElRadioGroup v-model="filterStatus" class="filter-tabs">
        <ElRadioButton :label="'all'">全部</ElRadioButton>
        <ElRadioButton :label="'published'">已发布</ElRadioButton>
        <ElRadioButton :label="'draft'">草稿</ElRadioButton>
        <ElRadioButton :label="'archived'">已归档</ElRadioButton>
      </ElRadioGroup>
    </div>

    <!-- 应用网格 -->
    <div v-loading="loading" class="app-grid">
      <AppCard
        v-for="app in filteredApps"
        :key="app.id"
        :app="app"
        @enter="handleEnterApp"
        @edit="handleEditApp"
        @delete="handleDeleteApp"
      />

      <!-- 新建应用卡片 -->
      <CreateAppCard @click="handleCreateApp" />
    </div>

    <!-- 空状态 -->
    <ElEmpty v-if="!loading && filteredApps.length === 0" description="暂无应用">
      <BaseButton type="primary" @click="handleCreateApp">创建第一个应用</BaseButton>
    </ElEmpty>
  </ContentWrap>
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
  ElEmpty
} from 'element-plus'
import { ContentWrap } from '@/components/ContentWrap'
import { getAppListApi, delAppApi, type AppForm } from '@/api/llm/app'
import AppCard from './components/AppCard.vue'
import CreateAppCard from './components/CreateAppCard.vue'

const router = useRouter()

const apps = ref<AppForm[]>([])
const loading = ref(false)
const searchKeyword = ref('')
const filterStatus = ref('all')

// 过滤后的应用列表
const filteredApps = computed(() => {
  return apps.value.filter((app) => {
    // 搜索过滤
    if (searchKeyword.value) {
      const keyword = searchKeyword.value.toLowerCase()
      const matchName = app.name.toLowerCase().includes(keyword)
      const matchDesc = app.description?.toLowerCase().includes(keyword)
      if (!matchName && !matchDesc) {
        return false
      }
    }

    // 状态过滤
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

<style scoped lang="less">
.app-list-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 24px;

  .page-title {
    margin: 0;
    font-size: 24px;
    font-weight: 600;
    color: var(--el-text-color-primary);
  }
}

.app-list-toolbar {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 24px;

  .filter-tabs {
    display: flex;
    gap: 8px;
  }
}

.app-grid {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(320px, 1fr));
  gap: 20px;
  margin-bottom: 24px;
}
</style>
