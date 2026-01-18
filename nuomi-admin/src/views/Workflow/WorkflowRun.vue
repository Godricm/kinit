<template>
  <div class="workflow-run-page">
    <!-- 顶部信息 -->
    <div class="run-header">
      <div class="header-left">
        <el-button :icon="ArrowLeft" @click="goBack">返回</el-button>
        <div class="run-info">
          <h3>运行 #{{ runId }}</h3>
          <el-tag :type="getStatusType(runData?.status)">{{ getStatusText(runData?.status) }}</el-tag>
        </div>
      </div>
      <div class="header-right">
        <span v-if="runData?.started_at" class="time-info">
          开始: {{ formatTime(runData.started_at) }}
        </span>
        <span v-if="runData?.finished_at" class="time-info">
          结束: {{ formatTime(runData.finished_at) }}
        </span>
        <el-button
          v-if="runData?.status === 'running'"
          type="danger"
          @click="handleCancel"
          :loading="cancelling"
        >
          取消运行
        </el-button>
        <el-button @click="loadRunData">
          <el-icon><Refresh /></el-icon>
          刷新
        </el-button>
      </div>
    </div>

    <!-- 主内容区 -->
    <div class="run-main">
      <!-- 左侧节点执行列表 -->
      <div class="node-list-panel">
        <div class="panel-header">执行节点</div>
        <el-scrollbar class="node-list">
          <div
            v-for="node in nodeRuns"
            :key="node.id"
            class="node-run-item"
            :class="{ active: selectedNodeId === node.node_id }"
            @click="selectNode(node)"
          >
            <div class="node-status">
              <el-icon v-if="node.status === 'running'" class="is-loading"><Loading /></el-icon>
              <el-icon v-else-if="node.status === 'succeeded'" color="#67c23a"><CircleCheck /></el-icon>
              <el-icon v-else-if="node.status === 'failed'" color="#f56c6c"><CircleClose /></el-icon>
              <el-icon v-else-if="node.status === 'skipped'" color="#909399"><Remove /></el-icon>
              <el-icon v-else color="#c0c4cc"><Clock /></el-icon>
            </div>
            <div class="node-info">
              <span class="node-id">{{ node.node_id }}</span>
              <span class="node-type">{{ node.node_type }}</span>
            </div>
            <span v-if="node.elapsed_ms" class="node-time">{{ node.elapsed_ms }}ms</span>
          </div>
        </el-scrollbar>
      </div>

      <!-- 中间详情区 -->
      <div class="detail-panel">
        <template v-if="selectedNode">
          <div class="detail-header">
            <h4>{{ selectedNode.node_id }}</h4>
            <el-tag size="small" :type="getStatusType(selectedNode.status)">
              {{ getStatusText(selectedNode.status) }}
            </el-tag>
          </div>

          <el-tabs v-model="activeTab">
            <el-tab-pane label="输入" name="inputs">
              <div class="json-viewer">
                <pre>{{ formatJson(selectedNode.inputs) }}</pre>
              </div>
            </el-tab-pane>
            <el-tab-pane label="输出" name="outputs">
              <div class="json-viewer">
                <pre>{{ formatJson(selectedNode.outputs) }}</pre>
              </div>
            </el-tab-pane>
            <el-tab-pane v-if="selectedNode.error_message" label="错误" name="error">
              <div class="error-message">
                {{ selectedNode.error_message }}
              </div>
            </el-tab-pane>
          </el-tabs>
        </template>
        <el-empty v-else description="选择节点查看详情" />
      </div>

      <!-- 右侧总览 -->
      <div class="overview-panel">
        <div class="panel-header">运行总览</div>

        <div class="overview-section">
          <h5>输入</h5>
          <div class="json-viewer small">
            <pre>{{ formatJson(runData?.inputs) }}</pre>
          </div>
        </div>

        <div class="overview-section">
          <h5>输出</h5>
          <div class="json-viewer small">
            <pre>{{ formatJson(runData?.outputs) }}</pre>
          </div>
        </div>

        <div v-if="runData?.error_message" class="overview-section">
          <h5>错误信息</h5>
          <div class="error-message">
            {{ runData.error_message }}
          </div>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, onMounted, onUnmounted, computed } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import {
  ArrowLeft,
  Refresh,
  Loading,
  CircleCheck,
  CircleClose,
  Remove,
  Clock
} from '@element-plus/icons-vue'

import {
  getWorkflowRunApi,
  getWorkflowRunNodesApi,
  cancelWorkflowRunApi,
  type WorkflowRun,
  type WorkflowRunNode
} from '@/api/workflow'

const route = useRoute()
const router = useRouter()

const runId = computed(() => parseInt(route.params.runId as string))
const runData = ref<WorkflowRun | null>(null)
const nodeRuns = ref<WorkflowRunNode[]>([])
const selectedNodeId = ref<string | null>(null)
const activeTab = ref('inputs')
const cancelling = ref(false)

// 自动刷新定时器
let refreshTimer: ReturnType<typeof setInterval> | null = null

const selectedNode = computed(() => {
  return nodeRuns.value.find((n) => n.node_id === selectedNodeId.value) || null
})

onMounted(async () => {
  await loadRunData()

  // 如果运行中，启动自动刷新
  if (runData.value?.status === 'running' || runData.value?.status === 'pending') {
    startAutoRefresh()
  }
})

onUnmounted(() => {
  stopAutoRefresh()
})

const loadRunData = async () => {
  try {
    const [runRes, nodesRes] = await Promise.all([
      getWorkflowRunApi(runId.value),
      getWorkflowRunNodesApi(runId.value)
    ])

    if (runRes.code === 200) {
      runData.value = runRes.data
    }

    if (nodesRes.code === 200) {
      nodeRuns.value = nodesRes.data || []
    }

    // 检查是否需要停止自动刷新
    if (runData.value?.status !== 'running' && runData.value?.status !== 'pending') {
      stopAutoRefresh()
    }
  } catch (error) {
    console.error('加载运行数据失败:', error)
  }
}

const startAutoRefresh = () => {
  if (refreshTimer) return
  refreshTimer = setInterval(loadRunData, 2000)
}

const stopAutoRefresh = () => {
  if (refreshTimer) {
    clearInterval(refreshTimer)
    refreshTimer = null
  }
}

const selectNode = (node: WorkflowRunNode) => {
  selectedNodeId.value = node.node_id
  activeTab.value = 'inputs'
}

const handleCancel = async () => {
  cancelling.value = true
  try {
    await cancelWorkflowRunApi(runId.value)
    ElMessage.success('已取消运行')
    await loadRunData()
  } catch (error) {
    ElMessage.error('取消失败')
  } finally {
    cancelling.value = false
  }
}

const goBack = () => {
  router.back()
}

type ElTagType = 'primary' | 'success' | 'warning' | 'info' | 'danger'

const getStatusType = (status?: string): ElTagType => {
  const types: Record<string, ElTagType> = {
    pending: 'info',
    running: 'warning',
    succeeded: 'success',
    failed: 'danger',
    cancelled: 'info',
    skipped: 'info'
  }
  return types[status || ''] || 'info'
}

const getStatusText = (status?: string) => {
  const texts: Record<string, string> = {
    pending: '等待中',
    running: '运行中',
    succeeded: '成功',
    failed: '失败',
    cancelled: '已取消',
    skipped: '已跳过'
  }
  return texts[status || ''] || status
}

const formatTime = (time?: string) => {
  if (!time) return '-'
  return new Date(time).toLocaleString('zh-CN')
}

const formatJson = (data: any) => {
  if (!data) return '-'
  try {
    return JSON.stringify(data, null, 2)
  } catch {
    return String(data)
  }
}
</script>

<style scoped lang="scss">
.workflow-run-page {
  height: 100%;
  display: flex;
  flex-direction: column;
  background: #f5f7fa;
}

.run-header {
  height: 56px;
  padding: 0 20px;
  display: flex;
  align-items: center;
  justify-content: space-between;
  background: white;
  border-bottom: 1px solid var(--el-border-color-light);
}

.header-left {
  display: flex;
  align-items: center;
  gap: 16px;
}

.run-info {
  display: flex;
  align-items: center;
  gap: 12px;

  h3 {
    margin: 0;
    font-size: 16px;
  }
}

.header-right {
  display: flex;
  align-items: center;
  gap: 16px;
}

.time-info {
  font-size: 13px;
  color: #909399;
}

.run-main {
  flex: 1;
  display: flex;
  overflow: hidden;
}

.node-list-panel {
  width: 280px;
  background: white;
  border-right: 1px solid var(--el-border-color-light);
  display: flex;
  flex-direction: column;
}

.panel-header {
  padding: 16px;
  font-weight: 600;
  color: #303133;
  border-bottom: 1px solid var(--el-border-color-light);
}

.node-list {
  flex: 1;
}

.node-run-item {
  display: flex;
  align-items: center;
  gap: 12px;
  padding: 12px 16px;
  cursor: pointer;
  border-bottom: 1px solid #f0f0f0;
  transition: background 0.2s;

  &:hover {
    background: #f5f7fa;
  }

  &.active {
    background: #ecf5ff;
  }
}

.node-status {
  font-size: 18px;
}

.node-info {
  flex: 1;
  display: flex;
  flex-direction: column;
  gap: 2px;
  overflow: hidden;
}

.node-id {
  font-size: 13px;
  font-weight: 500;
  color: #303133;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.node-type {
  font-size: 11px;
  color: #909399;
}

.node-time {
  font-size: 11px;
  color: #909399;
}

.detail-panel {
  flex: 1;
  background: white;
  display: flex;
  flex-direction: column;
  overflow: hidden;
}

.detail-header {
  padding: 16px 20px;
  display: flex;
  align-items: center;
  gap: 12px;
  border-bottom: 1px solid var(--el-border-color-light);

  h4 {
    margin: 0;
  }
}

.overview-panel {
  width: 320px;
  background: white;
  border-left: 1px solid var(--el-border-color-light);
  display: flex;
  flex-direction: column;
  overflow: hidden;
}

.overview-section {
  padding: 16px;
  border-bottom: 1px solid #f0f0f0;

  h5 {
    margin: 0 0 12px;
    font-size: 13px;
    color: #606266;
  }
}

.json-viewer {
  background: #1e1e1e;
  border-radius: 4px;
  padding: 12px;
  overflow: auto;
  max-height: 400px;

  pre {
    margin: 0;
    font-size: 12px;
    font-family: 'Monaco', 'Menlo', monospace;
    color: #d4d4d4;
    white-space: pre-wrap;
    word-break: break-all;
  }

  &.small {
    max-height: 200px;
  }
}

.error-message {
  background: #fef0f0;
  color: #f56c6c;
  padding: 12px;
  border-radius: 4px;
  font-size: 13px;
  line-height: 1.5;
}
</style>




