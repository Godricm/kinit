<template>
  <div class="template-config">
    <div class="config-section">
      <div class="section-title">模板内容</div>
      <el-input
        v-model="modelValue.template"
        type="textarea"
        :rows="12"
        placeholder="使用 {{变量名}} 引用变量&#10;&#10;示例:&#10;你好，{{start.username}}！&#10;&#10;根据以下上下文回答问题:&#10;{{knowledge_node.context}}&#10;&#10;问题: {{start.question}}"
        resize="vertical"
      />
      <div class="tip">使用 Jinja2 语法: {'{'}变量{'}'}, {% if %}, {% for %}</div>
    </div>

    <div class="config-section">
      <div class="section-title">可用变量</div>
      <div class="variable-hint">
        <p>引用其他节点的输出:</p>
        <ul>
          <li><code>{'{'}start.变量名{'}'}</code> - 开始节点输入</li>
          <li><code>{'{'}node_id.output{'}'}</code> - 节点输出</li>
          <li><code>{'{'}env.变量名{'}'}</code> - 环境变量</li>
          <li><code>{'{'}sys.变量名{'}'}</code> - 系统变量</li>
        </ul>
      </div>
    </div>

    <div class="config-section">
      <div class="section-title">输出配置</div>
      <div class="form-item">
        <span class="form-label">输出变量名</span>
        <el-input
          v-model="modelValue.output_variable"
          placeholder="result"
          size="small"
        />
        <div class="tip">渲染后的文本将存储在此变量中</div>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
interface Props {
  modelValue: {
    title: string
    template: string
    output_variable: string
  }
}

const props = defineProps<Props>()

const emit = defineEmits<{
  'update:modelValue': [value: any]
}>()
</script>

<style scoped lang="scss">
@import './config-base.scss';

.variable-hint {
  font-size: 12px;
  color: #606266;
  background: #f5f7fa;
  padding: 12px;
  border-radius: 4px;

  p {
    margin: 0 0 8px;
  }

  ul {
    margin: 0;
    padding-left: 20px;
  }

  li {
    margin: 4px 0;
  }

  code {
    background: #e4e7ed;
    padding: 2px 6px;
    border-radius: 3px;
    font-family: monospace;
  }
}
</style>

