<template>
  <div class="flow-canvas-wrapper">
    <VueFlow
      v-model:nodes="nodes"
      v-model:edges="edges"
      :default-viewport="{ zoom: 1, x: 0, y: 0 }"
      :min-zoom="0.2"
      :max-zoom="4"
      :snap-to-grid="true"
      :snap-grid="[20, 20]"
      :connection-mode="ConnectionMode.Loose"
      :delete-key-code="['Backspace', 'Delete']"
      fit-view-on-init
      @node-click="onNodeClick"
      @pane-click="onPaneClick"
      @connect="onConnect"
      @nodes-change="onNodesChange"
      @edges-change="onEdgesChange"
      @drop="onDrop"
      @dragover="onDragOver"
    >
      <!-- 背景 -->
      <Background :pattern-color="'#aaa'" :gap="20" />

      <!-- 控制栏 -->
      <Controls position="bottom-left" />

      <!-- 小地图 -->
      <MiniMap position="bottom-right" :pannable="true" :zoomable="true" />

      <!-- 自定义节点 -->
      <template #node-start="nodeProps">
        <StartNode v-bind="nodeProps" />
      </template>
      <template #node-end="nodeProps">
        <EndNode v-bind="nodeProps" />
      </template>
      <template #node-llm="nodeProps">
        <LLMNode v-bind="nodeProps" />
      </template>
      <template #node-code="nodeProps">
        <CodeNode v-bind="nodeProps" />
      </template>
      <template #node-tool="nodeProps">
        <ToolNode v-bind="nodeProps" />
      </template>
      <template #node-http="nodeProps">
        <HttpNode v-bind="nodeProps" />
      </template>
      <template #node-if_else="nodeProps">
        <IfElseNode v-bind="nodeProps" />
      </template>
      <template #node-loop="nodeProps">
        <LoopNode v-bind="nodeProps" />
      </template>
      <template #node-knowledge_retrieval="nodeProps">
        <KnowledgeNode v-bind="nodeProps" />
      </template>
      <template #node-template="nodeProps">
        <TemplateNode v-bind="nodeProps" />
      </template>
      <template #node-database="nodeProps">
        <DatabaseNode v-bind="nodeProps" />
      </template>
      <template #node-agent="nodeProps">
        <AgentNode v-bind="nodeProps" />
      </template>
      <template #node-parallel="nodeProps">
        <ParallelNode v-bind="nodeProps" />
      </template>
      <template #node-try_catch="nodeProps">
        <TryCatchNode v-bind="nodeProps" />
      </template>
      <template #node-human="nodeProps">
        <HumanNode v-bind="nodeProps" />
      </template>
      <template #node-wait="nodeProps">
        <WaitNode v-bind="nodeProps" />
      </template>
      <template #node-subworkflow="nodeProps">
        <SubworkflowNode v-bind="nodeProps" />
      </template>
    </VueFlow>
  </div>
</template>

<script setup lang="ts">
import { ref, watch } from 'vue'
import { VueFlow, useVueFlow, ConnectionMode } from '@vue-flow/core'
import { Background } from '@vue-flow/background'
import { Controls } from '@vue-flow/controls'
import { MiniMap } from '@vue-flow/minimap'
import type { Node, Edge, Connection, NodeChange, EdgeChange } from '@vue-flow/core'
import '@vue-flow/core/dist/style.css'
import '@vue-flow/core/dist/theme-default.css'
import '@vue-flow/controls/dist/style.css'
import '@vue-flow/minimap/dist/style.css'

// 导入自定义节点
import StartNode from '../nodes/StartNode.vue'
import EndNode from '../nodes/EndNode.vue'
import DatabaseNode from '../nodes/DatabaseNode.vue'
import AgentNode from '../nodes/AgentNode.vue'
import ParallelNode from '../nodes/ParallelNode.vue'
import TryCatchNode from '../nodes/TryCatchNode.vue'
import HumanNode from '../nodes/HumanNode.vue'
import WaitNode from '../nodes/WaitNode.vue'
import SubworkflowNode from '../nodes/SubworkflowNode.vue'
import LLMNode from '../nodes/LLMNode.vue'
import CodeNode from '../nodes/CodeNode.vue'
import ToolNode from '../nodes/ToolNode.vue'
import HttpNode from '../nodes/HttpNode.vue'
import IfElseNode from '../nodes/IfElseNode.vue'
import LoopNode from '../nodes/LoopNode.vue'
import KnowledgeNode from '../nodes/KnowledgeNode.vue'
import TemplateNode from '../nodes/TemplateNode.vue'

interface Props {
  modelValue: {
    nodes: Node[]
    edges: Edge[]
  }
}

const props = defineProps<Props>()

const emit = defineEmits<{
  'update:modelValue': [value: { nodes: Node[]; edges: Edge[] }]
  'node-select': [node: Node | null]
  'graph-change': []
}>()

const { project } = useVueFlow()

// 本地节点和边状态
const nodes = ref<Node[]>(props.modelValue?.nodes || [])
const edges = ref<Edge[]>(props.modelValue?.edges || [])

// 监听外部变化
watch(
  () => props.modelValue,
  (newVal) => {
    if (newVal) {
      nodes.value = newVal.nodes || []
      edges.value = newVal.edges || []
    }
  },
  { deep: true }
)

// 向外同步变化
const syncToParent = () => {
  emit('update:modelValue', {
    nodes: nodes.value,
    edges: edges.value
  })
  emit('graph-change')
}

// 节点点击
const onNodeClick = ({ node }: { node: Node }) => {
  emit('node-select', node)
}

// 画布点击（取消选中）
const onPaneClick = () => {
  emit('node-select', null)
}

// 连接创建
const onConnect = (connection: Connection) => {
  const newEdge: Edge = {
    id: `edge-${connection.source}-${connection.target}-${Date.now()}`,
    source: connection.source!,
    target: connection.target!,
    sourceHandle: connection.sourceHandle || undefined,
    targetHandle: connection.targetHandle || undefined,
    type: 'smoothstep',
    animated: false
  }
  edges.value.push(newEdge)
  syncToParent()
}

// 节点变化
const onNodesChange = (_changes: NodeChange[]) => {
  // Vue Flow 已自动更新 nodes，我们只需同步
  syncToParent()
}

// 边变化
const onEdgesChange = (_changes: EdgeChange[]) => {
  syncToParent()
}

// 拖拽放置
const onDragOver = (event: DragEvent) => {
  event.preventDefault()
  if (event.dataTransfer) {
    event.dataTransfer.dropEffect = 'move'
  }
}

const onDrop = (event: DragEvent) => {
  if (!event.dataTransfer) return

  const nodeTypeData = event.dataTransfer.getData('nodeType')
  if (!nodeTypeData) return

  const nodeType = JSON.parse(nodeTypeData)

  // 计算放置位置
  const { left, top } = (event.target as HTMLElement).getBoundingClientRect()
  const position = project({
    x: event.clientX - left,
    y: event.clientY - top
  })

  // 创建新节点
  const newNode: Node = {
    id: `${nodeType.type}-${Date.now()}`,
    type: nodeType.type,
    position,
    data: getDefaultNodeData(nodeType.type, nodeType.label)
  }

  nodes.value.push(newNode)
  syncToParent()
}

// 获取节点默认数据
const getDefaultNodeData = (type: string, label: string) => {
  const defaults: Record<string, any> = {
    start: {
      title: '开始',
      variables: []
    },
    end: {
      title: '结束',
      outputs: []
    },
    llm: {
      title: 'LLM',
      model: {
        provider_id: null,
        model_id: '',
        temperature: 0.7,
        max_tokens: 2000
      },
      prompt_template: {
        system: '',
        user: ''
      }
    },
    code: {
      title: '代码',
      language: 'python',
      code: '# 在这里编写代码\nresult = "Hello World"',
      variables: [],
      outputs: ['result']
    },
    tool: {
      title: '工具',
      tool_id: null,
      tool_name: '',
      parameters: {}
    },
    http: {
      title: 'HTTP请求',
      method: 'GET',
      url: '',
      headers: {},
      body: null,
      timeout: 30
    },
    if_else: {
      title: '条件',
      conditions: [],
      cases: [
        { id: 'true', condition_id: null },
        { id: 'false', is_default: true }
      ]
    },
    loop: {
      title: '循环',
      loop_type: 'foreach',
      iterator_variable: '',
      max_iterations: 100
    },
    knowledge_retrieval: {
      title: '知识库检索',
      dataset_ids: [],
      query_variable: '',
      top_k: 4,
      score_threshold: 0.7
    },
    template: {
      title: '模板',
      template: ''
    }
  }

  return defaults[type] || { title: label }
}

// 暴露方法
defineExpose({
  addNode: (node: Node) => {
    nodes.value.push(node)
    syncToParent()
  },
  removeNode: (nodeId: string) => {
    nodes.value = nodes.value.filter((n) => n.id !== nodeId)
    edges.value = edges.value.filter((e) => e.source !== nodeId && e.target !== nodeId)
    syncToParent()
  },
  updateNodeData: (nodeId: string, data: any) => {
    const node = nodes.value.find((n) => n.id === nodeId)
    if (node) {
      node.data = { ...node.data, ...data }
      syncToParent()
    }
  }
})
</script>

<style scoped lang="scss">
.flow-canvas-wrapper {
  width: 100%;
  height: 100%;

  :deep(.vue-flow) {
    background: #f8f9fa;
  }

  :deep(.vue-flow__minimap) {
    background: white;
    border: 1px solid var(--el-border-color-light);
    border-radius: 8px;
  }

  :deep(.vue-flow__controls) {
    border: 1px solid var(--el-border-color-light);
    border-radius: 8px;
    box-shadow: 0 2px 8px rgba(0, 0, 0, 0.1);
  }

  :deep(.vue-flow__edge-path) {
    stroke: #b1b1b7;
    stroke-width: 2;
  }

  :deep(.vue-flow__edge.selected .vue-flow__edge-path) {
    stroke: var(--el-color-primary);
  }

  :deep(.vue-flow__connection-line) {
    stroke: var(--el-color-primary);
    stroke-width: 2;
  }
}
</style>

