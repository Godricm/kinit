<template>
  <div class="debug-panel" :class="{ active: isDebugging }">
    <!-- 调试工具栏 -->
    <div class="debug-toolbar">
      <el-button-group>
        <el-tooltip content="继续执行 (F5)">
          <el-button
            :disabled="!isPaused"
            type="success"
            :icon="VideoPlay"
            @click="handleContinue"
          />
        </el-tooltip>
        <el-tooltip content="单步执行 (F10)">
          <el-button
            :disabled="!isPaused"
            type="primary"
            :icon="Right"
            @click="handleStepOver"
          />
        </el-tooltip>
        <el-tooltip content="停止 (Shift+F5)">
          <el-button
            :disabled="!isDebugging"
            type="danger"
            :icon="Close"
            @click="handleStop"
          />
        </el-tooltip>
      </el-button-group>

      <div class="debug-status">
        <el-tag v-if="isPaused" type="warning" effect="dark">暂停中</el-tag>
        <el-tag v-else-if="isDebugging" type="success" effect="dark">运行中</el-tag>
        <el-tag v-else type="info">未开始</el-tag>
        <span v-if="currentNode" class="current-node">
          当前: {{ currentNode }}
        </span>
      </div>
    </div>

    <!-- 调试信息面板 -->
    <div class="debug-content">
      <el-tabs v-model="activeTab" type="border-card">
        <!-- 断点列表 -->
        <el-tab-pane label="断点" name="breakpoints">
          <div class="breakpoint-list">
            <div
              v-for="bp in breakpoints"
              :key="bp.node_id"
              class="breakpoint-item"
              :class="{ disabled: !bp.enabled }"
            >
              <el-checkbox v-model="bp.enabled" @change="toggleBreakpoint(bp.node_id)" />
              <span class="bp-node">{{ bp.node_id }}</span>
              <span v-if="bp.condition" class="bp-condition">{{ bp.condition }}</span>
              <span class="bp-hits">{{ bp.hit_count }} 次</span>
              <el-button
                type="danger"
                :icon="Delete"
                link
                size="small"
                @click="removeBreakpoint(bp.node_id)"
              />
            </div>
            <div v-if="breakpoints.length === 0" class="empty-state">
              点击节点可添加断点
            </div>
          </div>
        </el-tab-pane>

        <!-- 变量监控 -->
        <el-tab-pane label="变量" name="variables">
          <div class="variable-tree">
            <el-tree
              :data="variableTreeData"
              :props="{ label: 'label', children: 'children' }"
              default-expand-all
            >
              <template #default="{ data }">
                <div class="variable-item">
                  <span class="var-key">{{ data.label }}</span>
                  <span v-if="data.value !== undefined" class="var-value">
                    {{ formatValue(data.value) }}
                  </span>
                </div>
              </template>
            </el-tree>
          </div>
        </el-tab-pane>

        <!-- 执行历史 -->
        <el-tab-pane label="历史" name="history">
          <div class="history-list">
            <div
              v-for="(item, index) in history"
              :key="index"
              class="history-item"
              :class="item.event"
            >
              <span class="history-time">{{ formatTime(item.timestamp) }}</span>
              <span class="history-node">{{ item.node_id }}</span>
              <span class="history-event">{{ item.event }}</span>
              <el-tag
                v-if="item.success !== undefined"
                :type="item.success ? 'success' : 'danger'"
                size="small"
              >
                {{ item.success ? '成功' : '失败' }}
              </el-tag>
            </div>
          </div>
        </el-tab-pane>
      </el-tabs>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, computed, watch } from 'vue'
import { VideoPlay, Right, Close, Delete } from '@element-plus/icons-vue'
import {
  sendDebugCommandApi,
  getDebugStateApi,
  getVariableSnapshotsApi,
  getDebugHistoryApi,
  removeBreakpointApi,
  type DebugState,
  type VariableSnapshot
} from '@/api/workflow'
import { ElMessage } from 'element-plus'

interface Props {
  runId: string | null
}

const props = defineProps<Props>()

const emit = defineEmits<{
  stopped: []
  continued: []
}>()

const activeTab = ref('breakpoints')
const debugState = ref<DebugState | null>(null)
const variableSnapshots = ref<VariableSnapshot[]>([])
const history = ref<any[]>([])

const isDebugging = computed(() => props.runId !== null)
const isPaused = computed(() => debugState.value?.paused || false)
const currentNode = computed(() => debugState.value?.current_node || null)
const breakpoints = computed(() => debugState.value?.breakpoints || [])

const variableTreeData = computed(() => {
  if (variableSnapshots.value.length === 0) return []
  const latest = variableSnapshots.value[0]
  if (!latest?.variables) return []

  return Object.entries(latest.variables).map(([namespace, vars]) => ({
    label: namespace,
    children: Object.entries(vars).map(([key, value]) => ({
      label: key,
      value
    }))
  }))
})

const handleContinue = async () => {
  if (!props.runId) return
  try {
    await sendDebugCommandApi(props.runId, 'continue')
    emit('continued')
    await refreshState()
  } catch (error) {
    ElMessage.error('发送命令失败')
  }
}

const handleStepOver = async () => {
  if (!props.runId) return
  try {
    await sendDebugCommandApi(props.runId, 'step_over')
    emit('continued')
    await refreshState()
  } catch (error) {
    ElMessage.error('发送命令失败')
  }
}

const handleStop = async () => {
  if (!props.runId) return
  try {
    await sendDebugCommandApi(props.runId, 'stop')
    emit('stopped')
  } catch (error) {
    ElMessage.error('停止调试失败')
  }
}

const toggleBreakpoint = async (_nodeId: string) => {
  // TODO: 实现断点切换
}

const removeBreakpoint = async (nodeId: string) => {
  if (!props.runId) return
  try {
    await removeBreakpointApi(props.runId, nodeId)
    await refreshState()
  } catch (error) {
    ElMessage.error('删除断点失败')
  }
}

const refreshState = async () => {
  if (!props.runId) return
  try {
    const [stateRes, varsRes, historyRes] = await Promise.all([
      getDebugStateApi(props.runId),
      getVariableSnapshotsApi(props.runId, 5),
      getDebugHistoryApi(props.runId, 20)
    ])

    if (stateRes.code === 200) {
      debugState.value = stateRes.data
    }
    if (varsRes.code === 200) {
      variableSnapshots.value = varsRes.data.snapshots
    }
    if (historyRes.code === 200) {
      history.value = historyRes.data.history
    }
  } catch (error) {
    console.error('刷新调试状态失败:', error)
  }
}

const formatValue = (value: any) => {
  if (value === null) return 'null'
  if (value === undefined) return 'undefined'
  if (typeof value === 'object') {
    return JSON.stringify(value, null, 2).substring(0, 100)
  }
  return String(value)
}

const formatTime = (timestamp: string) => {
  const date = new Date(timestamp)
  return date.toLocaleTimeString()
}

watch(() => props.runId, (newVal) => {
  if (newVal) {
    refreshState()
  } else {
    debugState.value = null
    variableSnapshots.value = []
    history.value = []
  }
}, { immediate: true })

// 定时刷新状态（调试时）
let refreshInterval: number | null = null
watch(isDebugging, (debugging) => {
  if (debugging) {
    refreshInterval = window.setInterval(refreshState, 2000)
  } else if (refreshInterval) {
    clearInterval(refreshInterval)
    refreshInterval = null
  }
})
</script>

<style scoped lang="scss">
.debug-panel {
  position: fixed;
  bottom: 0;
  left: 200px;
  right: 280px;
  height: 0;
  background: white;
  border-top: 1px solid #e4e7ed;
  transition: height 0.3s ease;
  overflow: hidden;
  z-index: 100;

  &.active {
    height: 280px;
  }
}

.debug-toolbar {
  display: flex;
  align-items: center;
  gap: 16px;
  padding: 8px 16px;
  border-bottom: 1px solid #ebeef5;
  background: #fafafa;
}

.debug-status {
  display: flex;
  align-items: center;
  gap: 12px;

  .current-node {
    font-size: 12px;
    color: #606266;
  }
}

.debug-content {
  height: calc(100% - 48px);
  overflow: hidden;

  :deep(.el-tabs) {
    height: 100%;

    .el-tabs__content {
      height: calc(100% - 40px);
      overflow: auto;
    }

    .el-tab-pane {
      height: 100%;
    }
  }
}

.breakpoint-list {
  padding: 8px;
}

.breakpoint-item {
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 6px 8px;
  border-radius: 4px;

  &:hover {
    background: #f5f7fa;
  }

  &.disabled {
    opacity: 0.5;
  }

  .bp-node {
    flex: 1;
    font-family: monospace;
  }

  .bp-condition {
    font-size: 11px;
    color: #909399;
    max-width: 120px;
    overflow: hidden;
    text-overflow: ellipsis;
  }

  .bp-hits {
    font-size: 11px;
    color: #c0c4cc;
  }
}

.variable-tree {
  padding: 8px;
}

.variable-item {
  display: flex;
  gap: 8px;

  .var-key {
    font-family: monospace;
    color: #409eff;
  }

  .var-value {
    color: #606266;
    font-size: 12px;
    max-width: 200px;
    overflow: hidden;
    text-overflow: ellipsis;
    white-space: nowrap;
  }
}

.history-list {
  padding: 8px;
}

.history-item {
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 4px 8px;
  font-size: 12px;

  .history-time {
    color: #c0c4cc;
    width: 80px;
  }

  .history-node {
    font-family: monospace;
    width: 100px;
    overflow: hidden;
    text-overflow: ellipsis;
  }

  .history-event {
    color: #909399;
  }
}

.empty-state {
  text-align: center;
  color: #c0c4cc;
  padding: 24px;
}
</style>

