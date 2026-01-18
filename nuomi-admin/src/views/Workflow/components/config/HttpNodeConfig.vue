<template>
  <div class="http-config">
    <div class="config-section">
      <div class="section-title">请求配置</div>
      <div class="form-item">
        <span class="form-label">方法</span>
        <el-select v-model="modelValue.method" size="small" style="width: 100%">
          <el-option label="GET" value="GET" />
          <el-option label="POST" value="POST" />
          <el-option label="PUT" value="PUT" />
          <el-option label="DELETE" value="DELETE" />
          <el-option label="PATCH" value="PATCH" />
        </el-select>
      </div>
      <div class="form-item">
        <span class="form-label">URL</span>
        <el-input
          v-model="modelValue.url"
          placeholder="https://api.example.com/endpoint"
          size="small"
        />
        <div class="tip">支持变量: {'{'}node.output{'}'}</div>
      </div>
      <div class="form-item">
        <span class="form-label">超时 (秒)</span>
        <el-input-number
          v-model="modelValue.timeout"
          :min="1"
          :max="300"
          size="small"
          style="width: 100%"
        />
      </div>
    </div>

    <div class="config-section">
      <div class="section-title">请求头</div>
      <div class="variable-list">
        <div v-for="(_value, key, index) in modelValue.headers" :key="index" class="variable-item">
          <el-input v-model="headerKeys[index]" placeholder="Header名" size="small" />
          <el-input v-model="modelValue.headers[key]" placeholder="值" size="small" />
          <el-button
            :icon="Delete"
            circle
            size="small"
            type="danger"
            plain
            @click="removeHeader(key)"
          />
        </div>
      </div>
      <el-button type="primary" plain size="small" :icon="Plus" @click="addHeader">
        添加请求头
      </el-button>
    </div>

    <div v-if="['POST', 'PUT', 'PATCH'].includes(modelValue.method)" class="config-section">
      <div class="section-title">请求体</div>
      <el-input
        v-model="bodyStr"
        type="textarea"
        :rows="6"
        placeholder='{"key": "value"}'
        resize="vertical"
      />
      <div class="tip">JSON 格式，支持变量</div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, computed, watch } from 'vue'
import { Delete, Plus } from '@element-plus/icons-vue'

interface Props {
  modelValue: {
    title: string
    method: string
    url: string
    headers: Record<string, string>
    body: any
    timeout: number
  }
}

const props = defineProps<Props>()

const emit = defineEmits<{
  'update:modelValue': [value: any]
}>()

const headerKeys = ref<string[]>([])

// 初始化 header keys
watch(
  () => props.modelValue.headers,
  (headers) => {
    if (headers) {
      headerKeys.value = Object.keys(headers)
    }
  },
  { immediate: true }
)

const bodyStr = computed({
  get: () => {
    try {
      return props.modelValue.body ? JSON.stringify(props.modelValue.body, null, 2) : ''
    } catch {
      return ''
    }
  },
  set: (val: string) => {
    try {
      const body = val ? JSON.parse(val) : null
      emit('update:modelValue', { ...props.modelValue, body })
    } catch {
      // 忽略无效 JSON
    }
  }
})

const addHeader = () => {
  const newKey = `header_${Date.now()}`
  const headers = { ...props.modelValue.headers, [newKey]: '' }
  headerKeys.value.push(newKey)
  emit('update:modelValue', { ...props.modelValue, headers })
}

const removeHeader = (key: string) => {
  const headers = { ...props.modelValue.headers }
  delete headers[key]
  headerKeys.value = headerKeys.value.filter((k) => k !== key)
  emit('update:modelValue', { ...props.modelValue, headers })
}
</script>

<style scoped lang="scss">
@import './config-base.scss';
</style>

