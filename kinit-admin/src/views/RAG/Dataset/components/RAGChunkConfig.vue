<template>
  <div class="rag-chunk-config">
    <!-- 分块策略区域 -->
    <div class="config-section">
      <div class="section-header">
        <div class="section-icon">
          <el-icon><Scissor /></el-icon>
        </div>
        <div class="section-title">
          <h4>分块策略</h4>
          <p>选择文档分块的处理方式</p>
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
            <div class="strategy-header">
              <span class="strategy-name">{{ strategy.label }}</span>
              <el-tag v-if="strategy.recommended" type="success" size="small" effect="dark">
                推荐
              </el-tag>
            </div>
            <p class="strategy-desc">{{ strategy.description }}</p>
            <div class="strategy-check" v-if="config.strategy === strategy.value">
              <el-icon><Check /></el-icon>
            </div>
          </div>
        </div>
      </div>
    </div>

    <!-- 分块参数区域 -->
    <div class="config-section">
      <div class="section-header">
        <div class="section-icon params-icon">
          <el-icon><Histogram /></el-icon>
        </div>
        <div class="section-title">
          <h4>分块参数</h4>
          <p>调整分块大小和重叠设置</p>
        </div>
      </div>
      <div class="section-content">
        <!-- 分块大小 -->
        <div class="param-group">
          <div class="param-header">
            <div class="param-label">
              <el-icon><Document /></el-icon>
              分块大小
            </div>
            <div class="param-value">
              <span class="value-number">{{ config.chunk_size }}</span>
              <span class="value-unit">字符</span>
            </div>
          </div>
          <div class="param-control">
            <el-slider
              v-model="config.chunk_size"
              :min="100"
              :max="3000"
              :step="100"
              :marks="chunkSizeMarks"
              :show-tooltip="false"
            />
          </div>
          <div class="param-hint">
            <el-icon><InfoFilled /></el-icon>
            推荐 500-1500 字符，根据文档类型调整
          </div>
        </div>

        <!-- 分块重叠 -->
        <div class="param-group">
          <div class="param-header">
            <div class="param-label">
              <el-icon><CopyDocument /></el-icon>
              分块重叠
            </div>
            <div class="param-value">
              <span class="value-number">{{ config.chunk_overlap }}</span>
              <span class="value-unit">字符</span>
            </div>
          </div>
          <div class="param-control">
            <el-slider
              v-model="config.chunk_overlap"
              :min="0"
              :max="500"
              :step="50"
              :marks="overlapMarks"
              :show-tooltip="false"
            />
          </div>
          <div class="param-hint">
            <el-icon><InfoFilled /></el-icon>
            推荐分块大小的 10-20%，保持上下文连贯
          </div>
        </div>

        <!-- 分隔符选择 -->
        <div v-if="config.strategy === 'recursive'" class="param-group">
          <div class="param-header">
            <div class="param-label">
              <el-icon><MoreFilled /></el-icon>
              分隔符
            </div>
          </div>
          <el-select
            v-model="config.separators"
            multiple
            collapse-tags
            collapse-tags-tooltip
            placeholder="选择分隔符（按优先级排序）"
            style="width: 100%"
          >
            <el-option label="段落分隔 (\\n\\n)" value="\n\n" />
            <el-option label="换行符 (\\n)" value="\n" />
            <el-option label="句号 (。)" value="。" />
            <el-option label="感叹号 (！)" value="！" />
            <el-option label="问号 (？)" value="？" />
            <el-option label="英文句号 (.)" value="." />
            <el-option label="空格 ( )" value=" " />
            <el-option label="无分隔符" value="" />
          </el-select>
        </div>

        <!-- 过滤选项 -->
        <div class="filter-options">
          <el-checkbox v-model="config.filter_empty_chunks" class="filter-checkbox">
            <span class="checkbox-label">
              <el-icon><Delete /></el-icon>
              过滤空分块
            </span>
          </el-checkbox>
          <el-checkbox v-model="config.filter_duplicates" class="filter-checkbox">
            <span class="checkbox-label">
              <el-icon><DocumentRemove /></el-icon>
              过滤重复分块
            </span>
          </el-checkbox>
        </div>
      </div>
    </div>

    <!-- 高级配置区域 -->
    <div class="config-section advanced-section">
      <div class="section-header clickable" @click="toggleAdvanced">
        <div class="section-icon advanced-icon">
          <el-icon><Setting /></el-icon>
        </div>
        <div class="section-title">
          <h4>高级配置</h4>
          <p>更多分块处理选项</p>
        </div>
        <div class="expand-icon">
          <el-icon :class="{ expanded: advancedExpanded }">
            <ArrowDown />
          </el-icon>
        </div>
      </div>
      <el-collapse-transition>
        <div v-show="advancedExpanded" class="section-content advanced-content">
          <el-row :gutter="20">
            <el-col :span="12">
              <div class="advanced-item">
                <div class="item-label">长度计算方式</div>
                <el-radio-group v-model="config.length_function" class="length-radio">
                  <el-radio-button label="len">
                    <el-icon><EditPen /></el-icon>
                    字符数
                  </el-radio-button>
                  <el-radio-button label="tiktoken">
                    <el-icon><Coin /></el-icon>
                    Token数
                  </el-radio-button>
                </el-radio-group>
              </div>
            </el-col>
            <el-col :span="12">
              <div class="advanced-item">
                <div class="item-label">添加索引信息</div>
                <div class="index-options">
                  <el-checkbox v-model="config.add_start_index" size="small">起始索引</el-checkbox>
                  <el-checkbox v-model="config.add_end_index" size="small">结束索引</el-checkbox>
                  <el-checkbox v-model="config.add_chunk_hash" size="small">分块哈希</el-checkbox>
                </div>
              </div>
            </el-col>
          </el-row>

          <div v-if="config.strategy === 'semantic'" class="advanced-item" style="margin-top: 16px">
            <div class="item-label">语义相似度阈值</div>
            <div class="similarity-control">
              <el-slider
                v-model="config.similarity_threshold"
                :min="0.5"
                :max="1.0"
                :step="0.05"
                :show-tooltip="true"
                style="flex: 1"
              />
              <span class="similarity-value">{{ config.similarity_threshold }}</span>
            </div>
          </div>
        </div>
      </el-collapse-transition>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, computed, watch, onMounted, nextTick } from 'vue'
import {
  ElSelect,
  ElOption,
  ElSlider,
  ElCheckbox,
  ElRadioGroup,
  ElRadioButton,
  ElTag,
  ElIcon,
  ElRow,
  ElCol,
  ElCollapseTransition
} from 'element-plus'
import {
  Scissor,
  Histogram,
  Document,
  CopyDocument,
  MoreFilled,
  Delete,
  DocumentRemove,
  Setting,
  ArrowDown,
  EditPen,
  Coin,
  InfoFilled,
  Check
} from '@element-plus/icons-vue'
import { getChunkStrategiesApi, type ChunkStrategy } from '@/api/rag/config'

const props = defineProps<{
  modelValue?: any
}>()

const emit = defineEmits<{
  'update:modelValue': [value: any]
}>()

const strategies = ref<ChunkStrategy[]>([])
const config = ref({
  strategy: 'recursive',
  chunk_size: 1000,
  chunk_overlap: 200,
  separators: ['\n\n', '\n', '。', '！', '？', '.', ' ', ''],
  filter_empty_chunks: true,
  filter_duplicates: true,
  length_function: 'len',
  add_start_index: true,
  add_end_index: true,
  add_chunk_hash: true,
  similarity_threshold: 0.85
})

const advancedExpanded = ref(false)
const isUpdating = ref(false)

const chunkSizeMarks = {
  500: '500',
  1000: '1000',
  1500: '1500',
  2000: '2000',
  2500: '2500'
}

const overlapMarks = {
  0: '0',
  100: '100',
  200: '200',
  300: '300',
  400: '400'
}

const toggleAdvanced = () => {
  advancedExpanded.value = !advancedExpanded.value
}

const loadStrategies = async () => {
  try {
    const res = await getChunkStrategiesApi()
    if (res?.code === 200) {
      strategies.value = res.data || []
    }
  } catch (error) {
    console.error('加载分块策略失败:', error)
  }
}

watch(
  () => props.modelValue,
  (newVal) => {
    if (!isUpdating.value && newVal) {
      isUpdating.value = true
      config.value = { ...config.value, ...newVal }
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
  }
})
</script>

<style scoped lang="scss">
.rag-chunk-config {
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
  background: linear-gradient(135deg, #e6a23c 0%, #cf9236 100%);
  color: white;
  font-size: 18px;
  flex-shrink: 0;

  &.params-icon {
    background: linear-gradient(135deg, #409eff 0%, #337ecc 100%);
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
  grid-template-columns: repeat(auto-fill, minmax(200px, 1fr));
  gap: 12px;
}

.strategy-card {
  position: relative;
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
    border-color: #409eff;
    background: linear-gradient(135deg, #ecf5ff 0%, #f0f9ff 100%);

    .strategy-name {
      color: #409eff;
    }
  }
}

.strategy-header {
  display: flex;
  align-items: center;
  gap: 8px;
  margin-bottom: 8px;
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
  background: #409eff;
  color: white;
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 12px;
}

// 参数组
.param-group {
  margin-bottom: 24px;

  &:last-child {
    margin-bottom: 0;
  }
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
  font-size: 14px;
  font-weight: 500;
  color: #303133;

  .el-icon {
    color: #409eff;
  }
}

.param-value {
  display: flex;
  align-items: baseline;
  gap: 4px;

  .value-number {
    font-size: 20px;
    font-weight: 600;
    color: #409eff;
  }

  .value-unit {
    font-size: 12px;
    color: #909399;
  }
}

.param-control {
  padding: 0 8px;
}

.param-hint {
  display: flex;
  align-items: center;
  gap: 6px;
  margin-top: 8px;
  font-size: 12px;
  color: #909399;

  .el-icon {
    color: #c0c4cc;
  }
}

// 过滤选项
.filter-options {
  display: flex;
  gap: 24px;
  padding: 16px;
  background: #f5f7fa;
  border-radius: 8px;
  margin-top: 16px;
}

.filter-checkbox {
  .checkbox-label {
    display: flex;
    align-items: center;
    gap: 6px;

    .el-icon {
      color: #909399;
    }
  }
}

// 高级配置
.advanced-item {
  .item-label {
    font-size: 13px;
    font-weight: 500;
    color: #606266;
    margin-bottom: 12px;
  }
}

.length-radio {
  :deep(.el-radio-button__inner) {
    display: flex;
    align-items: center;
    gap: 6px;
  }
}

.index-options {
  display: flex;
  gap: 16px;
}

.similarity-control {
  display: flex;
  align-items: center;
  gap: 16px;

  .similarity-value {
    font-size: 16px;
    font-weight: 600;
    color: #409eff;
    min-width: 40px;
  }
}
</style>
