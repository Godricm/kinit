<template>
  <div class="workflow-list">
    <!-- 工具栏 -->
    <div class="toolbar">
      <el-button type="primary" @click="handleCreate">
        <el-icon><Plus /></el-icon>
        新建工作流
      </el-button>
      <el-button @click="handleRefresh">
        <el-icon><Refresh /></el-icon>
        刷新
      </el-button>
    </div>

    <!-- 工作流卡片列表 -->
    <div class="workflow-grid">
      <div
        v-for="workflow in workflows"
        :key="workflow.id"
        class="workflow-card"
        @click="handleEdit(workflow)"
      >
        <div class="card-header">
          <div class="card-icon">
            <el-icon :size="32">
              <component :is="workflow.icon || 'Operation'" />
            </el-icon>
          </div>
          <div class="card-info">
            <div class="card-title">{{ workflow.name }}</div>
            <div class="card-desc">{{ workflow.description || '暂无描述' }}</div>
          </div>
          <el-dropdown @command="(cmd: string) => handleCommand(cmd, workflow)">
            <el-button text @click.stop>
              <el-icon><MoreFilled /></el-icon>
            </el-button>
            <template #dropdown>
              <el-dropdown-menu>
                <el-dropdown-item command="edit">编辑</el-dropdown-item>
                <el-dropdown-item command="run" :disabled="workflow.current_version === 0">
                  运行
                </el-dropdown-item>
                <el-dropdown-item command="delete" divided>删除</el-dropdown-item>
              </el-dropdown-menu>
            </template>
          </el-dropdown>
        </div>
        <div class="card-footer">
          <el-tag :type="getStatusType(workflow.status)" size="small">
            {{ getStatusText(workflow.status) }}
          </el-tag>
          <span class="version" v-if="workflow.current_version > 0">
            v{{ workflow.current_version }}
          </span>
          <span class="time">{{ formatTime(workflow.update_datetime) }}</span>
        </div>
      </div>

      <!-- 空状态 -->
      <div v-if="!loading && workflows.length === 0" class="empty-state">
        <el-empty description="暂无工作流">
          <el-button type="primary" @click="handleCreate">新建工作流</el-button>
        </el-empty>
      </div>
    </div>

    <!-- 创建弹窗 -->
    <el-dialog v-model="createDialogVisible" title="新建工作流" width="500px">
      <el-form :model="createForm" label-width="80px">
        <el-form-item label="名称" required>
          <el-input v-model="createForm.name" placeholder="请输入工作流名称" />
        </el-form-item>
        <el-form-item label="描述">
          <el-input
            v-model="createForm.description"
            type="textarea"
            :rows="3"
            placeholder="请输入工作流描述"
          />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="createDialogVisible = false">取消</el-button>
        <el-button type="primary" @click="confirmCreate" :loading="creating">创建</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup lang="ts">
import { ref, onMounted } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage, ElMessageBox } from 'element-plus'
import { Plus, Refresh, MoreFilled, Operation } from '@element-plus/icons-vue'
import {
  getWorkflowListApi,
  createWorkflowApi,
  deleteWorkflowApi,
  type Workflow
} from '@/api/workflow'

const router = useRouter()

const workflows = ref<Workflow[]>([])
const loading = ref(false)
const createDialogVisible = ref(false)
const creating = ref(false)

const createForm = ref({
  name: '',
  description: ''
})

// 加载工作流列表
const loadWorkflows = async () => {
  loading.value = true
  try {
    const res = await getWorkflowListApi({ page: 1, limit: 100 })
    if (res.code === 200) {
      workflows.value = res.data || []
    }
  } catch (error) {
    console.error('加载工作流失败:', error)
  } finally {
    loading.value = false
  }
}

// 创建工作流
const handleCreate = () => {
  createForm.value = { name: '', description: '' }
  createDialogVisible.value = true
}

const confirmCreate = async () => {
  if (!createForm.value.name.trim()) {
    ElMessage.warning('请输入工作流名称')
    return
  }

  creating.value = true
  try {
    const res = await createWorkflowApi({
      name: createForm.value.name.trim(),
      description: createForm.value.description.trim()
    })
    if (res.code === 200) {
      ElMessage.success('创建成功')
      createDialogVisible.value = false
      // 跳转到编辑页面
      router.push(`/workflow/${res.data.id}/edit`)
    }
  } catch (error) {
    ElMessage.error('创建失败')
  } finally {
    creating.value = false
  }
}

// 编辑工作流
const handleEdit = (workflow: Workflow) => {
  router.push(`/workflow/${workflow.id}/edit`)
}

// 刷新
const handleRefresh = () => {
  loadWorkflows()
}

// 下拉菜单命令
const handleCommand = async (command: string, workflow: Workflow) => {
  if (command === 'edit') {
    handleEdit(workflow)
  } else if (command === 'run') {
    router.push(`/workflow/${workflow.id}/run`)
  } else if (command === 'delete') {
    try {
      await ElMessageBox.confirm('确定要删除这个工作流吗？', '删除确认', {
        type: 'warning'
      })
      const res = await deleteWorkflowApi(workflow.id)
      if (res.code === 200) {
        ElMessage.success('删除成功')
        loadWorkflows()
      }
    } catch {
      // 取消删除
    }
  }
}

// 状态类型
const getStatusType = (status: string) => {
  const types: Record<string, string> = {
    draft: 'info',
    published: 'success',
    archived: 'warning'
  }
  return types[status] || 'info'
}

// 状态文本
const getStatusText = (status: string) => {
  const texts: Record<string, string> = {
    draft: '草稿',
    published: '已发布',
    archived: '已归档'
  }
  return texts[status] || status
}

// 格式化时间
const formatTime = (time: string) => {
  if (!time) return ''
  const date = new Date(time)
  return date.toLocaleString('zh-CN', {
    month: '2-digit',
    day: '2-digit',
    hour: '2-digit',
    minute: '2-digit'
  })
}

onMounted(() => {
  loadWorkflows()
})
</script>

<style scoped lang="scss">
.workflow-list {
  padding: 20px;
}

.toolbar {
  margin-bottom: 20px;
  display: flex;
  gap: 10px;
}

.workflow-grid {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(300px, 1fr));
  gap: 16px;
}

.workflow-card {
  background: var(--el-bg-color);
  border: 1px solid var(--el-border-color-light);
  border-radius: 8px;
  padding: 16px;
  cursor: pointer;
  transition: all 0.2s;

  &:hover {
    border-color: var(--el-color-primary);
    box-shadow: 0 2px 12px rgba(0, 0, 0, 0.1);
  }
}

.card-header {
  display: flex;
  align-items: flex-start;
  gap: 12px;
}

.card-icon {
  width: 48px;
  height: 48px;
  background: var(--el-color-primary-light-9);
  border-radius: 8px;
  display: flex;
  align-items: center;
  justify-content: center;
  color: var(--el-color-primary);
  flex-shrink: 0;
}

.card-info {
  flex: 1;
  min-width: 0;
}

.card-title {
  font-size: 16px;
  font-weight: 600;
  color: var(--el-text-color-primary);
  margin-bottom: 4px;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.card-desc {
  font-size: 13px;
  color: var(--el-text-color-secondary);
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.card-footer {
  margin-top: 16px;
  display: flex;
  align-items: center;
  gap: 8px;

  .version {
    font-size: 12px;
    color: var(--el-text-color-secondary);
  }

  .time {
    font-size: 12px;
    color: var(--el-text-color-placeholder);
    margin-left: auto;
  }
}

.empty-state {
  grid-column: 1 / -1;
  padding: 60px 0;
}
</style>

