<template>
  <div class="if-else-config">
    <div class="config-section">
      <div class="section-title">条件配置</div>
      <div class="section-desc">配置条件表达式，满足条件走 "是" 分支</div>

      <div class="condition-list">
        <div
          v-for="(condition, index) in modelValue.conditions"
          :key="index"
          class="condition-item"
        >
          <el-input
            v-model="condition.variable"
            placeholder="变量 {{node.output}}"
            size="small"
          />
          <el-select v-model="condition.operator" size="small" style="width: 100px">
            <el-option label="==" value="==" />
            <el-option label="!=" value="!=" />
            <el-option label=">" value=">" />
            <el-option label=">=" value=">=" />
            <el-option label="<" value="<" />
            <el-option label="<=" value="<=" />
            <el-option label="包含" value="contains" />
            <el-option label="不包含" value="not_contains" />
            <el-option label="为空" value="is_empty" />
            <el-option label="不为空" value="is_not_empty" />
          </el-select>
          <el-input
            v-if="!['is_empty', 'is_not_empty'].includes(condition.operator)"
            v-model="condition.value"
            placeholder="比较值"
            size="small"
          />
          <el-button
            :icon="Delete"
            circle
            size="small"
            type="danger"
            plain
            @click="removeCondition(index)"
          />
        </div>
      </div>

      <el-button type="primary" plain size="small" :icon="Plus" @click="addCondition">
        添加条件
      </el-button>

      <div v-if="modelValue.conditions?.length > 1" class="form-item" style="margin-top: 16px">
        <span class="form-label">条件关系</span>
        <el-radio-group v-model="modelValue.logical_operator">
          <el-radio label="and">全部满足 (AND)</el-radio>
          <el-radio label="or">任一满足 (OR)</el-radio>
        </el-radio-group>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { Delete, Plus } from '@element-plus/icons-vue'

interface Condition {
  variable: string
  operator: string
  value: string
}

interface Props {
  modelValue: {
    title: string
    conditions: Condition[]
    logical_operator: 'and' | 'or'
    cases: Array<{ id: string; condition_id?: string; is_default?: boolean }>
  }
}

const props = defineProps<Props>()

const emit = defineEmits<{
  'update:modelValue': [value: any]
}>()

const addCondition = () => {
  const updated = {
    ...props.modelValue,
    conditions: [
      ...(props.modelValue.conditions || []),
      { variable: '', operator: '==', value: '' }
    ]
  }
  emit('update:modelValue', updated)
}

const removeCondition = (index: number) => {
  const conditions = [...props.modelValue.conditions]
  conditions.splice(index, 1)
  emit('update:modelValue', { ...props.modelValue, conditions })
}
</script>

<style scoped lang="scss">
@import './config-base.scss';

.condition-list {
  display: flex;
  flex-direction: column;
  gap: 8px;
  margin-bottom: 12px;
}

.condition-item {
  display: flex;
  gap: 8px;
  align-items: center;
}
</style>

