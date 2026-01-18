<template>
  <div class="code-config">
    <div class="config-section">
      <div class="section-title">语言</div>
      <el-select v-model="modelValue.language" size="small" style="width: 100%">
        <el-option label="Python" value="python" />
        <el-option label="JavaScript" value="javascript" />
      </el-select>
    </div>

    <div class="config-section">
      <div class="section-title">输入变量</div>
      <div class="variable-list">
        <div v-for="(v, index) in modelValue.variables" :key="index" class="variable-item">
          <el-input v-model="v.name" placeholder="变量名" size="small" />
          <el-input v-model="v.value" placeholder="值引用 {{node.output}}" size="small" />
          <el-button
            :icon="Delete"
            circle
            size="small"
            type="danger"
            plain
            @click="removeVariable(index)"
          />
        </div>
      </div>
      <el-button type="primary" plain size="small" :icon="Plus" @click="addVariable">
        添加变量
      </el-button>
    </div>

    <div class="config-section">
      <div class="section-title">代码</div>
      <el-input
        v-model="modelValue.code"
        type="textarea"
        :rows="12"
        placeholder="# 编写代码&#10;# 使用 inputs 字典访问输入变量&#10;# 返回 result 作为输出&#10;result = inputs.get('variable_name', '')"
        resize="vertical"
        class="code-editor"
      />
    </div>

    <div class="config-section">
      <div class="section-title">输出变量</div>
      <div class="variable-list">
        <div v-for="(_output, index) in modelValue.outputs" :key="index" class="variable-item">
          <el-input v-model="modelValue.outputs[index]" placeholder="输出变量名" size="small" />
          <el-button
            :icon="Delete"
            circle
            size="small"
            type="danger"
            plain
            @click="removeOutput(index)"
          />
        </div>
      </div>
      <el-button type="primary" plain size="small" :icon="Plus" @click="addOutput">
        添加输出
      </el-button>
    </div>
  </div>
</template>

<script setup lang="ts">
import { Delete, Plus } from '@element-plus/icons-vue'

interface Props {
  modelValue: {
    title: string
    language: string
    code: string
    variables: Array<{ name: string; value: string }>
    outputs: string[]
  }
}

const props = defineProps<Props>()

const emit = defineEmits<{
  'update:modelValue': [value: any]
}>()

const addVariable = () => {
  const updated = {
    ...props.modelValue,
    variables: [...(props.modelValue.variables || []), { name: '', value: '' }]
  }
  emit('update:modelValue', updated)
}

const removeVariable = (index: number) => {
  const variables = [...props.modelValue.variables]
  variables.splice(index, 1)
  emit('update:modelValue', { ...props.modelValue, variables })
}

const addOutput = () => {
  const updated = {
    ...props.modelValue,
    outputs: [...(props.modelValue.outputs || []), '']
  }
  emit('update:modelValue', updated)
}

const removeOutput = (index: number) => {
  const outputs = [...props.modelValue.outputs]
  outputs.splice(index, 1)
  emit('update:modelValue', { ...props.modelValue, outputs })
}
</script>

<style scoped lang="scss">
@import './config-base.scss';

.code-editor {
  :deep(.el-textarea__inner) {
    font-family: 'Monaco', 'Menlo', 'Consolas', monospace;
    font-size: 12px;
    line-height: 1.5;
    background: #1e1e1e;
    color: #d4d4d4;
  }
}
</style>

