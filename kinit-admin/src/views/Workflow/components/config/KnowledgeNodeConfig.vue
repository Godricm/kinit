<template>
  <div class="knowledge-config">
    <div class="config-section">
      <div class="section-title">知识库选择</div>
      <el-select
        v-model="modelValue.dataset_ids"
        placeholder="选择知识库"
        size="small"
        style="width: 100%"
        multiple
        filterable
        collapse-tags
        collapse-tags-tooltip
      >
        <el-option
          v-for="dataset in datasets"
          :key="dataset.id"
          :label="dataset.name"
          :value="dataset.id"
        />
      </el-select>
    </div>

    <div class="config-section">
      <div class="section-title">查询配置</div>
      <div class="form-item">
        <span class="form-label">查询变量</span>
        <el-input
          v-model="modelValue.query_variable"
          placeholder="{{start.question}} 或 {{node.text}}"
          size="small"
        />
        <div class="tip">引用包含查询文本的变量</div>
      </div>
      <div class="form-item">
        <span class="form-label">返回数量 (Top K)</span>
        <el-input-number
          v-model="modelValue.top_k"
          :min="1"
          :max="20"
          size="small"
          style="width: 100%"
        />
      </div>
      <div class="form-item">
        <span class="form-label">相似度阈值</span>
        <el-slider
          v-model="modelValue.score_threshold"
          :min="0"
          :max="1"
          :step="0.05"
          show-input
          size="small"
        />
        <div class="tip">只返回相似度高于此阈值的结果</div>
      </div>
    </div>

    <div class="config-section">
      <div class="section-title">输出说明</div>
      <div class="output-hint">
        <p><strong>输出变量:</strong></p>
        <ul>
          <li><code>{'{'}node_id.results{'}'}</code> - 检索结果数组</li>
          <li><code>{'{'}node_id.context{'}'}</code> - 合并后的上下文文本</li>
        </ul>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, onMounted } from 'vue'
import { getDatasetsApi } from '@/api/rag/dataset'

interface Dataset {
  id: number
  name: string
}

interface Props {
  modelValue: {
    title: string
    dataset_ids: number[]
    query_variable: string
    top_k: number
    score_threshold: number
  }
}

const props = defineProps<Props>()

const emit = defineEmits<{
  'update:modelValue': [value: any]
}>()

const datasets = ref<Dataset[]>([])

const loadDatasets = async () => {
  try {
    const res = await getDatasetsApi({ page: 1, limit: 100 })
    if (res.code === 200 && res.data) {
      datasets.value = res.data
    }
  } catch (error) {
    console.error('加载知识库列表失败:', error)
  }
}

onMounted(() => {
  loadDatasets()
})
</script>

<style scoped lang="scss">
@import './config-base.scss';

.output-hint {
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

