<template>
  <div class="node-config-panel">
    <div v-if="!selectedNode" class="empty-state">
      <el-icon :size="48" color="#c0c4cc"><Setting /></el-icon>
      <p>选择节点以配置属性</p>
    </div>

    <template v-else>
      <div class="config-header">
        <el-input v-model="nodeData.title" placeholder="节点名称" size="small" />
        <el-button type="danger" :icon="Delete" circle size="small" @click="handleDelete" />
      </div>

      <el-scrollbar class="config-content">
        <!-- 开始节点配置 -->
        <template v-if="selectedNode.type === 'start'">
          <StartNodeConfig v-model="nodeData" />
        </template>

        <!-- 结束节点配置 -->
        <template v-else-if="selectedNode.type === 'end'">
          <EndNodeConfig v-model="nodeData" />
        </template>

        <!-- LLM节点配置 -->
        <template v-else-if="selectedNode.type === 'llm'">
          <LLMNodeConfig v-model="nodeData" />
        </template>

        <!-- 代码节点配置 -->
        <template v-else-if="selectedNode.type === 'code'">
          <CodeNodeConfig v-model="nodeData" />
        </template>

        <!-- 工具节点配置 -->
        <template v-else-if="selectedNode.type === 'tool'">
          <ToolNodeConfig v-model="nodeData" />
        </template>

        <!-- HTTP节点配置 -->
        <template v-else-if="selectedNode.type === 'http'">
          <HttpNodeConfig v-model="nodeData" />
        </template>

        <!-- 条件节点配置 -->
        <template v-else-if="selectedNode.type === 'if_else'">
          <IfElseNodeConfig v-model="nodeData" />
        </template>

        <!-- 循环节点配置 -->
        <template v-else-if="selectedNode.type === 'loop'">
          <LoopNodeConfig v-model="nodeData" />
        </template>

        <!-- 知识库检索节点配置 -->
        <template v-else-if="selectedNode.type === 'knowledge_retrieval'">
          <KnowledgeNodeConfig v-model="nodeData" />
        </template>

        <!-- 模板节点配置 -->
        <template v-else-if="selectedNode.type === 'template'">
          <TemplateNodeConfig v-model="nodeData" />
        </template>

        <!-- 数据库节点配置 -->
        <template v-else-if="selectedNode.type === 'database'">
          <DatabaseNodeConfig v-model="nodeData" />
        </template>

        <!-- Agent节点配置 -->
        <template v-else-if="selectedNode.type === 'agent'">
          <AgentNodeConfig v-model="nodeData" />
        </template>
      </el-scrollbar>
    </template>
  </div>
</template>

<script setup lang="ts">
import { ref, watch } from 'vue'
import type { Node } from '@vue-flow/core'
import { Setting, Delete } from '@element-plus/icons-vue'

// 导入各节点配置组件
import StartNodeConfig from './config/StartNodeConfig.vue'
import EndNodeConfig from './config/EndNodeConfig.vue'
import LLMNodeConfig from './config/LLMNodeConfig.vue'
import CodeNodeConfig from './config/CodeNodeConfig.vue'
import ToolNodeConfig from './config/ToolNodeConfig.vue'
import HttpNodeConfig from './config/HttpNodeConfig.vue'
import DatabaseNodeConfig from './config/DatabaseNodeConfig.vue'
import AgentNodeConfig from './config/AgentNodeConfig.vue'
import IfElseNodeConfig from './config/IfElseNodeConfig.vue'
import LoopNodeConfig from './config/LoopNodeConfig.vue'
import KnowledgeNodeConfig from './config/KnowledgeNodeConfig.vue'
import TemplateNodeConfig from './config/TemplateNodeConfig.vue'

interface Props {
  selectedNode: Node | null
}

const props = defineProps<Props>()

const emit = defineEmits<{
  'update:node-data': [nodeId: string, data: any]
  'delete-node': [nodeId: string]
}>()

// 本地节点数据
const nodeData = ref<any>({})

// 监听选中节点变化
watch(
  () => props.selectedNode,
  (node) => {
    if (node) {
      nodeData.value = { ...node.data }
    } else {
      nodeData.value = {}
    }
  },
  { immediate: true, deep: true }
)

// 监听节点数据变化并同步到父组件
watch(
  nodeData,
  (newData) => {
    if (props.selectedNode) {
      emit('update:node-data', props.selectedNode.id, newData)
    }
  },
  { deep: true }
)

const handleDelete = () => {
  if (props.selectedNode) {
    emit('delete-node', props.selectedNode.id)
  }
}
</script>

<style scoped lang="scss">
.node-config-panel {
  width: 320px;
  background: white;
  border-left: 1px solid var(--el-border-color-light);
  display: flex;
  flex-direction: column;
  overflow: hidden;
}

.empty-state {
  flex: 1;
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  color: #c0c4cc;

  p {
    margin-top: 12px;
    font-size: 13px;
  }
}

.config-header {
  padding: 16px;
  display: flex;
  gap: 12px;
  border-bottom: 1px solid var(--el-border-color-light);
}

.config-content {
  flex: 1;
  padding: 16px;
}
</style>

