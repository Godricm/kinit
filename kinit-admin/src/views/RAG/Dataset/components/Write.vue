<template>
  <Dialog v-model="dialogVisible" :title="dialogTitle" width="900px" @closed="handleClosed">
    <el-tabs v-model="activeTab" class="rag-config-tabs">
      <!-- 基础配置标签 -->
      <el-tab-pane label="基础配置" name="basic">
        <RAGBasicConfig ref="basicConfigRef" v-model="basicConfig" />
      </el-tab-pane>

      <!-- RAG配置标签 -->
      <el-tab-pane label="Embedding配置" name="embedding">
        <RAGEmbeddingConfig v-model="embeddingConfig" />
      </el-tab-pane>

      <el-tab-pane label="分块配置" name="chunk">
        <RAGChunkConfig v-model="chunkConfig" />
      </el-tab-pane>

      <el-tab-pane label="检索配置" name="retrieval">
        <RAGRetrievalConfig v-model="retrievalConfig" />
      </el-tab-pane>
    </el-tabs>

    <template #footer>
      <ElButton @click="dialogVisible = false">取消</ElButton>
      <ElButton :loading="loading" type="primary" @click="handleSubmit">确定</ElButton>
    </template>
  </Dialog>
</template>

<script setup lang="tsx">
import { ref } from 'vue'
import { ElButton, ElMessage, ElTabs, ElTabPane } from 'element-plus'
import { Dialog } from '@/components/Dialog'
import { createDatasetApi, updateDatasetApi } from '@/api/rag/dataset'
import RAGBasicConfig from './RAGBasicConfig.vue'
import RAGEmbeddingConfig from './RAGEmbeddingConfig.vue'
import RAGChunkConfig from './RAGChunkConfig.vue'
import RAGRetrievalConfig from './RAGRetrievalConfig.vue'

const emit = defineEmits(['refresh'])

const dialogVisible = ref(false)
const dialogTitle = ref('')
const actionType = ref<'create' | 'edit'>('create')
const loading = ref(false)
const currentRow = ref<any>(null)
const activeTab = ref('basic')

// 基础配置组件引用
const basicConfigRef = ref()

// 配置数据
const basicConfig = ref({
  name: '',
  description: '',
  indexing_technique: 'high_quality',
  permission: 'public', // TODO: 权限功能待实现，目前默认公开
  data_source_type: 'manual'
})
const embeddingConfig = ref<any>({})
const chunkConfig = ref<any>({})
const retrievalConfig = ref<any>({})

const open = async (type: 'create' | 'edit', row?: any) => {
  actionType.value = type
  dialogTitle.value = type === 'create' ? '新增知识库' : '编辑知识库'
  dialogVisible.value = true
  currentRow.value = row
  activeTab.value = 'basic'

  // 如果是创建模式，初始化配置对象为默认值
  if (type === 'create') {
    basicConfig.value = {
      name: '',
      description: '',
      indexing_technique: 'high_quality',
      permission: 'only_me',
      data_source_type: 'manual'
    }
    embeddingConfig.value = {}
    chunkConfig.value = {
      strategy: 'recursive',
      chunk_size: 1000,
      chunk_overlap: 200
    }
    retrievalConfig.value = {
      strategy: 'hybrid',
      top_k: 5,
      score_threshold: 0.7
    }
  }

  if (type === 'edit' && row) {
    // 加载基础配置
    basicConfig.value = {
      name: row.name || '',
      description: row.description || '',
      indexing_technique: row.indexing_technique || 'high_quality',
      permission: row.permission || 'only_me',
      data_source_type: row.data_source_type || 'manual'
    }

    // 加载RAG配置
    try {
      if (row.embedding_config) {
        embeddingConfig.value =
          typeof row.embedding_config === 'string'
            ? JSON.parse(row.embedding_config)
            : row.embedding_config
      } else {
        embeddingConfig.value = {}
      }
    } catch (e) {
      console.warn('解析 embedding_config 失败:', e)
      embeddingConfig.value = {}
    }

    try {
      if (row.chunk_config) {
        chunkConfig.value =
          typeof row.chunk_config === 'string' ? JSON.parse(row.chunk_config) : row.chunk_config
      } else {
        chunkConfig.value = {}
      }
    } catch (e) {
      console.warn('解析 chunk_config 失败:', e)
      chunkConfig.value = {}
    }

    try {
      if (row.retrieval_config) {
        retrievalConfig.value =
          typeof row.retrieval_config === 'string'
            ? JSON.parse(row.retrieval_config)
            : row.retrieval_config
      } else {
        retrievalConfig.value = {}
      }
    } catch (e) {
      console.warn('解析 retrieval_config 失败:', e)
      retrievalConfig.value = {}
    }
  }
}

const handleSubmit = async () => {
  // 验证基础配置
  const isValid = await basicConfigRef.value?.validate()
  if (!isValid) {
    activeTab.value = 'basic'
    ElMessage.warning('请先填写基础配置中的必填项')
    return
  }

  loading.value = true
  try {
    // 构建请求数据
    const cleanedData: any = {
      name: basicConfig.value.name || null,
      description: basicConfig.value.description || null,
      indexing_technique: basicConfig.value.indexing_technique,
      permission: basicConfig.value.permission,
      data_source_type: basicConfig.value.data_source_type
    }

    // 添加RAG配置
    const finalEmbeddingConfig =
      embeddingConfig.value &&
      typeof embeddingConfig.value === 'object' &&
      Object.keys(embeddingConfig.value).length > 0
        ? embeddingConfig.value
        : null

    const finalChunkConfig =
      chunkConfig.value &&
      typeof chunkConfig.value === 'object' &&
      Object.keys(chunkConfig.value).length > 0
        ? chunkConfig.value
        : null

    const finalRetrievalConfig =
      retrievalConfig.value &&
      typeof retrievalConfig.value === 'object' &&
      Object.keys(retrievalConfig.value).length > 0
        ? retrievalConfig.value
        : null

    if (finalEmbeddingConfig) {
      cleanedData.embedding_config = finalEmbeddingConfig
    }
    if (finalChunkConfig) {
      cleanedData.chunk_config = finalChunkConfig
    }
    if (finalRetrievalConfig) {
      cleanedData.retrieval_config = finalRetrievalConfig
    }

    // 调试日志
    console.log('[保存知识库] 配置对象:', {
      基础: basicConfig.value,
      embedding: finalEmbeddingConfig,
      chunk: finalChunkConfig,
      retrieval: finalRetrievalConfig
    })
    console.log('[保存知识库] 完整请求数据:', JSON.stringify(cleanedData, null, 2))

    let res
    if (actionType.value === 'create') {
      res = await createDatasetApi(cleanedData)
    } else {
      res = await updateDatasetApi(currentRow.value.id, cleanedData)
    }

    if (res?.code === 200) {
      ElMessage.success(res?.message || '操作成功')
      dialogVisible.value = false
      emit('refresh')
    } else {
      ElMessage.error(res?.message || '操作失败')
    }
  } catch (error: any) {
    ElMessage.error(error?.response?.data?.message || error?.message || '操作失败')
  } finally {
    loading.value = false
  }
}

const handleClosed = async () => {
  currentRow.value = null
  activeTab.value = 'basic'
  // 重置所有配置
  basicConfig.value = {
    name: '',
    description: '',
    indexing_technique: 'high_quality',
    permission: 'only_me',
    data_source_type: 'manual'
  }
  embeddingConfig.value = {}
  chunkConfig.value = {}
  retrievalConfig.value = {}
  // 重置表单验证状态
  basicConfigRef.value?.resetFields()
}

defineExpose({ open })
</script>

<style scoped lang="scss">
.rag-config-tabs {
  :deep(.el-tabs__content) {
    max-height: 600px;
    overflow-y: auto;
  }

  :deep(.el-tab-pane) {
    padding: 0;
  }
}
</style>
