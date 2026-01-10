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
            <div class="model-name">{{ model.model_name || model.model_id }}</div>
            <el-tag :type="model.is_enabled ? 'success' : 'info'" size="small">
              {{ model.is_enabled ? '启用' : '禁用' }}
            </el-tag>
          </div>
          <div class="empty-models" v-if="!loading && modelList.length === 0"> 暂无模型 </div>
        </div>
      </div>
    </transition>

    <!-- 添加模型对话框 - 使用 append-to-body 确保正确的层级 -->
    <el-dialog
      v-model="addModelDialogVisible"
      title="添加模型"
      width="500px"
      append-to-body
      :close-on-click-modal="false"
    >
      <el-form :model="addModelForm" label-width="100px">
        <el-form-item label="模型ID" required>
          <el-input v-model="addModelForm.model_id" placeholder="如：gpt-4, claude-3-sonnet" />
        </el-form-item>
        <el-form-item label="模型名称" required>
          <el-input v-model="addModelForm.model_name" placeholder="模型显示名称" />
        </el-form-item>
        <el-form-item label="模型类型">
          <el-select v-model="addModelForm.model_type" style="width: 100%">
            <el-option label="文本" value="text" />
            <el-option label="向量" value="embedding" />
            <el-option label="图像" value="image" />
          </el-select>
        </el-form-item>
        <el-form-item label="是否启用">
          <el-select v-model="addModelForm.is_enabled" style="width: 100%">
            <el-option :label="true" :value="true">启用</el-option>
            <el-option :label="false" :value="false">禁用</el-option>
          </el-select>
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="addModelDialogVisible = false">取消</el-button>
        <el-button type="primary" :loading="addModelLoading" @click="handleSaveModel">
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
  ElMessageBox
} from 'element-plus'
import {
  getProviderModelListApi,
  syncProviderModelsApi,
  createProviderModelApi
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
const addModelDialogVisible = ref(false)
const addModelLoading = ref(false)

const hasModelList = computed(() => modelList.value.length > 0)

// 添加模型的表单
const addModelForm = reactive({
  model_id: '',
  model_name: '',
  model_type: 'text',
  is_enabled: true
})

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
  addModelForm.model_id = ''
  addModelForm.model_name = ''
  addModelForm.model_type = 'text'
  addModelForm.is_enabled = true
  addModelDialogVisible.value = true
}

const handleSaveModel = async () => {
  // 验证表单
  if (!addModelForm.model_id || !addModelForm.model_name) {
    ElMessage.warning('请填写模型ID和模型名称')
    return
  }

  // 检查 model_id 是否已存在
  const existingModel = modelList.value.find((m) => m.model_id === addModelForm.model_id)
  if (existingModel) {
    ElMessage.warning(`模型 ID "${addModelForm.model_id}" 已存在`)
    return
  }

  addModelLoading.value = true
  try {
    const res = await createProviderModelApi(Number(props.provider.id), {
      provider_id: Number(props.provider.id),
      model_id: addModelForm.model_id,
      model_name: addModelForm.model_name,
      model_type: addModelForm.model_type,
      is_enabled: addModelForm.is_enabled
    })

    if (res.code === 200) {
      ElMessage.success('模型添加成功')
      addModelDialogVisible.value = false
      // 重新加载模型列表
      await loadModelList()
    } else {
      ElMessage.error(res.message || '模型添加失败')
    }
  } catch (error: any) {
    ElMessage.error(error.message || '模型添加失败')
  } finally {
    addModelLoading.value = false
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

const getTypeTagType = (type: string): string => {
  const typeMap: Record<string, string> = {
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
        padding: var(--spacing-sm);
        border-radius: var(--border-radius-md);
        margin-bottom: var(--spacing-xs);

        &:hover {
          background: var(--state-base-hover);
        }

        .model-name {
          font-size: 14px;
          color: var(--text-primary);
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
</style>
