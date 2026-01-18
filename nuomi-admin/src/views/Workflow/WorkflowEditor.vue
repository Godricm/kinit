<template>
  <div class="workflow-editor">
    <!-- 顶部工具栏 -->
    <div class="editor-toolbar">
      <div class="toolbar-left">
        <el-button :icon="ArrowLeft" @click="goBack">返回</el-button>
        <el-input
          v-model="workflowName"
          placeholder="工作流名称"
          style="width: 240px"
          :disabled="loading"
        />
      </div>
      <div class="toolbar-center">
        <el-tag v-if="isDraft" type="warning">草稿</el-tag>
        <el-tag v-else type="success">已发布</el-tag>
      </div>
      <div class="toolbar-right">
        <el-button @click="handleSave" :loading="saving">
          <el-icon><Document /></el-icon>
          保存草稿
        </el-button>
        <el-button type="primary" @click="handlePublish" :loading="publishing">
          <el-icon><Upload /></el-icon>
          发布
        </el-button>
        <el-button type="success" @click="handleRun" :disabled="isDraft">
          <el-icon><VideoPlay /></el-icon>
          运行
        </el-button>
        <el-button type="warning" @click="handleDebug">
          <el-icon><Aim /></el-icon>
          调试
        </el-button>
        <el-button @click="triggerManagerVisible = true">
          <el-icon><Timer /></el-icon>
          触发器
        </el-button>
      </div>
    </div>

    <!-- 主编辑区 -->
    <div class="editor-main">
      <!-- 左侧节点面板 -->
      <NodePanel />

      <!-- 中间画布 -->
      <div class="canvas-wrapper">
        <FlowCanvas
          ref="canvasRef"
          v-model="graph"
          @node-select="onNodeSelect"
          @graph-change="onGraphChange"
        />
      </div>

      <!-- 右侧配置面板 -->
      <NodeConfig
        :selected-node="selectedNode"
        @update:node-data="onUpdateNodeData"
        @delete-node="onDeleteNode"
      />
    </div>

    <!-- 调试面板 -->
    <DebugPanel
      :run-id="debugRunId"
      @stopped="onDebugStopped"
      @continued="onDebugContinued"
    />

    <!-- 运行对话框 -->
    <el-dialog v-model="runDialogVisible" title="运行工作流" width="500px">
      <div class="run-inputs">
        <div v-for="variable in startVariables" :key="variable.name" class="input-item">
          <span class="input-label">{{ variable.name }}</span>
          <el-input
            v-model="runInputs[variable.name]"
            :placeholder="`输入 ${variable.name}`"
          />
        </div>
        <el-empty v-if="!startVariables.length" description="无输入变量" />
      </div>
      <template #footer>
        <el-button @click="runDialogVisible = false">取消</el-button>
        <el-button type="primary" @click="executeRun" :loading="running">运行</el-button>
      </template>
    </el-dialog>

    <!-- 调试对话框 -->
    <el-dialog v-model="debugDialogVisible" title="调试工作流" width="500px">
      <div class="debug-options">
        <el-form label-width="100px">
          <el-form-item label="调试模式">
            <el-radio-group v-model="debugMode">
              <el-radio label="debug">断点模式</el-radio>
              <el-radio label="step">单步模式</el-radio>
            </el-radio-group>
          </el-form-item>
          <el-form-item label="输入变量">
            <div class="run-inputs">
              <div v-for="variable in startVariables" :key="variable.name" class="input-item">
                <span class="input-label">{{ variable.name }}</span>
                <el-input
                  v-model="debugInputs[variable.name]"
                  :placeholder="`输入 ${variable.name}`"
                />
              </div>
            </div>
          </el-form-item>
        </el-form>
      </div>
      <template #footer>
        <el-button @click="debugDialogVisible = false">取消</el-button>
        <el-button type="warning" @click="startDebug" :loading="debugStarting">开始调试</el-button>
      </template>
    </el-dialog>

    <!-- 触发器管理 -->
    <TriggerManager v-model="triggerManagerVisible" :workflow-id="workflowId" />
  </div>
</template>

<script setup lang="ts">
import { ref, computed, onMounted } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { ElMessage, ElMessageBox } from 'element-plus'
import { ArrowLeft, Document, Upload, VideoPlay, Aim, Timer } from '@element-plus/icons-vue'
import type { Node, Edge } from '@vue-flow/core'

import NodePanel from './components/NodePanel.vue'
import FlowCanvas from './components/FlowCanvas.vue'
import NodeConfig from './components/NodeConfig.vue'
import DebugPanel from './components/DebugPanel.vue'
import TriggerManager from './components/TriggerManager.vue'

import {
  getWorkflowApi,
  createWorkflowApi,
  updateWorkflowDraftApi,
  publishWorkflowApi,
  runWorkflowApi,
  startDebugRunApi,
  executeDebugRunApi
} from '@/api/workflow'

const route = useRoute()
const router = useRouter()

// 状态
const loading = ref(false)
const saving = ref(false)
const publishing = ref(false)
const running = ref(false)
const runDialogVisible = ref(false)

const workflowId = ref<number | null>(null)
const workflowName = ref('')
const workflowDescription = ref('')
const isDraft = ref(true)
const currentVersion = ref<string | undefined>(undefined)

// 图数据
const graph = ref<{ nodes: Node[]; edges: Edge[] }>({
  nodes: [],
  edges: []
})

// 画布引用
const canvasRef = ref<InstanceType<typeof FlowCanvas> | null>(null)

// 选中节点
const selectedNode = ref<Node | null>(null)

// 运行输入
const runInputs = ref<Record<string, any>>({})

// 调试相关
const debugDialogVisible = ref(false)
const debugMode = ref<'debug' | 'step'>('debug')
const debugInputs = ref<Record<string, any>>({})
const debugStarting = ref(false)
const debugRunId = ref<string | null>(null)

// 触发器管理
const triggerManagerVisible = ref(false)

// 获取开始节点的变量
const startVariables = computed(() => {
  const startNode = graph.value.nodes.find((n) => n.type === 'start')
  return startNode?.data?.variables || []
})

// 初始化
onMounted(async () => {
  const id = route.params.workflowId as string
  if (id) {
    workflowId.value = parseInt(id)
    await loadWorkflow()
  } else {
    // 新建工作流，添加默认的开始和结束节点
    initDefaultNodes()
  }
})

// 加载工作流
const loadWorkflow = async () => {
  if (!workflowId.value) return

  loading.value = true
  try {
    const res = await getWorkflowApi(workflowId.value)
    if (res.code === 200 && res.data) {
      const workflow = res.data
      workflowName.value = workflow.name
      workflowDescription.value = workflow.description || ''
      isDraft.value = workflow.status === 'draft'
      currentVersion.value = workflow.current_version

      // 加载图数据
      if (workflow.draft_graph) {
        graph.value = workflow.draft_graph
      } else if (workflow.published_graph) {
        graph.value = workflow.published_graph
      } else {
        initDefaultNodes()
      }
    }
  } catch (error) {
    console.error('加载工作流失败:', error)
    ElMessage.error('加载工作流失败')
  } finally {
    loading.value = false
  }
}

// 初始化默认节点
const initDefaultNodes = () => {
  graph.value = {
    nodes: [
      {
        id: 'start-1',
        type: 'start',
        position: { x: 100, y: 200 },
        data: { title: '开始', variables: [] }
      },
      {
        id: 'end-1',
        type: 'end',
        position: { x: 600, y: 200 },
        data: { title: '结束', outputs: [] }
      }
    ],
    edges: []
  }
}

// 节点选中
const onNodeSelect = (node: Node | null) => {
  selectedNode.value = node
}

// 图变化
const onGraphChange = () => {
  isDraft.value = true
}

// 更新节点数据
const onUpdateNodeData = (nodeId: string, data: any) => {
  if (canvasRef.value) {
    canvasRef.value.updateNodeData(nodeId, data)
  }
}

// 删除节点
const onDeleteNode = (nodeId: string) => {
  ElMessageBox.confirm('确定要删除这个节点吗？', '提示', {
    confirmButtonText: '确定',
    cancelButtonText: '取消',
    type: 'warning'
  }).then(() => {
    if (canvasRef.value) {
      canvasRef.value.removeNode(nodeId)
      selectedNode.value = null
    }
  })
}

// 保存草稿
const handleSave = async () => {
  if (!workflowName.value.trim()) {
    ElMessage.warning('请输入工作流名称')
    return
  }

  saving.value = true
  try {
    // 转换为 API 期望的格式
    const draft_graph = {
      nodes: graph.value.nodes.map(n => ({
        id: n.id,
        type: n.type || 'default',
        position: n.position,
        data: n.data || {}
      })),
      edges: graph.value.edges.map(e => ({
        id: e.id,
        source: e.source,
        target: e.target,
        sourceHandle: e.sourceHandle ?? undefined,
        targetHandle: e.targetHandle ?? undefined
      }))
    }

    const payload = {
      name: workflowName.value,
      description: workflowDescription.value,
      draft_graph
    }

    if (workflowId.value) {
      await updateWorkflowDraftApi(workflowId.value, payload)
      ElMessage.success('保存成功')
    } else {
      const res = await createWorkflowApi(payload)
      if (res.code === 200 && res.data) {
        workflowId.value = res.data.id
        // 更新 URL
        router.replace({ params: { workflowId: res.data.id } })
        ElMessage.success('创建成功')
      }
    }
  } catch (error) {
    console.error('保存失败:', error)
    ElMessage.error('保存失败')
  } finally {
    saving.value = false
  }
}

// 发布
const handlePublish = async () => {
  if (!workflowId.value) {
    ElMessage.warning('请先保存工作流')
    return
  }

  // 验证图结构
  const validationResult = validateGraph()
  if (!validationResult.valid) {
    ElMessage.error(validationResult.message)
    return
  }

  publishing.value = true
  try {
    const res = await publishWorkflowApi(workflowId.value)
    if (res.code === 200) {
      isDraft.value = false
      currentVersion.value = res.data?.version
      ElMessage.success(`发布成功，版本: ${res.data?.version}`)
    }
  } catch (error) {
    console.error('发布失败:', error)
    ElMessage.error('发布失败')
  } finally {
    publishing.value = false
  }
}

// 验证图结构
const validateGraph = (): { valid: boolean; message: string } => {
  const { nodes, edges } = graph.value

  // 检查是否有开始节点
  const startNodes = nodes.filter((n) => n.type === 'start')
  if (startNodes.length === 0) {
    return { valid: false, message: '缺少开始节点' }
  }
  if (startNodes.length > 1) {
    return { valid: false, message: '只能有一个开始节点' }
  }

  // 检查是否有结束节点
  const endNodes = nodes.filter((n) => n.type === 'end')
  if (endNodes.length === 0) {
    return { valid: false, message: '缺少结束节点' }
  }

  // 检查所有节点是否连通
  if (nodes.length > 2 && edges.length === 0) {
    return { valid: false, message: '节点之间没有连接' }
  }

  return { valid: true, message: '' }
}

// 运行工作流
const handleRun = () => {
  // 初始化运行输入
  runInputs.value = {}
  startVariables.value.forEach((v: any) => {
    runInputs.value[v.name] = ''
  })
  runDialogVisible.value = true
}

// 执行运行
const executeRun = async () => {
  if (!workflowId.value) return

  running.value = true
  try {
    const res = await runWorkflowApi(workflowId.value, { inputs: runInputs.value })
    if (res.code === 200 && res.data) {
      runDialogVisible.value = false
      // 跳转到运行详情页
      router.push({ name: 'WorkflowRun', params: { runId: res.data.run_id } })
    }
  } catch (error) {
    console.error('运行失败:', error)
    ElMessage.error('运行失败')
  } finally {
    running.value = false
  }
}

// 调试工作流
const handleDebug = () => {
  // 初始化调试输入
  debugInputs.value = {}
  startVariables.value.forEach((v: any) => {
    debugInputs.value[v.name] = ''
  })
  debugDialogVisible.value = true
}

// 开始调试
const startDebug = async () => {
  if (!workflowId.value) return

  // 先保存草稿
  await handleSave()

  debugStarting.value = true
  try {
    // 获取当前节点的断点（从画布获取）
    const breakpointNodeIds = getBreakpointNodes()

    const res = await startDebugRunApi(workflowId.value, {
      inputs: debugInputs.value,
      breakpoints: breakpointNodeIds,
      mode: debugMode.value
    })

    if (res.code === 200 && res.data) {
      debugRunId.value = res.data.run_id
      debugDialogVisible.value = false
      ElMessage.success('调试会话已启动')

      // 开始执行（SSE 流）
      executeDebugStream(res.data.run_id)
    }
  } catch (error) {
    console.error('启动调试失败:', error)
    ElMessage.error('启动调试失败')
  } finally {
    debugStarting.value = false
  }
}

// 执行调试流
const executeDebugStream = async (runId: string) => {
  try {
    const response = await executeDebugRunApi(runId)
    const reader = response.body?.getReader()
    if (!reader) return

    const decoder = new TextDecoder()
    let buffer = ''

    while (true) {
      const { done, value } = await reader.read()
      if (done) break

      buffer += decoder.decode(value, { stream: true })
      const lines = buffer.split('\n')
      buffer = lines.pop() || ''

      for (const line of lines) {
        if (line.startsWith('data: ')) {
          try {
            const data = JSON.parse(line.slice(6))
            handleDebugEvent(data)
          } catch (e) {
            // 解析错误，忽略
          }
        }
      }
    }
  } catch (error) {
    console.error('调试流错误:', error)
  } finally {
    debugRunId.value = null
  }
}

// 处理调试事件
const handleDebugEvent = (event: any) => {
  console.log('[Debug Event]', event)
  // TODO: 更新节点状态、高亮当前执行节点等
}

// 获取断点节点
const getBreakpointNodes = (): string[] => {
  // 暂时返回空数组，后续可以通过右键菜单设置断点
  return []
}

// 调试停止
const onDebugStopped = () => {
  debugRunId.value = null
  ElMessage.info('调试已停止')
}

// 调试继续
const onDebugContinued = () => {
  // 可以在这里更新 UI 状态
}

// 返回
const goBack = () => {
  router.push({ name: 'WorkflowList' })
}
</script>

<style scoped lang="scss">
.workflow-editor {
  height: 100%;
  display: flex;
  flex-direction: column;
  background: #f5f7fa;
}

.editor-toolbar {
  height: 56px;
  padding: 0 16px;
  display: flex;
  align-items: center;
  justify-content: space-between;
  background: white;
  border-bottom: 1px solid var(--el-border-color-light);
  box-shadow: 0 1px 4px rgba(0, 0, 0, 0.04);
}

.toolbar-left,
.toolbar-right {
  display: flex;
  align-items: center;
  gap: 12px;
}

.toolbar-center {
  display: flex;
  align-items: center;
  gap: 8px;
}

.editor-main {
  flex: 1;
  display: flex;
  overflow: hidden;
}

.canvas-wrapper {
  flex: 1;
  overflow: hidden;
}

.run-inputs {
  .input-item {
    margin-bottom: 16px;
  }

  .input-label {
    display: block;
    font-size: 13px;
    color: #606266;
    margin-bottom: 8px;
  }
}
</style>
