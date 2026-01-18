<template>
  <div class="config-section">
    <div class="section-title">输入变量</div>
    <div class="variable-list">
      <div v-for="(variable, index) in modelValue.variables" :key="index" class="variable-item">
        <el-input v-model="variable.name" placeholder="变量名" size="small" />
        <el-select v-model="variable.type" placeholder="类型" size="small" style="width: 100px">
          <el-option label="字符串" value="string" />
          <el-option label="数字" value="number" />
          <el-option label="布尔" value="boolean" />
          <el-option label="数组" value="array" />
          <el-option label="对象" value="object" />
        </el-select>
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
</template>

<script setup lang="ts">
import { Delete, Plus } from '@element-plus/icons-vue'

interface Variable {
  name: string
  type: string
}

interface Props {
  modelValue: {
    title: string
    variables: Variable[]
  }
}

const props = defineProps<Props>()

const emit = defineEmits<{
  'update:modelValue': [value: any]
}>()

const addVariable = () => {
  const updated = {
    ...props.modelValue,
    variables: [...(props.modelValue.variables || []), { name: '', type: 'string' }]
  }
  emit('update:modelValue', updated)
}

const removeVariable = (index: number) => {
  const variables = [...props.modelValue.variables]
  variables.splice(index, 1)
  emit('update:modelValue', { ...props.modelValue, variables })
}
</script>

<style scoped lang="scss">
@import './config-base.scss';
</style>

