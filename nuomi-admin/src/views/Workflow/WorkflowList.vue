<template>
  <ContentWrap>
    <!-- 搜索栏 -->
    <div class="search-bar">
      <el-input
        v-model="searchName"
        placeholder="搜索工作流名称"
        :prefix-icon="Search"
        clearable
        style="width: 240px"
        @keyup.enter="handleSearch"
      />
      <el-select v-model="searchStatus" placeholder="状态" clearable style="width: 120px">
        <el-option label="草稿" value="draft" />
        <el-option label="已发布" value="published" />
        <el-option label="已归档" value="archived" />
      </el-select>
      <el-button type="primary" @click="handleSearch">搜索</el-button>
      <el-button type="primary" :icon="Plus" @click="handleCreate">新建工作流</el-button>
    </div>

    <!-- 工作流列表 -->
    <el-table :data="workflows" v-loading="loading" style="width: 100%">
      <el-table-column prop="id" label="ID" width="80" />
      <el-table-column prop="name" label="名称" min-width="200">
        <template #default="{ row }">
          <el-link type="primary" @click="handleEdit(row)">{{ row.name }}</el-link>
        </template>
      </el-table-column>
      <el-table-column prop="description" label="描述" min-width="200" show-overflow-tooltip />
      <el-table-column prop="status" label="状态" width="100">
        <template #default="{ row }">
          <el-tag :type="getStatusType(row.status)">{{ getStatusText(row.status) }}</el-tag>
        </template>
      </el-table-column>
      <el-table-column prop="current_version" label="版本" width="100">
        <template #default="{ row }">
          {{ row.current_version || '-' }}
        </template>
      </el-table-column>
      <el-table-column prop="updated_at" label="更新时间" width="180">
        <template #default="{ row }">
          {{ formatTime(row.updated_at) }}
        </template>
      </el-table-column>
      <el-table-column label="操作" width="240" fixed="right">
        <template #default="{ row }">
          <el-button link type="primary" @click="handleEdit(row)">编辑</el-button>
          <el-button link type="success" @click="handleRun(row)" :disabled="row.status !== 'published'">
            运行
          </el-button>
          <el-button link type="info" @click="handleVersions(row)">版本</el-button>
          <el-button link type="danger" @click="handleDelete(row)">删除</el-button>
        </template>
      </el-table-column>
    </el-table>

    <!-- 分页 -->
    <div class="pagination-wrapper">
      <el-pagination
        v-model:current-page="page"
        v-model:page-size="pageSize"
        :total="total"
        :page-sizes="[10, 20, 50, 100]"
        layout="total, sizes, prev, pager, next, jumper"
        @size-change="loadWorkflows"
        @current-change="loadWorkflows"
      />
    </div>

    <!-- 版本历史对话框 -->
    <el-dialog v-model="versionDialogVisible" title="版本历史" width="700px">
      <el-table :data="versions" v-loading="versionsLoading">
        <el-table-column prop="version" label="版本" width="120" />
        <el-table-column prop="changelog" label="变更说明" />
        <el-table-column prop="created_at" label="发布时间" width="180">
          <template #default="{ row }">
            {{ formatTime(row.created_at) }}
          </template>
        </el-table-column>
        <el-table-column label="操作" width="120">
          <template #default="{ row }">
            <el-button link type="primary" @click="handleRollback(row)">回滚</el-button>
          </template>
        </el-table-column>
      </el-table>
    </el-dialog>
  </ContentWrap>
</template>

<script setup lang="ts">
import { ref, onMounted } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage, ElMessageBox } from 'element-plus'
import { Search, Plus } from '@element-plus/icons-vue'
import { ContentWrap } from '@/components/ContentWrap'

import {
  getWorkflowsApi,
  deleteWorkflowApi,
  getWorkflowVersionsApi,
  rollbackWorkflowApi,
  type Workflow,
  type WorkflowVersion
} from '@/api/workflow'

const router = useRouter()

// 状态
const loading = ref(false)
const workflows = ref<Workflow[]>([])
const page = ref(1)
const pageSize = ref(20)
const total = ref(0)
const searchName = ref('')
const searchStatus = ref('')

// 版本相关
const versionDialogVisible = ref(false)
const versionsLoading = ref(false)
const versions = ref<WorkflowVersion[]>([])
const currentWorkflowId = ref<number | null>(null)

onMounted(() => {
  loadWorkflows()
})

const loadWorkflows = async () => {
  loading.value = true
  try {
    const res = await getWorkflowsApi({
      page: page.value,
      limit: pageSize.value,
      name: searchName.value || undefined,
      status: searchStatus.value || undefined
    })
    if (res.code === 200) {
      workflows.value = res.data || []
      total.value = res.total || 0
    }
  } catch (error) {
    console.error('加载工作流列表失败:', error)
  } finally {
    loading.value = false
  }
}

const handleSearch = () => {
  page.value = 1
  loadWorkflows()
}

const handleCreate = () => {
  router.push({ name: 'WorkflowEditor' })
}

const handleEdit = (row: Workflow) => {
  router.push({ name: 'WorkflowEditor', params: { id: row.id } })
}

const handleRun = (row: Workflow) => {
  router.push({ name: 'WorkflowEditor', params: { id: row.id } })
  // 实际上应该打开运行对话框，这里简化为跳转到编辑器
}

const handleVersions = async (row: Workflow) => {
  currentWorkflowId.value = row.id
  versionDialogVisible.value = true
  versionsLoading.value = true
  try {
    const res = await getWorkflowVersionsApi(row.id)
    if (res.code === 200) {
      versions.value = res.data || []
    }
  } catch (error) {
    console.error('加载版本历史失败:', error)
  } finally {
    versionsLoading.value = false
  }
}

const handleRollback = async (row: WorkflowVersion) => {
  if (!currentWorkflowId.value) return

  try {
    await ElMessageBox.confirm(`确定要回滚到版本 ${row.version} 吗？`, '提示', {
      confirmButtonText: '确定',
      cancelButtonText: '取消',
      type: 'warning'
    })

    const res = await rollbackWorkflowApi(currentWorkflowId.value, row.version)
    if (res.code === 200) {
      ElMessage.success(`已回滚到版本 ${row.version}`)
      versionDialogVisible.value = false
      loadWorkflows()
    }
  } catch (error) {
    if (error !== 'cancel') {
      ElMessage.error('回滚失败')
    }
  }
}

const handleDelete = async (row: Workflow) => {
  try {
    await ElMessageBox.confirm('确定要删除这个工作流吗？', '提示', {
      confirmButtonText: '确定',
      cancelButtonText: '取消',
      type: 'warning'
    })

    await deleteWorkflowApi(row.id)
    ElMessage.success('删除成功')
    loadWorkflows()
  } catch (error) {
    if (error !== 'cancel') {
      ElMessage.error('删除失败')
    }
  }
}

type ElTagType = 'primary' | 'success' | 'warning' | 'info' | 'danger'

const getStatusType = (status: string): ElTagType => {
  const types: Record<string, ElTagType> = {
    draft: 'warning',
    published: 'success',
    archived: 'info'
  }
  return types[status] || 'info'
}

const getStatusText = (status: string) => {
  const texts: Record<string, string> = {
    draft: '草稿',
    published: '已发布',
    archived: '已归档'
  }
  return texts[status] || status
}

const formatTime = (time?: string) => {
  if (!time) return '-'
  return new Date(time).toLocaleString('zh-CN')
}
</script>

<style scoped lang="scss">
.search-bar {
  display: flex;
  gap: 12px;
  margin-bottom: 16px;
}

.pagination-wrapper {
  display: flex;
  justify-content: flex-end;
  margin-top: 16px;
}
</style>
