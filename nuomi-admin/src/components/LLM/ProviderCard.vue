<template>
  <div
    class="provider-card"
    :class="{
      invalid: !provider.is_valid,
      collapsed: collapsed
    }"
  >
    <!-- 卡片头部 -->
    <div class="card-header">
      <div class="header-left">
        <div class="provider-icon">
          <img v-if="provider.icon" :src="provider.icon" :alt="provider.name" />
          <el-icon v-else :size="24"><Connection /></el-icon>
        </div>
        <div class="provider-info">
          <h3 class="provider-name" :title="provider.name">
            {{ provider.name }}
          </h3>
          <div class="provider-types">
            <el-tag
              v-for="type in getTypeTags(provider.type)"
              :key="type"
              :type="getTypeTagType(type)"
              size="small"
              class="type-tag"
            >
              {{ getTypeText(type) }}
            </el-tag>
          </div>
        </div>
      </div>
      <div class="header-right">
        <el-dropdown trigger="click" @command="handleCommand" @click.stop>
          <el-button link class="more-btn">
            <el-icon><MoreFilled /></el-icon>
          </el-button>
          <template #dropdown>
            <el-dropdown-menu>
              <el-dropdown-item command="edit">
                <el-icon><Edit /></el-icon>
                <span>编辑</span>
              </el-dropdown-item>
              <el-dropdown-item command="test">
                <el-icon><Connection /></el-icon>
                <span>测试连接</span>
              </el-dropdown-item>
              <el-dropdown-item command="delete" divided>
                <el-icon><Delete /></el-icon>
                <span>删除</span>
              </el-dropdown-item>
            </el-dropdown-menu>
          </template>
        </el-dropdown>
      </div>
    </div>

    <!-- 卡片主体 -->
    <div class="card-body" v-if="provider.description">
      <p class="provider-description" :title="provider.description">
        {{ provider.description }}
      </p>
    </div>

    <!-- 卡片底部（折叠状态） -->
    <transition name="collapse">
      <div class="card-footer collapsed-footer" v-if="collapsed" @click="handleToggleModelList">
        <div class="footer-content group">
          <span class="model-count-text">
            {{ hasModelList ? `显示 ${modelList.length} 个模型` : '显示模型' }}
          </span>
          <el-icon v-if="!loading"><ArrowRight /></el-icon>
          <el-icon v-else class="loading-icon"><Loading /></el-icon>
        </div>
      </div>
    </transition>

    <!-- 模型列表（展开状态） -->
    <transition name="expand">
      <div class="model-list" v-if="!collapsed">
        <div class="model-list-header">
          <span class="model-list-title">模型列表 ({{ modelList.length }})</span>
          <div class="header-actions">
            <el-button link size="small" @click="handleAddModel">
              <el-icon><Plus /></el-icon>
              添加
            </el-button>
            <el-button link size="small" @click="handleSyncModels" :loading="loading">
              <el-icon><Refresh /></el-icon>
              同步
            </el-button>
            <el-button link size="small" @click="handleToggleModelList">收起</el-button>
          </div>
        </div>
        <div class="model-list-content" v-loading="loading">
          <div class="model-item" v-for="model in modelList" :key="model.id">
            <div class="model-info">
              <div class="model-header">
                <div class="model-name">{{ model.model_name || model.model_id }}</div>
                <el-tag
                  v-if="model.model_type"
                  size="small"
                  :type="getModelTypeTagType(model.model_type)"
                  class="model-type-tag"
                >
                  {{ getModelTypeText(model.model_type) }}
                </el-tag>
                <el-tag v-else size="small" type="info" class="model-type-tag"> 未知 </el-tag>
              </div>
              <div class="model-meta">
                <span class="model-id">ID: {{ model.model_id }}</span>
                <el-tag :type="model.is_enabled ? 'success' : 'info'" size="small" effect="plain">
                  {{ model.is_enabled ? '启用' : '禁用' }}
                </el-tag>
              </div>
            </div>
            <div class="model-actions">
              <el-switch
                v-model="model.is_enabled"
                :active-value="true"
                :inactive-value="false"
                @change="handleToggleModelEnabled(model)"
                style="margin-right: 8px"
              />
              <el-button link size="small" @click="handleEditModel(model)">
                <el-icon><Edit /></el-icon>
                编辑
              </el-button>
            </div>
          </div>
          <div class="empty-models" v-if="!loading && modelList.length === 0"> 暂无模型 </div>
        </div>
      </div>
    </transition>

    <!-- 添加/编辑模型对话框 -->
    <el-dialog
      v-model="modelDialogVisible"
      :title="modelDialogTitle"
      width="600px"
      append-to-body
      :close-on-click-modal="false"
    >
      <el-form :model="modelForm" label-width="120px">
        <el-form-item label="模型ID" required>
          <el-input
            v-model="modelForm.model_id"
            placeholder="如：gpt-4, claude-3-sonnet"
            :disabled="isEditMode"
          />
          <div class="form-tip">模型ID不可修改</div>
        </el-form-item>
        <el-form-item label="模型名称" required>
          <el-input v-model="modelForm.model_name" placeholder="模型显示名称" />
        </el-form-item>
        <el-form-item label="模型类型" required>
          <el-select v-model="modelForm.model_type" style="width: 100%">
            <el-option label="文本生成 (text)" value="text">
              <div>
                <div style="font-weight: 500">文本生成</div>
                <div style="font-size: 12px; color: #909399">用于对话、推理、文本生成的LLM模型</div>
              </div>
            </el-option>
            <el-option label="向量嵌入 (embedding)" value="embedding">
              <div>
                <div style="font-weight: 500">向量嵌入</div>
                <div style="font-size: 12px; color: #909399">用于文本向量化的Embedding模型</div>
              </div>
            </el-option>
            <el-option label="重排序 (rerank)" value="rerank">
              <div>
                <div style="font-weight: 500">重排序</div>
                <div style="font-size: 12px; color: #909399">用于检索结果重排序的模型</div>
              </div>
            </el-option>
            <el-option label="音频处理 (audio)" value="audio">
              <div>
                <div style="font-weight: 500">音频处理</div>
                <div style="font-size: 12px; color: #909399">用于音频分析、处理的模型</div>
              </div>
            </el-option>
            <el-option label="视频处理 (video)" value="video">
              <div>
                <div style="font-weight: 500">视频处理</div>
                <div style="font-size: 12px; color: #909399">用于视频分析、处理的模型</div>
              </div>
            </el-option>
            <el-option label="语音识别 (speech)" value="speech">
              <div>
                <div style="font-weight: 500">语音识别</div>
                <div style="font-size: 12px; color: #909399">用于语音转文字的ASR模型</div>
              </div>
            </el-option>
            <el-option label="文本转语音 (tts)" value="tts">
              <div>
                <div style="font-weight: 500">文本转语音</div>
                <div style="font-size: 12px; color: #909399">用于文字转语音的TTS模型</div>
              </div>
            </el-option>
            <el-option label="图像生成 (image)" value="image">
              <div>
                <div style="font-weight: 500">图像生成</div>
                <div style="font-size: 12px; color: #909399">用于图像生成的模型</div>
              </div>
            </el-option>
          </el-select>
          <div class="form-tip">同步时自动识别可能不准确，请根据实际情况调整</div>
        </el-form-item>
        <el-form-item label="是否启用">
          <el-switch v-model="modelForm.is_enabled" :active-value="true" :inactive-value="false" />
          <div class="form-tip">控制模型是否在系统中可用</div>
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="modelDialogVisible = false">取消</el-button>
        <el-button type="primary" :loading="modelDialogLoading" @click="handleSaveModel">
          确定
        </el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup lang="ts">
import { ref, computed, reactive } from 'vue'
import {
  Connection,
  MoreFilled,
  Edit,
  Delete,
  ArrowRight,
  Loading,
  Refresh,
  Plus
} from '@element-plus/icons-vue'
import {
  ElMessage,
  ElButton,
  ElIcon,
  ElTag,
  ElDropdown,
  ElDropdownMenu,
  ElDropdownItem,
  ElDialog,
  ElForm,
  ElFormItem,
  ElInput,
  ElSelect,
  ElOption,
  ElSwitch
} from 'element-plus'
import type { ElTagType } from '@/utils/constants'
import {
  getProviderModelListApi,
  syncProviderModelsApi,
  createProviderModelApi,
  updateModelApi
} from '@/api/llm/model'

interface Props {
  provider: {
    id: string | number
    name: string
    type: string
    icon?: string
    description?: string
    is_valid: boolean
    model_count?: number
    [key: string]: any
  }
}

const props = defineProps<Props>()

const emit = defineEmits<{
  edit: [provider: Props['provider']]
  test: [provider: Props['provider']]
  delete: [provider: Props['provider']]
}>()

const collapsed = ref(true)
const loading = ref(false)
const modelList = ref<any[]>([])
const modelDialogVisible = ref(false)
const modelDialogLoading = ref(false)
const isEditMode = ref(false)
const editingModelId = ref<number | null>(null)

const hasModelList = computed(() => modelList.value.length > 0)

// 模型表单（用于添加和编辑）
const modelForm = reactive({
  model_id: '',
  model_name: '',
  model_type: 'text',
  is_enabled: true
})

const modelDialogTitle = computed(() => (isEditMode.value ? '编辑模型' : '添加模型'))

const handleCommand = (command: string) => {
  switch (command) {
    case 'edit':
      emit('edit', props.provider)
      break
    case 'test':
      emit('test', props.provider)
      break
    case 'delete':
      emit('delete', props.provider)
      break
  }
}

const loadModelList = async () => {
  loading.value = true
  try {
    const res = await getProviderModelListApi(Number(props.provider.id))
    if (res.code === 200) {
      modelList.value = res.data || []
    }
  } catch (error: any) {
    ElMessage.error(error.message || '加载模型列表失败')
  } finally {
    loading.value = false
  }
}

const handleToggleModelList = async () => {
  if (!collapsed.value) {
    collapsed.value = true
    return
  }

  // 展开时加载模型列表
  if (modelList.value.length === 0) {
    await loadModelList()
  }
  collapsed.value = false
}

const handleSyncModels = async () => {
  loading.value = true
  try {
    const res = await syncProviderModelsApi(Number(props.provider.id))
    if (res.code === 200) {
      ElMessage.success(res.message || '模型列表同步成功')
      // 重新加载模型列表
      await loadModelList()
    }
  } catch (error: any) {
    ElMessage.error(error.message || '同步失败')
  } finally {
    loading.value = false
  }
}

const handleAddModel = () => {
  // 重置表单
  isEditMode.value = false
  editingModelId.value = null
  modelForm.model_id = ''
  modelForm.model_name = ''
  modelForm.model_type = 'text'
  modelForm.is_enabled = true
  modelDialogVisible.value = true
}

const handleToggleModelEnabled = async (model: any) => {
  // 保存新状态（开关已经通过 v-model 更新了）
  const newEnabledState = model.is_enabled
  try {
    const res = await updateModelApi(model.id, {
      is_enabled: newEnabledState
    })
    if (res.code === 200) {
      ElMessage.success(newEnabledState ? '模型已启用' : '模型已禁用')
    } else {
      // 如果更新失败，恢复原状态
      model.is_enabled = !newEnabledState
      ElMessage.error(res.message || '操作失败')
    }
  } catch (error: any) {
    // 如果更新失败，恢复原状态
    model.is_enabled = !newEnabledState
    ElMessage.error(error.message || '操作失败')
  }
}

const handleEditModel = (model: any) => {
  // 填充表单
  isEditMode.value = true
  editingModelId.value = model.id
  modelForm.model_id = model.model_id
  modelForm.model_name = model.model_name || model.model_id
  modelForm.model_type = model.model_type || 'text'
  // 确保 is_enabled 是布尔值
  modelForm.is_enabled = Boolean(model.is_enabled)
  modelDialogVisible.value = true
}

const handleSaveModel = async () => {
  // 验证表单
  if (!modelForm.model_id || !modelForm.model_name) {
    ElMessage.warning('请填写模型ID和模型名称')
    return
  }

  if (!modelForm.model_type) {
    ElMessage.warning('请选择模型类型')
    return
  }

  modelDialogLoading.value = true
  try {
    let res
    if (isEditMode.value && editingModelId.value) {
      // 编辑模式
      res = await updateModelApi(editingModelId.value, {
        model_name: modelForm.model_name,
        model_type: modelForm.model_type,
        is_enabled: modelForm.is_enabled
      })
    } else {
      // 添加模式
      // 检查 model_id 是否已存在
      const existingModel = modelList.value.find((m) => m.model_id === modelForm.model_id)
      if (existingModel) {
        ElMessage.warning(`模型 ID "${modelForm.model_id}" 已存在`)
        return
      }

      res = await createProviderModelApi(Number(props.provider.id), {
        provider_id: Number(props.provider.id),
        model_id: modelForm.model_id,
        model_name: modelForm.model_name,
        model_type: modelForm.model_type,
        is_enabled: modelForm.is_enabled
      })
    }

    if (res.code === 200) {
      ElMessage.success(isEditMode.value ? '模型更新成功' : '模型添加成功')
      modelDialogVisible.value = false
      // 重新加载模型列表
      await loadModelList()
    } else {
      ElMessage.error(res.message || (isEditMode.value ? '模型更新失败' : '模型添加失败'))
    }
  } catch (error: any) {
    ElMessage.error(error.message || (isEditMode.value ? '模型更新失败' : '模型添加失败'))
  } finally {
    modelDialogLoading.value = false
  }
}

const getTypeTags = (type: string): string[] => {
  // 根据类型返回标签，可以根据实际需求调整
  const typeMap: Record<string, string[]> = {
    openai: ['text', 'embedding'],
    anthropic: ['text'],
    custom: ['text']
  }
  return typeMap[type] || ['text']
}

const getTypeTagType = (type: string): ElTagType => {
  const typeMap: Record<string, ElTagType> = {
    text: 'primary',
    embedding: 'success',
    image: 'warning'
  }
  return typeMap[type] || 'info'
}

const getTypeText = (type: string): string => {
  const typeMap: Record<string, string> = {
    text: '文本',
    embedding: '向量',
    image: '图像',
    openai: 'OpenAI',
    anthropic: 'Anthropic',
    custom: '自定义'
  }
  return typeMap[type] || type
}

const getModelTypeText = (modelType: string | undefined | null): string => {
  if (!modelType) return '未知'
  const typeMap: Record<string, string> = {
    text: '文本',
    embedding: '向量',
    rerank: '重排序',
    audio: '音频',
    video: '视频',
    speech: '语音识别',
    tts: '文本转语音',
    image: '图像'
  }
  return typeMap[modelType] || modelType
}

const getModelTypeTagType = (modelType: string | undefined | null): ElTagType => {
  if (!modelType) return 'info'
  const typeMap: Record<string, ElTagType> = {
    text: 'primary',
    embedding: 'success',
    rerank: 'warning',
    audio: 'info',
    video: 'info',
    speech: 'info',
    tts: 'info',
    image: 'warning'
  }
  return typeMap[modelType] || 'info'
}
</script>

<style scoped lang="scss">
.provider-card {
  background: var(--card-bg);
  border-radius: var(--border-radius-lg);
  border: 0.5px solid var(--border-light);
  box-shadow: var(--shadow-xs);
  transition: all var(--transition-duration-base) var(--transition-ease);
  margin-bottom: var(--spacing-md);
  position: relative;
  // 确保卡片和展开内容在正确的层级
  z-index: auto;

  &.invalid {
    opacity: 0.6;
    background: var(--bg-secondary);
  }

  .card-header {
    display: flex;
    justify-content: space-between;
    align-items: flex-start;
    padding: var(--spacing-md) var(--spacing-md) var(--spacing-sm);
    border-bottom: 1px solid var(--border-lighter);

    .header-left {
      display: flex;
      align-items: flex-start;
      gap: var(--spacing-md);
      flex: 1;

      .provider-icon {
        width: 40px;
        height: 40px;
        border-radius: var(--border-radius-md);
        background: var(--color-primary-light-9);
        display: flex;
        align-items: center;
        justify-content: center;
        flex-shrink: 0;
        overflow: hidden;

        img {
          width: 100%;
          height: 100%;
          object-fit: cover;
        }

        .el-icon {
          color: var(--color-primary);
        }
      }

      .provider-info {
        flex: 1;
        min-width: 0;

        .provider-name {
          font-size: 16px;
          font-weight: 600;
          color: var(--text-primary);
          margin: 0 0 var(--spacing-xs) 0;
          overflow: hidden;
          text-overflow: ellipsis;
          white-space: nowrap;
        }

        .provider-types {
          display: flex;
          gap: var(--spacing-xs);
          flex-wrap: wrap;

          .type-tag {
            font-size: 12px;
          }
        }
      }
    }

    .header-right {
      .more-btn {
        color: var(--text-secondary);
        padding: 4px;

        &:hover {
          color: var(--color-primary);
        }
      }
    }
  }

  .card-body {
    padding: var(--spacing-md);

    .provider-description {
      font-size: 14px;
      color: var(--text-regular);
      line-height: 1.6;
      margin: 0;
      display: -webkit-box;
      -webkit-line-clamp: 2;
      -webkit-box-orient: vertical;
      overflow: hidden;
    }
  }

  .card-footer {
    padding: var(--spacing-sm) var(--spacing-md);
    overflow: hidden;

    &.collapsed-footer {
      border-top: 1px solid var(--border-lighter);
      cursor: pointer;

      .footer-content {
        display: flex;
        align-items: center;
        justify-content: space-between;
        padding: var(--spacing-xs) 0;
        color: var(--text-secondary);
        font-size: 14px;

        &:hover {
          color: var(--color-primary);
          background: var(--state-base-hover);
          border-radius: var(--border-radius-md);
          padding: var(--spacing-xs);
          margin: calc(-1 * var(--spacing-xs));
        }

        .model-count-text {
          flex: 1;
        }

        .el-icon {
          font-size: 16px;
        }

        .loading-icon {
          animation: spin 1s linear infinite;
        }
      }
    }
  }

  .model-list {
    border-top: 1px solid var(--border-lighter);
    padding: var(--spacing-md);
    overflow: visible;
    position: relative;
    background: var(--card-bg);
    border-radius: 0 0 var(--border-radius-lg) var(--border-radius-lg);
    // 确保展开的模型列表在正确的层级
    z-index: 1;

    .model-list-header {
      display: flex;
      justify-content: space-between;
      align-items: center;
      margin-bottom: var(--spacing-md);

      .model-list-title {
        font-size: 14px;
        font-weight: 600;
        color: var(--text-primary);
      }

      .header-actions {
        display: flex;
        align-items: center;
        gap: var(--spacing-xs);
      }
    }

    .model-list-content {
      .model-item {
        display: flex;
        justify-content: space-between;
        align-items: center;
        padding: var(--spacing-md);
        border-radius: var(--border-radius-md);
        margin-bottom: var(--spacing-xs);
        border: 1px solid var(--border-lighter);
        transition: all 0.2s;

        &:hover {
          background: var(--state-base-hover);
          border-color: var(--color-primary-light-5);
        }

        .model-info {
          flex: 1;
          min-width: 0;

          .model-header {
            display: flex;
            align-items: center;
            gap: var(--spacing-sm);
            margin-bottom: var(--spacing-xs);

            .model-name {
              font-size: 15px;
              font-weight: 500;
              color: var(--text-primary);
            }

            .model-type-tag {
              font-weight: 500;
              font-size: 12px;
            }
          }

          .model-meta {
            display: flex;
            gap: var(--spacing-sm);
            align-items: center;
            font-size: 12px;

            .model-id {
              color: var(--text-secondary);
              font-family: 'Monaco', 'Menlo', 'Ubuntu Mono', monospace;
            }
          }
        }

        .model-actions {
          display: flex;
          align-items: center;
          gap: var(--spacing-xs);
          flex-shrink: 0;
        }
      }

      .empty-models {
        text-align: center;
        padding: var(--spacing-lg);
        color: var(--text-secondary);
        font-size: 14px;
      }
    }
  }
}

@keyframes spin {
  from {
    transform: rotate(0deg);
  }
  to {
    transform: rotate(360deg);
  }
}

// 折叠/展开动画
.collapse-enter-active {
  transition: all 0.25s cubic-bezier(0.4, 0, 0.2, 1);
  overflow: hidden;
}

.collapse-leave-active {
  transition: all 0.25s cubic-bezier(0.4, 0, 0.2, 1);
  overflow: hidden;
}

.collapse-enter-from {
  max-height: 0;
  opacity: 0;
  transform: translateY(-10px);
}

.collapse-leave-to {
  max-height: 0;
  opacity: 0;
  transform: translateY(-10px);
}

.collapse-enter-to,
.collapse-leave-from {
  max-height: 100px;
  opacity: 1;
  transform: translateY(0);
}

.expand-enter-active {
  transition: all 0.3s cubic-bezier(0.4, 0, 0.2, 1);
}

.expand-leave-active {
  transition: all 0.25s cubic-bezier(0.4, 0, 0.2, 1);
}

.expand-enter-from {
  max-height: 0;
  opacity: 0;
}

.expand-leave-to {
  max-height: 0;
  opacity: 0;
}

.expand-enter-to,
.expand-leave-from {
  max-height: 800px;
  opacity: 1;
}

.form-tip {
  font-size: 12px;
  color: #909399;
  margin-top: 4px;
  line-height: 1.4;
}
</style>
