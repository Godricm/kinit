<template>
  <div class="node-panel">
    <div class="panel-header">节点</div>
    <div class="node-categories">
      <!-- 基础节点 -->
      <div class="category">
        <div class="category-title">基础</div>
        <div class="node-items">
          <div
            v-for="node in basicNodes"
            :key="node.type"
            class="node-item"
            :draggable="true"
            @dragstart="onDragStart($event, node)"
          >
            <div class="node-icon" :style="{ backgroundColor: node.color }">
              <el-icon :size="16"><component :is="node.icon" /></el-icon>
            </div>
            <span class="node-label">{{ node.label }}</span>
          </div>
        </div>
      </div>

      <!-- 逻辑节点 -->
      <div class="category">
        <div class="category-title">逻辑控制</div>
        <div class="node-items">
          <div
            v-for="node in logicNodes"
            :key="node.type"
            class="node-item"
            :draggable="true"
            @dragstart="onDragStart($event, node)"
          >
            <div class="node-icon" :style="{ backgroundColor: node.color }">
              <el-icon :size="16"><component :is="node.icon" /></el-icon>
            </div>
            <span class="node-label">{{ node.label }}</span>
          </div>
        </div>
      </div>

      <!-- 功能节点 -->
      <div class="category">
        <div class="category-title">功能</div>
        <div class="node-items">
          <div
            v-for="node in functionNodes"
            :key="node.type"
            class="node-item"
            :draggable="true"
            @dragstart="onDragStart($event, node)"
          >
            <div class="node-icon" :style="{ backgroundColor: node.color }">
              <el-icon :size="16"><component :is="node.icon" /></el-icon>
            </div>
            <span class="node-label">{{ node.label }}</span>
          </div>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import {
  Flag,
  CircleCheck,
  ChatLineRound,
  EditPen,
  SetUp,
  Link,
  Switch,
  RefreshRight,
  Search,
  Document,
  Grid,
  MagicStick,
  Share,
  Warning,
  User,
  Clock,
  Files
} from '@element-plus/icons-vue'

interface NodeType {
  type: string
  label: string
  icon: any
  color: string
}

// 基础节点
const basicNodes: NodeType[] = [
  { type: 'start', label: '开始', icon: Flag, color: '#67c23a' },
  { type: 'end', label: '结束', icon: CircleCheck, color: '#f56c6c' }
]

// 逻辑控制节点
const logicNodes: NodeType[] = [
  { type: 'if_else', label: '条件', icon: Switch, color: '#e6a23c' },
  { type: 'loop', label: '循环', icon: RefreshRight, color: '#909399' },
  { type: 'parallel', label: '并行', icon: Share, color: '#2196f3' },
  { type: 'try_catch', label: '异常处理', icon: Warning, color: '#ff5722' },
  { type: 'human', label: '人工审批', icon: User, color: '#9c27b0' },
  { type: 'wait', label: '等待', icon: Clock, color: '#607d8b' },
  { type: 'subworkflow', label: '子工作流', icon: Files, color: '#00acc1' }
]

// 功能节点
const functionNodes: NodeType[] = [
  { type: 'llm', label: 'LLM', icon: ChatLineRound, color: '#409eff' },
  { type: 'agent', label: 'Agent', icon: MagicStick, color: '#673ab7' },
  { type: 'code', label: '代码', icon: EditPen, color: '#9c27b0' },
  { type: 'tool', label: '工具', icon: SetUp, color: '#ff9800' },
  { type: 'http', label: 'HTTP', icon: Link, color: '#00bcd4' },
  { type: 'database', label: '数据库', icon: Grid, color: '#3f51b5' },
  { type: 'knowledge_retrieval', label: '知识库检索', icon: Search, color: '#8bc34a' },
  { type: 'template', label: '模板', icon: Document, color: '#795548' }
]

const onDragStart = (event: DragEvent, node: NodeType) => {
  if (event.dataTransfer) {
    event.dataTransfer.setData('nodeType', JSON.stringify(node))
    event.dataTransfer.effectAllowed = 'move'
  }
}
</script>

<style scoped lang="scss">
.node-panel {
  width: 200px;
  background: white;
  border-right: 1px solid var(--el-border-color-light);
  display: flex;
  flex-direction: column;
  overflow: hidden;
}

.panel-header {
  padding: 16px;
  font-size: 14px;
  font-weight: 600;
  color: #303133;
  border-bottom: 1px solid var(--el-border-color-light);
}

.node-categories {
  flex: 1;
  overflow-y: auto;
  padding: 12px;
}

.category {
  margin-bottom: 16px;
}

.category-title {
  font-size: 12px;
  color: #909399;
  margin-bottom: 8px;
  font-weight: 500;
}

.node-items {
  display: grid;
  grid-template-columns: repeat(2, 1fr);
  gap: 8px;
}

.node-item {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 6px;
  padding: 10px 8px;
  background: #f5f7fa;
  border-radius: 8px;
  cursor: grab;
  transition: all 0.2s;

  &:hover {
    background: #ecf5ff;
    transform: translateY(-2px);
    box-shadow: 0 2px 8px rgba(0, 0, 0, 0.1);
  }

  &:active {
    cursor: grabbing;
  }
}

.node-icon {
  width: 32px;
  height: 32px;
  border-radius: 8px;
  display: flex;
  align-items: center;
  justify-content: center;
  color: white;
}

.node-label {
  font-size: 11px;
  color: #606266;
  text-align: center;
}
</style>

