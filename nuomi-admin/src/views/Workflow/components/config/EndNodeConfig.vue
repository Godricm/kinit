<template>
  <div class="config-section">
    <div class="section-title">输出变量</div>
    <div class="section-desc">配置工作流的最终输出</div>
    <div class="variable-list">
      <div v-for="(output, index) in modelValue.outputs" :key="index" class="variable-item">
        <el-input v-model="output.name" placeholder="输出变量名" size="small" />
        <el-input v-model="output.value" placeholder="引用变量 {{node.output}}" size="small" />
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
</template>

<script setup lang="ts">
import { Delete, Plus } from '@element-plus/icons-vue'

interface Output {
  name: string
  value: string
}

interface Props {
  modelValue: {
    title: string
    outputs: Output[]
  }
}

const props = defineProps<Props>()

const emit = defineEmits<{
  'update:modelValue': [value: any]
}>()

const addOutput = () => {
  const updated = {
    ...props.modelValue,
    outputs: [...(props.modelValue.outputs || []), { name: '', value: '' }]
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
</style>

