<template>
  <div class="workflow-run">
    <!-- 顶部工具栏 -->
    <div class="run-toolbar">
      <div class="toolbar-left">
        <el-button text @click="goBack">
          <el-icon><ArrowLeft /></el-icon>
          返回
        </el-button>
        <el-divider direction="vertical" />
        <span class="workflow-name">{{ workflow?.name }}</span>
        <el-tag type="info" size="small">v{{ workflow?.current_version }}</el-tag>
      </div>
      <div class="toolbar-right">
        <el-button @click="handleEdit">
          <el-icon><Edit /></el-icon>
          编辑
        </el-button>
      </div>
    </div>

    <!-- 主内容区 -->
    <div class="run-main">
      <!-- 左侧输入面板 -->
      <div class="input-panel">
        <div class="panel-header">
          <span>输入参数</span>
        </div>
        <div class="panel-body">
          <el-form label-position="top">
            <el-form-item
              v-for="variable in inputVariables"
              :key="variable.name"
              :label="variable.name"
            >
              <el-input
                v-if="variable.type === 'string'"
                v-model="inputs[variable.name]"
                :placeholder="variable.description || `请输入 ${variable.name}`"
                type="textarea"
                :rows="3"
              />
              <el-input-number
                v-else-if="variable.type === 'number'"
                v-model="inputs[variable.name]"
                :placeholder="variable.description"
              />
              <el-switch
                v-else-if="variable.type === 'boolean'"
                v-model="inputs[variable.name]"
              />
            </el-form-item>
          </el-form>

          <el-button type="primary" @click="handleRun" :loading="running" :disabled="running">
            <el-icon><VideoPlay /></el-icon>
            {{ running ? '运行中...' : '运行' }}
          </el-button>
        </div>
      </div>

      <!-- 中间执行状态 -->
      <div class="status-panel">
        <div class="panel-header">
          <span>执行状态</span>
          <el-tag v-if="runStatus" :type="getStatusType(runStatus)" size="small">
            {{ getStatusText(runStatus) }}
          </el-tag>
        </div>
        <div class="panel-body">
          <div v-if="!currentRun" class="empty-state">
            <el-icon :size="48" color="#ddd"><Timer /></el-icon>
            <p>点击"运行"开始执行工作流</p>
          </div>

          <div v-else class="execution-timeline">
            <div
              v-for="event in executionEvents"
              :key="event.timestamp"
              class="timeline-item"
              :class="event.event"
            >
              <div class="timeline-dot" :class="getEventStatus(event)"></div>
              <div class="timeline-content">
                <div class="event-header">
                  <span class="event-title">{{ getEventTitle(event) }}</span>
                  <span class="event-time">{{ formatEventTime(event.timestamp) }}</span>
                </div>
                <div v-if="event.data?.elapsed_time" class="event-meta">
                  耗时: {{ event.data.elapsed_time.toFixed(2) }}s
                </div>
                <div v-if="event.data?.error" class="event-error">
                  {{ event.data.error }}
                </div>
              </div>
            </div>
          </div>
        </div>
      </div>

      <!-- 右侧输出面板 -->
      <div class="output-panel">
        <div class="panel-header">
          <span>输出结果</span>
        </div>
        <div class="panel-body">
          <div v-if="!outputs" class="empty-state">
            <el-icon :size="48" color="#ddd"><Document /></el-icon>
            <p>执行完成后显示输出结果</p>
          </div>
          <div v-else class="output-content">
            <div v-for="(value, key) in outputs" :key="key" class="output-item">
              <div class="output-key">{{ key }}</div>
              <div class="output-value">
                <pre>{{ formatOutput(value) }}</pre>
              </div>
            </div>
          </div>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, computed, onMounted } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import { ArrowLeft, Edit, VideoPlay, Timer, Document } from '@element-plus/icons-vue'
import {
  getWorkflowApi,
  getWorkflowVersionApi,
  runWorkflowStreamApi,
  type Workflow
} from '@/api/workflow'

const route = useRoute()
const router = useRouter()

const workflowId = computed(() => Number(route.params.workflowId))

const workflow = ref<Workflow | null>(null)
const inputVariables = ref<Array<{ name: string; type: string; description?: string }>>([])
const inputs = ref<Record<string, any>>({})
const running = ref(false)
const currentRun = ref<string | null>(null)
const runStatus = ref<string | null>(null)
const executionEvents = ref<any[]>([])
const outputs = ref<Record<string, any> | null>(null)

// 加载工作流
const loadWorkflow = async () => {
  try {
    const res = await getWorkflowApi(workflowId.value)
    if (res.code === 200) {
      workflow.value = res.data

      // 获取当前版本的图结构以提取输入变量
      if (res.data.current_version > 0) {
        const versionRes = await getWorkflowVersionApi(
          workflowId.value,
          res.data.current_version
        )
        if (versionRes.code === 200 && versionRes.data.graph) {
          const startNode = versionRes.data.graph.nodes?.find(
            (n: any) => n.type === 'start'
          )
          if (startNode?.data?.variables) {
            inputVariables.value = startNode.data.variables
            // 初始化输入值
            startNode.data.variables.forEach((v: any) => {
              inputs.value[v.name] = v.default || ''
            })
          }
        }
      }
    }
  } catch (error) {
    ElMessage.error('加载工作流失败')
  }
}

// 返回
const goBack = () => {
  router.push('/workflow')
}

// 编辑
const handleEdit = () => {
  router.push(`/workflow/${workflowId.value}/edit`)
}

// 运行工作流
const handleRun = async () => {
  running.value = true
  runStatus.value = 'running'
  executionEvents.value = []
  outputs.value = null

  try {
    const response = await runWorkflowStreamApi(workflowId.value, inputs.value)

    if (!response.ok) {
      throw new Error('执行请求失败')
    }

    const reader = response.body?.getReader()
    const decoder = new TextDecoder()

    if (!reader) {
      throw new Error('无法创建流读取器')
    }

    let buffer = ''

    while (true) {
      const { done, value } = await reader.read()

      if (done) break

      buffer += decoder.decode(value, { stream: true })

      let eventEnd
      while ((eventEnd = buffer.indexOf('\n\n')) >= 0) {
        const eventText = buffer.substring(0, eventEnd)
        buffer = buffer.substring(eventEnd + 2)

        if (!eventText.trim()) continue

        const lines = eventText.split('\n')
        for (const line of lines) {
          if (line.startsWith('data: ')) {
            try {
              const data = JSON.parse(line.slice(6).trim())
              executionEvents.value.push(data)

              // 处理特定事件
              if (data.event === 'workflow_started') {
                currentRun.value = data.data?.run_id
              } else if (data.event === 'workflow_finished') {
                runStatus.value = data.data?.status || 'succeeded'
                outputs.value = data.data?.outputs
              } else if (data.event === 'error') {
                runStatus.value = 'failed'
                ElMessage.error(data.data?.error || '执行失败')
              }
            } catch (e) {
              // 忽略解析错误
            }
          }
        }
      }
    }
  } catch (error: any) {
    runStatus.value = 'failed'
    ElMessage.error(error.message || '执行失败')
  } finally {
    running.value = false
  }
}

// 状态类型
const getStatusType = (status: string) => {
  const types: Record<string, string> = {
    pending: 'info',
    running: 'warning',
    succeeded: 'success',
    failed: 'danger',
    stopped: 'info'
  }
  return types[status] || 'info'
}

// 状态文本
const getStatusText = (status: string) => {
  const texts: Record<string, string> = {
    pending: '待执行',
    running: '运行中',
    succeeded: '成功',
    failed: '失败',
    stopped: '已停止'
  }
  return texts[status] || status
}

// 事件状态
const getEventStatus = (event: any) => {
  if (event.event === 'node_finished') {
    return event.data?.status === 'succeeded' ? 'success' : 'error'
  }
  if (event.event === 'workflow_finished') {
    return event.data?.status === 'succeeded' ? 'success' : 'error'
  }
  if (event.event === 'error') {
    return 'error'
  }
  return 'running'
}

// 事件标题
const getEventTitle = (event: any) => {
  const titles: Record<string, string> = {
    workflow_started: '工作流开始',
    workflow_finished: '工作流完成',
    node_started: `节点开始: ${event.data?.title || event.data?.node_id}`,
    node_running: `节点执行中: ${event.data?.title || event.data?.node_id}`,
    node_finished: `节点完成: ${event.data?.title || event.data?.node_id}`,
    error: '错误'
  }
  return titles[event.event] || event.event
}

// 格式化事件时间
const formatEventTime = (timestamp: string) => {
  if (!timestamp) return ''
  const date = new Date(timestamp)
  return date.toLocaleTimeString('zh-CN')
}

// 格式化输出
const formatOutput = (value: any) => {
  if (typeof value === 'object') {
    return JSON.stringify(value, null, 2)
  }
  return String(value)
}

onMounted(() => {
  loadWorkflow()
})
</script>

<style scoped lang="scss">
.workflow-run {
  height: 100vh;
  display: flex;
  flex-direction: column;
  background: var(--el-bg-color-page);
}

.run-toolbar {
  height: 56px;
  padding: 0 16px;
  background: var(--el-bg-color);
  border-bottom: 1px solid var(--el-border-color-light);
  display: flex;
  align-items: center;
  justify-content: space-between;
}

.toolbar-left {
  display: flex;
  align-items: center;
  gap: 8px;

  .workflow-name {
    font-weight: 600;
    font-size: 16px;
  }
}

.run-main {
  flex: 1;
  display: flex;
  overflow: hidden;
}

.input-panel,
.status-panel,
.output-panel {
  background: var(--el-bg-color);
  display: flex;
  flex-direction: column;
}

.input-panel {
  width: 300px;
  border-right: 1px solid var(--el-border-color-light);
}

.status-panel {
  flex: 1;
  border-right: 1px solid var(--el-border-color-light);
}

.output-panel {
  width: 400px;
}

.panel-header {
  padding: 12px 16px;
  font-weight: 600;
  border-bottom: 1px solid var(--el-border-color-light);
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.panel-body {
  flex: 1;
  padding: 16px;
  overflow-y: auto;
}

.empty-state {
  height: 100%;
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  color: var(--el-text-color-placeholder);

  p {
    margin-top: 12px;
    font-size: 14px;
  }
}

.execution-timeline {
  display: flex;
  flex-direction: column;
  gap: 16px;
}

.timeline-item {
  display: flex;
  gap: 12px;
}

.timeline-dot {
  width: 12px;
  height: 12px;
  border-radius: 50%;
  background: var(--el-color-info);
  flex-shrink: 0;
  margin-top: 4px;

  &.success {
    background: var(--el-color-success);
  }

  &.error {
    background: var(--el-color-danger);
  }

  &.running {
    background: var(--el-color-warning);
    animation: pulse 1s infinite;
  }
}

@keyframes pulse {
  0%, 100% {
    opacity: 1;
  }
  50% {
    opacity: 0.5;
  }
}

.timeline-content {
  flex: 1;
}

.event-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.event-title {
  font-weight: 500;
}

.event-time {
  font-size: 12px;
  color: var(--el-text-color-secondary);
}

.event-meta {
  font-size: 12px;
  color: var(--el-text-color-secondary);
  margin-top: 4px;
}

.event-error {
  margin-top: 4px;
  padding: 8px;
  background: var(--el-color-danger-light-9);
  border-radius: 4px;
  color: var(--el-color-danger);
  font-size: 12px;
}

.output-content {
  display: flex;
  flex-direction: column;
  gap: 16px;
}

.output-item {
  background: var(--el-fill-color-light);
  border-radius: 8px;
  overflow: hidden;
}

.output-key {
  padding: 8px 12px;
  background: var(--el-fill-color);
  font-weight: 500;
  font-size: 13px;
}

.output-value {
  padding: 12px;

  pre {
    margin: 0;
    white-space: pre-wrap;
    word-break: break-all;
    font-size: 13px;
    font-family: 'Monaco', 'Menlo', monospace;
  }
}
</style>

