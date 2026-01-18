<template>
  <div class="rag-basic-config">
    <!-- 基本信息区域 -->
    <div class="config-section">
      <div class="section-header">
        <div class="section-icon">
          <el-icon><FolderOpened /></el-icon>
        </div>
        <div class="section-title">
          <h4>基本信息</h4>
          <p>设置知识库的名称和描述</p>
        </div>
      </div>
      <div class="section-content">
        <el-form
          ref="formRef"
          :model="config"
          :rules="rules"
          label-position="top"
          class="basic-form"
        >
          <el-form-item label="知识库名称" prop="name" required>
            <el-input
              v-model="config.name"
              placeholder="请输入知识库名称"
              maxlength="255"
              show-word-limit
              clearable
            >
              <template #prefix>
                <el-icon><Edit /></el-icon>
              </template>
            </el-input>
          </el-form-item>

          <el-form-item label="知识库描述" prop="description">
            <el-input
              v-model="config.description"
              type="textarea"
              placeholder="请输入知识库描述，帮助理解知识库用途"
              :rows="3"
              maxlength="500"
              show-word-limit
            />
          </el-form-item>
        </el-form>
      </div>
    </div>

    <!-- 索引配置区域 -->
    <div class="config-section">
      <div class="section-header">
        <div class="section-icon index-icon">
          <el-icon><DataAnalysis /></el-icon>
        </div>
        <div class="section-title">
          <h4>索引配置</h4>
          <p>选择索引技术影响查询效果和速度</p>
        </div>
      </div>
      <div class="section-content">
        <div class="option-cards">
          <div
            class="option-card"
            :class="{ active: config.indexing_technique === 'high_quality' }"
            @click="config.indexing_technique = 'high_quality'"
          >
            <div class="card-icon high-quality">
              <el-icon><Star /></el-icon>
            </div>
            <div class="card-content">
              <div class="card-title">
                高质量索引
                <el-tag type="success" size="small" effect="dark">推荐</el-tag>
              </div>
              <div class="card-desc">精确匹配，适合复杂查询场景</div>
            </div>
            <div v-if="config.indexing_technique === 'high_quality'" class="card-check">
              <el-icon><Check /></el-icon>
            </div>
          </div>

          <div
            class="option-card"
            :class="{ active: config.indexing_technique === 'economy' }"
            @click="config.indexing_technique = 'economy'"
          >
            <div class="card-icon economy">
              <el-icon><Coin /></el-icon>
            </div>
            <div class="card-content">
              <div class="card-title">经济型索引</div>
              <div class="card-desc">快速匹配，适合简单查询场景</div>
            </div>
            <div v-if="config.indexing_technique === 'economy'" class="card-check">
              <el-icon><Check /></el-icon>
            </div>
          </div>
        </div>
      </div>
    </div>

    <!-- 权限与数据源区域 -->
    <div class="config-section">
      <div class="section-header">
        <div class="section-icon permission-icon">
          <el-icon><Lock /></el-icon>
        </div>
        <div class="section-title">
          <h4>权限与数据源</h4>
          <p>配置知识库访问权限和数据来源</p>
        </div>
      </div>
      <div class="section-content">
        <el-row :gutter="20">
          <el-col :span="12">
            <div class="field-group">
              <div class="field-label">
                <el-icon><User /></el-icon>
                访问权限
                <el-tag size="small" type="info" class="coming-soon-tag">待实现</el-tag>
              </div>
              <div class="permission-notice">
                <div class="notice-card">
                  <el-icon class="notice-icon"><Unlock /></el-icon>
                  <div class="notice-content">
                    <span class="notice-title">当前：公开访问</span>
                    <span class="notice-desc">所有用户可访问此知识库</span>
                  </div>
                </div>
              </div>
            </div>
          </el-col>
          <el-col :span="12">
            <div class="field-group">
              <div class="field-label">
                <el-icon><Upload /></el-icon>
                数据源类型
              </div>
              <div class="source-options">
                <div
                  v-for="source in dataSourceOptions"
                  :key="source.value"
                  class="source-item"
                  :class="{
                    active: config.data_source_type === source.value,
                    disabled: source.disabled
                  }"
                  @click="!source.disabled && (config.data_source_type = source.value)"
                >
                  <el-icon><component :is="source.icon" /></el-icon>
                  <span>{{ source.label }}</span>
                  <el-tag v-if="source.disabled" size="small" type="info">待实现</el-tag>
                </div>
              </div>
            </div>
          </el-col>
        </el-row>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, reactive, watch, onMounted, nextTick, markRaw } from 'vue'
import { ElForm, ElFormItem, ElInput, ElIcon, ElRow, ElCol, ElTag } from 'element-plus'
import {
  FolderOpened,
  Edit,
  DataAnalysis,
  Star,
  Coin,
  Lock,
  Unlock,
  User,
  Upload,
  Check,
  UserFilled,
  Avatar,
  Connection,
  Document,
  Link,
  Cpu
} from '@element-plus/icons-vue'

const props = defineProps<{
  modelValue?: any
}>()

const emit = defineEmits<{
  'update:modelValue': [value: any]
}>()

const formRef = ref()

const config = ref({
  name: '',
  description: '',
  indexing_technique: 'high_quality',
  permission: 'public', // TODO: 权限功能待实现，目前默认公开
  data_source_type: 'manual'
})

const rules = reactive({
  name: [{ required: true, message: '请输入知识库名称', trigger: 'blur' }]
})

// TODO: 权限选项待实现
// const permissionOptions = [
//   { label: '私有', value: 'private', icon: markRaw(Lock) },
//   { label: '公开', value: 'public', icon: markRaw(Unlock) }
// ]

const dataSourceOptions = [
  { label: '手动上传', value: 'manual', icon: markRaw(Document), disabled: false },
  { label: '网站抓取', value: 'website', icon: markRaw(Link), disabled: true },
  { label: 'API 导入', value: 'api', icon: markRaw(Cpu), disabled: true }
]

const isUpdating = ref(false)

// 监听外部值变化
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
  { immediate: true, deep: true }
)

// 监听内部值变化，同步到外部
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

// 暴露验证方法
const validate = async () => {
  if (!formRef.value) return false
  try {
    await formRef.value.validate()
    return true
  } catch {
    return false
  }
}

const resetFields = () => {
  formRef.value?.resetFields()
  config.value = {
    name: '',
    description: '',
    indexing_technique: 'high_quality',
    permission: 'only_me',
    data_source_type: 'manual'
  }
}

onMounted(() => {
  if (props.modelValue) {
    config.value = { ...config.value, ...props.modelValue }
  }
})

defineExpose({ validate, resetFields, formRef })
</script>

<style scoped lang="scss">
.rag-basic-config {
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
}

.section-icon {
  width: 40px;
  height: 40px;
  border-radius: 10px;
  display: flex;
  align-items: center;
  justify-content: center;
  background: linear-gradient(135deg, #409eff 0%, #337ecc 100%);
  color: white;
  font-size: 18px;
  flex-shrink: 0;

  &.index-icon {
    background: linear-gradient(135deg, #e6a23c 0%, #cf9236 100%);
  }

  &.permission-icon {
    background: linear-gradient(135deg, #67c23a 0%, #529b2e 100%);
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

.section-content {
  padding: 20px;
  background: white;
}

// 基础表单样式
.basic-form {
  :deep(.el-form-item__label) {
    font-weight: 500;
    color: #303133;
  }

  :deep(.el-input__wrapper),
  :deep(.el-textarea__inner) {
    border-radius: 8px;
  }
}

// 索引选项卡片
.option-cards {
  display: grid;
  grid-template-columns: repeat(2, 1fr);
  gap: 16px;
}

.option-card {
  position: relative;
  display: flex;
  align-items: center;
  gap: 16px;
  padding: 20px;
  border: 2px solid #ebeef5;
  border-radius: 12px;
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

    .card-title {
      color: #409eff;
    }
  }
}

.card-icon {
  width: 48px;
  height: 48px;
  border-radius: 12px;
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 24px;
  flex-shrink: 0;

  &.high-quality {
    background: linear-gradient(135deg, #fef0c7 0%, #fde68a 100%);
    color: #d97706;
  }

  &.economy {
    background: linear-gradient(135deg, #e0f2fe 0%, #bae6fd 100%);
    color: #0284c7;
  }
}

.card-content {
  flex: 1;
}

.card-title {
  display: flex;
  align-items: center;
  gap: 8px;
  font-size: 15px;
  font-weight: 600;
  color: #303133;
  margin-bottom: 4px;
}

.card-desc {
  font-size: 13px;
  color: #909399;
}

.card-check {
  position: absolute;
  top: 12px;
  right: 12px;
  width: 24px;
  height: 24px;
  border-radius: 50%;
  background: #409eff;
  color: white;
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 14px;
}

// 权限与数据源
.field-group {
  background: #f5f7fa;
  border-radius: 10px;
  padding: 16px;
}

.field-label {
  display: flex;
  align-items: center;
  gap: 6px;
  font-size: 14px;
  font-weight: 500;
  color: #303133;
  margin-bottom: 12px;

  .el-icon {
    color: #409eff;
  }

  .coming-soon-tag {
    margin-left: 4px;
  }
}

// 权限待实现提示
.permission-notice {
  .notice-card {
    display: flex;
    align-items: center;
    gap: 12px;
    padding: 16px;
    background: linear-gradient(135deg, #f0f9ff 0%, #e0f2fe 100%);
    border: 1px solid #bae6fd;
    border-radius: 8px;
  }

  .notice-icon {
    font-size: 24px;
    color: #0ea5e9;
  }

  .notice-content {
    display: flex;
    flex-direction: column;
    gap: 2px;
  }

  .notice-title {
    font-size: 14px;
    font-weight: 600;
    color: #0369a1;
  }

  .notice-desc {
    font-size: 12px;
    color: #0284c7;
  }
}

.source-options {
  display: flex;
  flex-direction: column;
  gap: 8px;
}

.permission-item,
.source-item {
  display: flex;
  align-items: center;
  gap: 10px;
  padding: 12px 16px;
  border: 2px solid transparent;
  border-radius: 8px;
  background: white;
  cursor: pointer;
  transition: all 0.2s ease;
  font-size: 14px;
  color: #606266;

  .el-icon {
    color: #909399;
    font-size: 16px;
  }

  &:hover {
    background: #f5f7fa;
  }

  &.active {
    border-color: #409eff;
    background: #ecf5ff;
    color: #409eff;

    .el-icon {
      color: #409eff;
    }
  }

  &.disabled {
    opacity: 0.6;
    cursor: not-allowed;

    &:hover {
      background: white;
    }
  }
}
</style>
