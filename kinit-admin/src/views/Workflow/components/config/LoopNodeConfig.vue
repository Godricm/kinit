<template>
  <div class="loop-config">
    <div class="config-section">
      <div class="section-title">循环类型</div>
      <el-select v-model="modelValue.loop_type" size="small" style="width: 100%">
        <el-option label="遍历数组 (ForEach)" value="foreach" />
        <el-option label="条件循环 (While)" value="while" />
        <el-option label="固定次数 (Times)" value="times" />
      </el-select>
    </div>

    <!-- ForEach 配置 -->
    <template v-if="modelValue.loop_type === 'foreach'">
      <div class="config-section">
        <div class="section-title">遍历配置</div>
        <div class="form-item">
          <span class="form-label">数组变量</span>
          <el-input
            v-model="modelValue.iterator_variable"
            placeholder="{{node.array_output}}"
            size="small"
          />
          <div class="tip">引用包含数组的变量</div>
        </div>
        <div class="form-item">
          <span class="form-label">当前项变量名</span>
          <el-input
            v-model="modelValue.item_variable"
            placeholder="item"
            size="small"
          />
          <div class="tip">循环体内使用 {'{'}loop.item{'}'} 访问当前项</div>
        </div>
        <div class="form-item">
          <span class="form-label">索引变量名</span>
          <el-input
            v-model="modelValue.index_variable"
            placeholder="index"
            size="small"
          />
          <div class="tip">循环体内使用 {'{'}loop.index{'}'} 访问当前索引</div>
        </div>
      </div>
    </template>

    <!-- While 配置 -->
    <template v-if="modelValue.loop_type === 'while'">
      <div class="config-section">
        <div class="section-title">条件配置</div>
        <div class="form-item">
          <span class="form-label">继续条件</span>
          <el-input
            v-model="modelValue.condition"
            placeholder="{{node.should_continue}} == true"
            size="small"
          />
          <div class="tip">满足条件时继续循环</div>
        </div>
      </div>
    </template>

    <!-- Times 配置 -->
    <template v-if="modelValue.loop_type === 'times'">
      <div class="config-section">
        <div class="section-title">次数配置</div>
        <div class="form-item">
          <span class="form-label">循环次数</span>
          <el-input-number
            v-model="modelValue.times"
            :min="1"
            :max="1000"
            size="small"
            style="width: 100%"
          />
        </div>
      </div>
    </template>

    <!-- 通用配置 -->
    <div class="config-section">
      <div class="section-title">安全限制</div>
      <div class="form-item">
        <span class="form-label">最大迭代次数</span>
        <el-input-number
          v-model="modelValue.max_iterations"
          :min="1"
          :max="10000"
          size="small"
          style="width: 100%"
        />
        <div class="tip">防止无限循环</div>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
interface Props {
  modelValue: {
    title: string
    loop_type: 'foreach' | 'while' | 'times'
    iterator_variable: string
    item_variable: string
    index_variable: string
    condition: string
    times: number
    max_iterations: number
  }
}

const props = defineProps<Props>()

const emit = defineEmits<{
  'update:modelValue': [value: any]
}>()
</script>

<style scoped lang="scss">
@import './config-base.scss';
</style>

