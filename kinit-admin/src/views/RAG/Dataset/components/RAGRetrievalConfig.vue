<template>
  <div class="rag-retrieval-config">
    <!-- 检索策略区域 -->
    <div class="config-section">
      <div class="section-header">
        <div class="section-icon">
          <el-icon><Search /></el-icon>
        </div>
        <div class="section-title">
          <h4>检索策略</h4>
          <p>选择知识库的检索方式</p>
        </div>
      </div>
      <div class="section-content">
        <div class="strategy-grid">
          <div
            v-for="strategy in strategies"
            :key="strategy.value"
            class="strategy-card"
            :class="{ active: config.strategy === strategy.value }"
            @click="config.strategy = strategy.value"
          >
            <div class="strategy-icon-wrapper">
              <el-icon class="strategy-icon">
                <component :is="getStrategyIcon(strategy.value)" />
              </el-icon>
            </div>
            <div class="strategy-content">
              <div class="strategy-header">
                <span class="strategy-name">{{ strategy.label }}</span>
                <el-tag v-if="strategy.recommended" type="success" size="small" effect="dark">
                  推荐
                </el-tag>
              </div>
              <p class="strategy-desc">{{ strategy.description }}</p>
            </div>
            <div class="strategy-check" v-if="config.strategy === strategy.value">
              <el-icon><Check /></el-icon>
            </div>
          </div>
        </div>
      </div>
    </div>

    <!-- 检索参数区域 -->
    <div class="config-section">
      <div class="section-header">
        <div class="section-icon params-icon">
          <el-icon><Aim /></el-icon>
        </div>
        <div class="section-title">
          <h4>检索参数</h4>
          <p>调整检索精度和返回数量</p>
        </div>
      </div>
      <div class="section-content">
        <el-row :gutter="24">
          <el-col :span="12">
            <!-- Top K -->
            <div class="param-card">
              <div class="param-header">
                <div class="param-label">
                  <el-icon><Document /></el-icon>
                  返回 Top K
                </div>
                <div class="param-value">{{ config.top_k }}</div>
              </div>
              <el-slider
                v-model="config.top_k"
                :min="1"
                :max="20"
                :step="1"
                :marks="topKMarks"
                :show-tooltip="false"
              />
              <div class="param-hint">推荐 3-10 个文档</div>
            </div>
          </el-col>
          <el-col :span="12">
            <!-- 相似度阈值 -->
            <div class="param-card">
              <div class="param-header">
                <div class="param-label">
                  <el-icon><Histogram /></el-icon>
                  相似度阈值
                </div>
                <div class="param-value">{{ config.score_threshold.toFixed(2) }}</div>
              </div>
              <el-slider
                v-model="config.score_threshold"
                :min="0"
                :max="1"
                :step="0.05"
                :marks="scoreMarks"
                :show-tooltip="false"
              />
              <div class="param-hint">低于此分数的文档将被过滤</div>
            </div>
          </el-col>
        </el-row>
      </div>
    </div>

    <!-- 重排序区域 -->
    <div class="config-section">
      <div class="section-header">
        <div class="section-icon rerank-icon">
          <el-icon><Sort /></el-icon>
        </div>
        <div class="section-title">
          <h4>重排序</h4>
          <p>使用重排序模型优化检索结果排序</p>
        </div>
        <el-switch
          v-model="config.rerank_enabled"
          active-text="启用"
          inactive-text="关闭"
          class="rerank-switch"
        />
      </div>
      <el-collapse-transition>
        <div v-show="config.rerank_enabled" class="section-content">
          <div class="rerank-info">
            <el-icon class="info-icon"><InfoFilled /></el-icon>
            <span>重排序可以显著提升检索结果的相关性，但会增加少量响应时间</span>
          </div>
          <ModelSelector
            v-model="rerankModelSelection"
            model-type="rerank"
            :show-provider="false"
            model-label="重排序模型"
            model-placeholder="请选择重排序模型"
          />
        </div>
      </el-collapse-transition>
    </div>

    <!-- 高级配置区域 -->
    <div class="config-section advanced-section">
      <div class="section-header clickable" @click="toggleAdvanced">
        <div class="section-icon advanced-icon">
          <el-icon><Setting /></el-icon>
        </div>
        <div class="section-title">
          <h4>高级配置</h4>
          <p>混合检索权重等高级选项</p>
        </div>
        <div class="expand-icon">
          <el-icon :class="{ expanded: advancedExpanded }">
            <ArrowDown />
          </el-icon>
        </div>
      </div>
      <el-collapse-transition>
        <div v-show="advancedExpanded" class="section-content advanced-content">
          <!-- 混合检索权重 -->
          <div v-if="config.strategy === 'hybrid'" class="weight-config">
            <div class="weight-header">
              <span class="weight-title">检索权重配置</span>
              <span class="weight-summary">
                向量 <strong>{{ (config.vector_weight * 100).toFixed(0) }}%</strong> : 关键词
                <strong>{{ (config.bm25_weight * 100).toFixed(0) }}%</strong>
              </span>
            </div>
            <el-row :gutter="24">
              <el-col :span="12">
                <div class="weight-item">
                  <div class="weight-label">
                    <span class="label-dot vector"></span>
                    向量检索权重
                  </div>
                  <el-slider
                    v-model="config.vector_weight"
                    :min="0"
                    :max="1"
                    :step="0.1"
                    :show-tooltip="true"
                    :format-tooltip="(val: number) => `${(val * 100).toFixed(0)}%`"
                  />
                </div>
              </el-col>
              <el-col :span="12">
                <div class="weight-item">
                  <div class="weight-label">
                    <span class="label-dot keyword"></span>
                    关键词检索权重
                  </div>
                  <el-slider
                    v-model="config.bm25_weight"
                    :min="0"
                    :max="1"
                    :step="0.1"
                    :show-tooltip="true"
                    :format-tooltip="(val: number) => `${(val * 100).toFixed(0)}%`"
                  />
                </div>
              </el-col>
            </el-row>
          </div>

          <!-- Multi Query 配置 -->
          <div v-if="config.strategy === 'multi_query'" class="query-config">
            <div class="query-label">生成查询数量</div>
            <el-input-number
              v-model="config.query_count"
              :min="2"
              :max="5"
              :step="1"
              controls-position="right"
              style="width: 200px"
            />
            <span class="query-hint">生成多个相关查询以提升召回率</span>
          </div>

          <!-- 无高级配置提示 -->
          <div
            v-if="config.strategy !== 'hybrid' && config.strategy !== 'multi_query'"
            class="no-advanced"
          >
            <el-icon><InfoFilled /></el-icon>
            <span>当前策略暂无额外高级配置</span>
          </div>
        </div>
      </el-collapse-transition>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, watch, onMounted, nextTick, markRaw } from 'vue'
import {
  ElSelect,
  ElOption,
  ElInputNumber,
  ElSlider,
  ElSwitch,
  ElTag,
  ElIcon,
  ElRow,
  ElCol,
  ElCollapseTransition
} from 'element-plus'
import {
  Search,
  Aim,
  Document,
  Histogram,
  Sort,
  Setting,
  ArrowDown,
  InfoFilled,
  Check,
  Connection,
  DataLine,
  Grid
} from '@element-plus/icons-vue'
import { getRetrievalStrategiesApi, type RetrievalStrategy } from '@/api/rag/config'
import { ModelSelector } from '@/components/Model'

const props = defineProps<{
  modelValue?: any
}>()

const emit = defineEmits<{
  'update:modelValue': [value: any]
}>()

const strategies = ref<RetrievalStrategy[]>([])
const config = ref({
  strategy: 'hybrid',
  top_k: 5,
  score_threshold: 0.7,
  rerank_enabled: true,
  rerank_model: 'bge-reranker-large',
  rerank_model_id: '',
  vector_weight: 0.5,
  bm25_weight: 0.5,
  query_count: 3
})

const advancedExpanded = ref(false)
const isUpdating = ref(false)
const rerankModelSelection = ref<{ provider_id?: number; model_id?: string }>({})

const topKMarks = {
  1: '1',
  5: '5',
  10: '10',
  15: '15',
  20: '20'
}

const scoreMarks = {
  0: '0',
  0.5: '0.5',
  1: '1'
}

const getStrategyIcon = (strategy: string) => {
  const iconMap: Record<string, any> = {
    vector: markRaw(Aim),
    hybrid: markRaw(Connection),
    bm25: markRaw(Search),
    multi_query: markRaw(Grid)
  }
  return iconMap[strategy] || markRaw(Search)
}

const toggleAdvanced = () => {
  advancedExpanded.value = !advancedExpanded.value
}

const loadStrategies = async () => {
  try {
    const res = await getRetrievalStrategiesApi()
    if (res?.code === 200) {
      strategies.value = res.data || []
    }
  } catch (error) {
    console.error('加载检索策略失败:', error)
  }
}

watch(
  () => rerankModelSelection.value,
  (newVal) => {
    if (!isUpdating.value && newVal) {
      isUpdating.value = true
      config.value.rerank_model_id = newVal.model_id || ''
      config.value.rerank_model = newVal.model_id || ''
      nextTick(() => {
        emit('update:modelValue', { ...config.value })
        isUpdating.value = false
      })
    }
  },
  { deep: true }
)

watch(
  () => props.modelValue,
  (newVal) => {
    if (!isUpdating.value && newVal) {
      isUpdating.value = true
      config.value = { ...config.value, ...newVal }
      if (newVal.rerank_model_id || newVal.rerank_model) {
        rerankModelSelection.value = {
          model_id: newVal.rerank_model_id || newVal.rerank_model || undefined
        }
      }
      nextTick(() => {
        isUpdating.value = false
      })
    }
  },
  { immediate: true }
)

watch(
  () => config.value,
  (newVal) => {
    if (!isUpdating.value) {
      isUpdating.value = true
      nextTick(() => {
        emit('update:modelValue', { ...newVal })
        isUpdating.value = false
      })
    }
  },
  { deep: true }
)

onMounted(() => {
  loadStrategies()
  if (props.modelValue) {
    config.value = { ...config.value, ...props.modelValue }
    if (props.modelValue.rerank_model_id || props.modelValue.rerank_model) {
      rerankModelSelection.value = {
        model_id: props.modelValue.rerank_model_id || props.modelValue.rerank_model || undefined
      }
    }
  }
})
</script>

<style scoped lang="scss">
.rag-retrieval-config {
  display: flex;
  flex-direction: column;
  gap: 20px;
  padding: 4px;
}

.config-section {
  background: #fafafa;
  border-radius: 12px;
  border: 1px solid #ebeef5;
  overflow: hidden;
  transition: all 0.3s ease;

  &:hover {
    border-color: #dcdfe6;
    box-shadow: 0 2px 12px rgba(0, 0, 0, 0.04);
  }
}

.section-header {
  display: flex;
  align-items: center;
  gap: 12px;
  padding: 16px 20px;
  background: linear-gradient(135deg, #fff 0%, #fafbfc 100%);
  border-bottom: 1px solid #ebeef5;

  &.clickable {
    cursor: pointer;
    user-select: none;

    &:hover {
      background: linear-gradient(135deg, #f5f7fa 0%, #f0f2f5 100%);
    }
  }
}

.section-icon {
  width: 40px;
  height: 40px;
  border-radius: 10px;
  display: flex;
  align-items: center;
  justify-content: center;
  background: linear-gradient(135deg, #9b59b6 0%, #8e44ad 100%);
  color: white;
  font-size: 18px;
  flex-shrink: 0;

  &.params-icon {
    background: linear-gradient(135deg, #409eff 0%, #337ecc 100%);
  }

  &.rerank-icon {
    background: linear-gradient(135deg, #67c23a 0%, #529b2e 100%);
  }

  &.advanced-icon {
    background: linear-gradient(135deg, #909399 0%, #73767a 100%);
  }
}

.section-title {
  flex: 1;

  h4 {
    margin: 0;
    font-size: 15px;
    font-weight: 600;
    color: #303133;
  }

  p {
    margin: 4px 0 0;
    font-size: 12px;
    color: #909399;
  }
}

.expand-icon {
  color: #909399;
  transition: transform 0.3s ease;

  .expanded {
    transform: rotate(180deg);
  }
}

.rerank-switch {
  margin-left: auto;
}

.section-content {
  padding: 20px;
  background: white;
}

.advanced-content {
  background: #fafbfc;
}

// 策略卡片网格
.strategy-grid {
  display: grid;
  grid-template-columns: repeat(2, 1fr);
  gap: 12px;
}

.strategy-card {
  position: relative;
  display: flex;
  gap: 12px;
  padding: 16px;
  border: 2px solid #ebeef5;
  border-radius: 10px;
  cursor: pointer;
  transition: all 0.2s ease;
  background: #fafbfc;

  &:hover {
    border-color: #c0c4cc;
    background: white;
  }

  &.active {
    border-color: #9b59b6;
    background: linear-gradient(135deg, #f9f0ff 0%, #f5f0ff 100%);

    .strategy-icon-wrapper {
      background: linear-gradient(135deg, #9b59b6 0%, #8e44ad 100%);
      color: white;
    }

    .strategy-name {
      color: #8e44ad;
    }
  }
}

.strategy-icon-wrapper {
  width: 44px;
  height: 44px;
  border-radius: 10px;
  display: flex;
  align-items: center;
  justify-content: center;
  background: #f0f2f5;
  color: #909399;
  font-size: 20px;
  flex-shrink: 0;
  transition: all 0.2s ease;
}

.strategy-content {
  flex: 1;
  min-width: 0;
}

.strategy-header {
  display: flex;
  align-items: center;
  gap: 8px;
  margin-bottom: 4px;
}

.strategy-name {
  font-size: 14px;
  font-weight: 600;
  color: #303133;
}

.strategy-desc {
  font-size: 12px;
  color: #909399;
  margin: 0;
  line-height: 1.5;
}

.strategy-check {
  position: absolute;
  top: 8px;
  right: 8px;
  width: 20px;
  height: 20px;
  border-radius: 50%;
  background: #9b59b6;
  color: white;
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 12px;
}

// 参数卡片
.param-card {
  background: #f5f7fa;
  border-radius: 10px;
  padding: 16px;
}

.param-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  margin-bottom: 12px;
}

.param-label {
  display: flex;
  align-items: center;
  gap: 6px;
  font-size: 13px;
  font-weight: 500;
  color: #606266;

  .el-icon {
    color: #409eff;
  }
}

.param-value {
  font-size: 24px;
  font-weight: 700;
  color: #409eff;
}

.param-hint {
  font-size: 11px;
  color: #909399;
  margin-top: 8px;
  text-align: center;
}

// 重排序信息
.rerank-info {
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 12px 16px;
  background: #f0f9eb;
  border-radius: 8px;
  margin-bottom: 16px;
  font-size: 13px;
  color: #67c23a;

  .info-icon {
    font-size: 16px;
  }
}

// 权重配置
.weight-config {
  background: white;
  border-radius: 10px;
  padding: 16px;
  border: 1px solid #ebeef5;
}

.weight-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  margin-bottom: 16px;
}

.weight-title {
  font-size: 14px;
  font-weight: 500;
  color: #303133;
}

.weight-summary {
  font-size: 13px;
  color: #909399;

  strong {
    color: #409eff;
  }
}

.weight-item {
  .weight-label {
    display: flex;
    align-items: center;
    gap: 8px;
    font-size: 13px;
    color: #606266;
    margin-bottom: 8px;
  }
}

.label-dot {
  width: 8px;
  height: 8px;
  border-radius: 50%;

  &.vector {
    background: #409eff;
  }

  &.keyword {
    background: #67c23a;
  }
}

// Multi Query 配置
.query-config {
  display: flex;
  align-items: center;
  gap: 16px;
  background: white;
  border-radius: 10px;
  padding: 16px;
  border: 1px solid #ebeef5;
}

.query-label {
  font-size: 14px;
  font-weight: 500;
  color: #303133;
}

.query-hint {
  font-size: 12px;
  color: #909399;
}

// 无高级配置
.no-advanced {
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 8px;
  padding: 24px;
  color: #909399;
  font-size: 13px;
}
</style>
