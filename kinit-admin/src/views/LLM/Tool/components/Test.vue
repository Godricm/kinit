<script setup lang="ts">
/**
 * 工具测试弹窗
 */
import { ref, reactive, watch, computed } from 'vue'
import { ElMessage } from 'element-plus'
import { testToolApi, type Tool, type ToolTestResponse } from '@/api/llm/tool'
import { VideoPlay, Loading } from '@element-plus/icons-vue'

interface Props {
  visible: boolean
  tool: Tool | null
}

const props = defineProps<Props>()
const emit = defineEmits(['update:visible'])

// 状态
const loading = ref(false)
const parametersJson = ref('')
const result = ref<ToolTestResponse | null>(null)

// 参数属性列表
const parametersList = computed(() => {
  if (!props.tool?.parameters?.properties) return []
  
  const properties = props.tool.parameters.properties
  const required = props.tool.parameters.required || []
  
  return Object.entries(properties).map(([name, schema]: [string, any]) => ({
    name,
    type: schema.type,
    description: schema.description || '',
    required: required.includes(name),
    default: schema.default
  }))
})

// 监听弹窗打开
watch(() => props.visible, (val) => {
  if (val && props.tool) {
    // 初始化参数
    const defaultParams: Record<string, any> = {}
    parametersList.value.forEach(param => {
      if (param.default !== undefined) {
        defaultParams[param.name] = param.default
      } else if (param.type === 'string') {
        defaultParams[param.name] = ''
      } else if (param.type === 'number' || param.type === 'integer') {
        defaultParams[param.name] = 0
      } else if (param.type === 'boolean') {
        defaultParams[param.name] = false
      }
    })
    parametersJson.value = JSON.stringify(defaultParams, null, 2)
    result.value = null
  }
})

// 关闭弹窗
const handleClose = () => {
  emit('update:visible', false)
}

// 执行测试
const handleTest = async () => {
  if (!props.tool) return
  
  let params: Record<string, any>
  try {
    params = JSON.parse(parametersJson.value)
  } catch (e) {
    ElMessage.error('参数 JSON 格式错误')
    return
  }
  
  loading.value = true
  result.value = null
  
  try {
    const res = await testToolApi({
      tool_name: props.tool.name,
      parameters: params
    })
    result.value = res.data
  } catch (error: any) {
    result.value = {
      success: false,
      output: '',
      error: error.message || '测试失败',
      latency_ms: 0
    }
  } finally {
    loading.value = false
  }
}
</script>

<template>
  <el-dialog
    :model-value="visible"
    :title="`测试工具: ${tool?.label || ''}`"
    width="700px"
    destroy-on-close
    @close="handleClose"
  >
    <div class="test-container">
      <!-- 工具信息 -->
      <div class="tool-info">
        <div class="info-row">
          <span class="label">工具名称:</span>
          <span class="value">{{ tool?.name }}</span>
        </div>
        <div class="info-row">
          <span class="label">描述:</span>
          <span class="value">{{ tool?.description }}</span>
        </div>
      </div>
      
      <!-- 参数说明 -->
      <div v-if="parametersList.length" class="params-hint">
        <div class="hint-title">参数说明:</div>
        <div v-for="param in parametersList" :key="param.name" class="param-item">
          <span class="param-name">{{ param.name }}</span>
          <span class="param-type">({{ param.type }})</span>
          <span v-if="param.required" class="param-required">*</span>
          <span class="param-desc">- {{ param.description }}</span>
        </div>
      </div>
      
      <!-- 参数输入 -->
      <div class="params-input">
        <div class="input-title">输入参数 (JSON):</div>
        <el-input
          v-model="parametersJson"
          type="textarea"
          :rows="6"
          placeholder="输入 JSON 格式的参数"
        />
      </div>
      
      <!-- 执行按钮 -->
      <div class="action-bar">
        <el-button
          type="primary"
          :loading="loading"
          @click="handleTest"
        >
          <el-icon v-if="!loading"><VideoPlay /></el-icon>
          执行测试
        </el-button>
      </div>
      
      <!-- 结果展示 -->
      <div v-if="result" class="result-section">
        <div class="result-header">
          <span class="result-title">执行结果</span>
          <el-tag :type="result.success ? 'success' : 'danger'" size="small">
            {{ result.success ? '成功' : '失败' }}
          </el-tag>
          <span class="latency">耗时: {{ result.latency_ms.toFixed(2) }}ms</span>
        </div>
        
        <div class="result-content">
          <pre v-if="result.success">{{ result.output }}</pre>
          <pre v-else class="error">{{ result.error || result.output }}</pre>
        </div>
        
        <div v-if="result.data" class="result-data">
          <div class="data-title">结构化数据:</div>
          <pre>{{ JSON.stringify(result.data, null, 2) }}</pre>
        </div>
      </div>
    </div>
    
    <template #footer>
      <el-button @click="handleClose">关闭</el-button>
    </template>
  </el-dialog>
</template>

<style scoped lang="scss">
.test-container {
  max-height: 60vh;
  overflow-y: auto;
}

.tool-info {
  background: var(--el-fill-color-light);
  padding: 12px;
  border-radius: 6px;
  margin-bottom: 16px;
  
  .info-row {
    margin-bottom: 8px;
    
    &:last-child {
      margin-bottom: 0;
    }
    
    .label {
      color: var(--el-text-color-secondary);
      margin-right: 8px;
    }
    
    .value {
      color: var(--el-text-color-primary);
    }
  }
}

.params-hint {
  background: var(--el-color-info-light-9);
  padding: 12px;
  border-radius: 6px;
  margin-bottom: 16px;
  
  .hint-title {
    font-weight: 500;
    margin-bottom: 8px;
  }
  
  .param-item {
    font-size: 13px;
    margin-bottom: 4px;
    
    .param-name {
      font-weight: 500;
      color: var(--el-color-primary);
    }
    
    .param-type {
      color: var(--el-text-color-secondary);
      margin: 0 4px;
    }
    
    .param-required {
      color: var(--el-color-danger);
    }
    
    .param-desc {
      color: var(--el-text-color-regular);
    }
  }
}

.params-input {
  margin-bottom: 16px;
  
  .input-title {
    font-weight: 500;
    margin-bottom: 8px;
  }
}

.action-bar {
  margin-bottom: 16px;
}

.result-section {
  border: 1px solid var(--el-border-color);
  border-radius: 6px;
  overflow: hidden;
  
  .result-header {
    display: flex;
    align-items: center;
    gap: 12px;
    padding: 12px;
    background: var(--el-fill-color-light);
    border-bottom: 1px solid var(--el-border-color);
    
    .result-title {
      font-weight: 500;
    }
    
    .latency {
      margin-left: auto;
      color: var(--el-text-color-secondary);
      font-size: 12px;
    }
  }
  
  .result-content {
    padding: 12px;
    
    pre {
      margin: 0;
      white-space: pre-wrap;
      word-break: break-word;
      font-family: 'Monaco', 'Menlo', monospace;
      font-size: 13px;
      
      &.error {
        color: var(--el-color-danger);
      }
    }
  }
  
  .result-data {
    padding: 12px;
    border-top: 1px solid var(--el-border-color);
    background: var(--el-fill-color-lighter);
    
    .data-title {
      font-weight: 500;
      margin-bottom: 8px;
      font-size: 12px;
      color: var(--el-text-color-secondary);
    }
    
    pre {
      margin: 0;
      font-family: 'Monaco', 'Menlo', monospace;
      font-size: 12px;
      color: var(--el-text-color-regular);
    }
  }
}
</style>

