<template>
  <div class="workflow-editor">
    <!-- 顶部工具栏 -->
    <div class="editor-toolbar">
      <div class="toolbar-left">
        <el-button text @click="goBack">
          <el-icon><ArrowLeft /></el-icon>
          返回
        </el-button>
        <el-divider direction="vertical" />
        <span class="workflow-name">{{ workflow?.name || '工作流编辑器' }}</span>
        <el-tag v-if="hasUnsavedChanges" type="warning" size="small">未保存</el-tag>
      </div>
      <div class="toolbar-center">
        <el-button-group>
          <el-button @click="handleUndo" :disabled="!canUndo">
            <el-icon><RefreshLeft /></el-icon>
          </el-button>
          <el-button @click="handleRedo" :disabled="!canRedo">
            <el-icon><RefreshRight /></el-icon>
          </el-button>
        </el-button-group>
      </div>
      <div class="toolbar-right">
        <el-button @click="handleSaveDraft" :loading="saving">
          <el-icon><Document /></el-icon>
          保存草稿
        </el-button>
        <el-button type="primary" @click="handlePublish" :loading="publishing">
          <el-icon><Upload /></el-icon>
          发布
        </el-button>
        <el-button
          type="success"
          @click="handleRun"
          :disabled="!workflow?.current_version"
        >
          <el-icon><VideoPlay /></el-icon>
          运行
        </el-button>
        <el-dropdown @command="handleVersionCommand">
          <el-button>
            版本 v{{ workflow?.current_version || 0 }}
            <el-icon class="el-icon--right"><ArrowDown /></el-icon>
          </el-button>
          <template #dropdown>
            <el-dropdown-menu>
              <el-dropdown-item command="history">版本历史</el-dropdown-item>
            </el-dropdown-menu>
          </template>
        </el-dropdown>
      </div>
    </div>

    <!-- 主编辑区域 -->
    <div class="editor-main">
      <!-- 左侧节点面板 -->
      <div class="node-panel">
        <div class="panel-title">节点</div>
        <div class="node-categories">
          <div
            v-for="category in nodeCategories"
            :key="category.name"
            class="node-category"
          >
            <div class="category-title">{{ category.label }}</div>
            <div class="node-list">
              <div
                v-for="nodeType in category.nodes"
                :key="nodeType.type"
                class="node-item"
                draggable="true"
                @dragstart="onDragStart($event, nodeType)"
              >
                <div class="node-icon" :style="{ backgroundColor: nodeType.color }">
                  <el-icon><component :is="nodeType.icon" /></el-icon>
                </div>
                <span class="node-name">{{ nodeType.label }}</span>
              </div>
            </div>
          </div>
        </div>
      </div>

      <!-- 中间画布 -->
      <div class="canvas-container" ref="canvasContainer" @drop="onDrop" @dragover.prevent>
        <div class="canvas-placeholder">
          <el-icon :size="64" color="#ddd"><Operation /></el-icon>
          <p>拖拽左侧节点到此处开始创建工作流</p>
          <p class="hint">Vue Flow 画布将在此处渲染</p>
        </div>
      </div>

      <!-- 右侧配置面板 -->
      <div class="config-panel" v-if="selectedNode">
        <div class="panel-title">节点配置</div>
        <div class="config-content">
          <el-form label-position="top">
            <el-form-item label="节点标题">
              <el-input v-model="selectedNode.data.title" />
            </el-form-item>
            
            <!-- 根据节点类型显示不同的配置 -->
            <template v-if="selectedNode.type === 'llm'">
              <el-form-item label="模型">
                <el-select v-model="selectedNode.data.model.model_id" placeholder="选择模型">
                  <el-option label="GPT-4" value="gpt-4" />
                  <el-option label="GPT-3.5" value="gpt-3.5-turbo" />
                </el-select>
              </el-form-item>
              <el-form-item label="温度">
                <el-slider v-model="selectedNode.data.model.temperature" :min="0" :max="2" :step="0.1" />
              </el-form-item>
              <el-form-item label="系统提示词">
                <el-input
                  v-model="selectedNode.data.prompt_template.system"
                  type="textarea"
                  :rows="3"
                />
              </el-form-item>
              <el-form-item label="用户提示词">
                <el-input
                  v-model="selectedNode.data.prompt_template.user"
                  type="textarea"
                  :rows="5"
                  placeholder="支持 {{variable}} 变量引用"
                />
              </el-form-item>
            </template>

            <template v-else-if="selectedNode.type === 'start'">
              <el-form-item label="输入变量">
                <div class="variable-list">
                  <div
                    v-for="(variable, index) in selectedNode.data.variables"
                    :key="index"
                    class="variable-item"
                  >
                    <el-input v-model="variable.name" placeholder="变量名" size="small" />
                    <el-select v-model="variable.type" size="small">
                      <el-option label="字符串" value="string" />
                      <el-option label="数字" value="number" />
                      <el-option label="布尔" value="boolean" />
                    </el-select>
                    <el-button size="small" text @click="removeVariable(index)">
                      <el-icon><Delete /></el-icon>
                    </el-button>
                  </div>
                  <el-button size="small" @click="addVariable">+ 添加变量</el-button>
                </div>
              </el-form-item>
            </template>
          </el-form>
        </div>
      </div>
    </div>

    <!-- 底部调试面板 -->
    <div class="debug-panel" v-if="showDebugPanel">
      <div class="panel-header">
        <span>调试面板</span>
        <el-button text size="small" @click="showDebugPanel = false">
          <el-icon><Close /></el-icon>
        </el-button>
      </div>
      <div class="panel-body">
        <pre>{{ JSON.stringify(workflow?.draft_graph, null, 2) }}</pre>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, onMounted, computed, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { ElMessage, ElMessageBox } from 'element-plus'
import {
  ArrowLeft,
  ArrowDown,
  RefreshLeft,
  RefreshRight,
  Document,
  Upload,
  VideoPlay,
  Operation,
  Delete,
  Close,
  Flag,
  Finished,
  ChatLineRound,
  Edit,
  Tools,
  Link,
  Switch,
  Refresh,
  Search
} from '@element-plus/icons-vue'
import {
  getWorkflowApi,
  saveDraftApi,
  publishWorkflowApi,
  type Workflow,
  type WorkflowNode
} from '@/api/workflow'

const route = useRoute()
const router = useRouter()

const workflowId = computed(() => Number(route.params.workflowId))

const workflow = ref<Workflow | null>(null)
const selectedNode = ref<WorkflowNode | null>(null)
const hasUnsavedChanges = ref(false)
const saving = ref(false)
const publishing = ref(false)
const showDebugPanel = ref(false)
const canUndo = ref(false)
const canRedo = ref(false)

// 节点类型定义
const nodeCategories = [
  {
    name: 'control',
    label: '控制节点',
    nodes: [
      { type: 'start', label: '开始', icon: 'Flag', color: '#67c23a' },
      { type: 'end', label: '结束', icon: 'Finished', color: '#f56c6c' },
      { type: 'if_else', label: '条件', icon: 'Switch', color: '#e6a23c' },
      { type: 'loop', label: '循环', icon: 'Refresh', color: '#909399' }
    ]
  },
  {
    name: 'process',
    label: '处理节点',
    nodes: [
      { type: 'llm', label: 'LLM', icon: 'ChatLineRound', color: '#409eff' },
      { type: 'code', label: '代码', icon: 'Edit', color: '#9c27b0' },
      { type: 'tool', label: '工具', icon: 'Tools', color: '#ff9800' },
      { type: 'http', label: 'HTTP', icon: 'Link', color: '#00bcd4' }
    ]
  },
  {
    name: 'data',
    label: '数据节点',
    nodes: [
      { type: 'knowledge_retrieval', label: '知识库', icon: 'Search', color: '#8bc34a' },
      { type: 'template', label: '模板', icon: 'Document', color: '#795548' }
    ]
  }
]

// 加载工作流
const loadWorkflow = async () => {
  try {
    const res = await getWorkflowApi(workflowId.value)
    if (res.code === 200) {
      workflow.value = res.data
    } else {
      ElMessage.error(res.msg || '加载失败')
      router.back()
    }
  } catch (error) {
    ElMessage.error('加载工作流失败')
    router.back()
  }
}

// 返回
const goBack = () => {
  if (hasUnsavedChanges.value) {
    ElMessageBox.confirm('有未保存的更改，确定要离开吗？', '提示', {
      type: 'warning'
    }).then(() => {
      router.push('/workflow')
    })
  } else {
    router.push('/workflow')
  }
}

// 撤销/重做
const handleUndo = () => {
  // TODO: 实现撤销
}

const handleRedo = () => {
  // TODO: 实现重做
}

// 保存草稿
const handleSaveDraft = async () => {
  if (!workflow.value?.draft_graph) return

  saving.value = true
  try {
    const res = await saveDraftApi(workflowId.value, workflow.value.draft_graph)
    if (res.code === 200) {
      ElMessage.success('草稿已保存')
      hasUnsavedChanges.value = false
    } else {
      ElMessage.error(res.msg || '保存失败')
    }
  } catch (error) {
    ElMessage.error('保存失败')
  } finally {
    saving.value = false
  }
}

// 发布
const handlePublish = async () => {
  try {
    const { value: message } = await ElMessageBox.prompt('请输入版本说明（可选）', '发布确认', {
      confirmButtonText: '发布',
      cancelButtonText: '取消',
      inputPlaceholder: '例如：添加新功能...'
    })

    publishing.value = true
    const res = await publishWorkflowApi(workflowId.value, message)
    if (res.code === 200) {
      ElMessage.success(res.msg || '发布成功')
      loadWorkflow() // 刷新
    } else {
      ElMessage.error(res.msg || '发布失败')
    }
  } catch {
    // 取消发布
  } finally {
    publishing.value = false
  }
}

// 运行
const handleRun = () => {
  router.push(`/workflow/${workflowId.value}/run`)
}

// 版本命令
const handleVersionCommand = (command: string) => {
  if (command === 'history') {
    // TODO: 打开版本历史弹窗
    ElMessage.info('版本历史功能开发中...')
  }
}

// 拖拽开始
const onDragStart = (event: DragEvent, nodeType: any) => {
  if (event.dataTransfer) {
    event.dataTransfer.setData('nodeType', JSON.stringify(nodeType))
    event.dataTransfer.effectAllowed = 'move'
  }
}

// 放置节点
const onDrop = (event: DragEvent) => {
  if (!event.dataTransfer) return

  const nodeTypeData = event.dataTransfer.getData('nodeType')
  if (!nodeTypeData) return

  const nodeType = JSON.parse(nodeTypeData)
  
  // 创建新节点
  const newNode: WorkflowNode = {
    id: `${nodeType.type}-${Date.now()}`,
    type: nodeType.type,
    position: { x: event.offsetX, y: event.offsetY },
    data: {
      title: nodeType.label,
      ...(nodeType.type === 'start' ? { variables: [] } : {}),
      ...(nodeType.type === 'llm' ? {
        model: { provider_id: 1, model_id: 'gpt-4', temperature: 0.7 },
        prompt_template: { system: '', user: '' }
      } : {})
    }
  }

  // 添加到图中
  if (!workflow.value) return
  if (!workflow.value.draft_graph) {
    workflow.value.draft_graph = { nodes: [], edges: [] }
  }
  workflow.value.draft_graph.nodes.push(newNode)
  hasUnsavedChanges.value = true

  ElMessage.success(`已添加 ${nodeType.label} 节点`)
}

// 变量操作
const addVariable = () => {
  if (selectedNode.value && selectedNode.value.type === 'start') {
    if (!selectedNode.value.data.variables) {
      selectedNode.value.data.variables = []
    }
    selectedNode.value.data.variables.push({
      name: '',
      type: 'string',
      required: false
    })
  }
}

const removeVariable = (index: number) => {
  if (selectedNode.value?.data?.variables) {
    selectedNode.value.data.variables.splice(index, 1)
  }
}

onMounted(() => {
  loadWorkflow()
})
</script>

<style scoped lang="scss">
.workflow-editor {
  height: 100vh;
  display: flex;
  flex-direction: column;
  background: var(--el-bg-color-page);
}

.editor-toolbar {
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

.toolbar-center {
  display: flex;
  align-items: center;
  gap: 8px;
}

.toolbar-right {
  display: flex;
  align-items: center;
  gap: 8px;
}

.editor-main {
  flex: 1;
  display: flex;
  overflow: hidden;
}

.node-panel {
  width: 220px;
  background: var(--el-bg-color);
  border-right: 1px solid var(--el-border-color-light);
  overflow-y: auto;
}

.panel-title {
  padding: 12px 16px;
  font-weight: 600;
  border-bottom: 1px solid var(--el-border-color-light);
}

.node-categories {
  padding: 8px;
}

.node-category {
  margin-bottom: 16px;
}

.category-title {
  font-size: 12px;
  color: var(--el-text-color-secondary);
  padding: 8px;
  text-transform: uppercase;
}

.node-list {
  display: flex;
  flex-direction: column;
  gap: 4px;
}

.node-item {
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 8px;
  border-radius: 6px;
  cursor: grab;
  transition: background 0.2s;

  &:hover {
    background: var(--el-fill-color-light);
  }

  &:active {
    cursor: grabbing;
  }
}

.node-icon {
  width: 28px;
  height: 28px;
  border-radius: 6px;
  display: flex;
  align-items: center;
  justify-content: center;
  color: white;
}

.node-name {
  font-size: 13px;
}

.canvas-container {
  flex: 1;
  position: relative;
  background: 
    linear-gradient(var(--el-border-color-lighter) 1px, transparent 1px),
    linear-gradient(90deg, var(--el-border-color-lighter) 1px, transparent 1px);
  background-size: 20px 20px;
}

.canvas-placeholder {
  position: absolute;
  inset: 0;
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  color: var(--el-text-color-placeholder);

  p {
    margin-top: 16px;
    font-size: 14px;
  }

  .hint {
    font-size: 12px;
    color: var(--el-text-color-disabled);
  }
}

.config-panel {
  width: 320px;
  background: var(--el-bg-color);
  border-left: 1px solid var(--el-border-color-light);
  overflow-y: auto;
}

.config-content {
  padding: 16px;
}

.variable-list {
  display: flex;
  flex-direction: column;
  gap: 8px;
}

.variable-item {
  display: flex;
  gap: 8px;
}

.debug-panel {
  height: 200px;
  background: var(--el-bg-color);
  border-top: 1px solid var(--el-border-color-light);
}

.panel-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 8px 16px;
  border-bottom: 1px solid var(--el-border-color-light);
}

.panel-body {
  height: calc(100% - 40px);
  overflow: auto;
  padding: 8px 16px;

  pre {
    margin: 0;
    font-size: 12px;
  }
}
</style>

