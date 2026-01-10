<template>
  <div class="provider-list-page">
    <ContentWrap>
      <!-- 页面头部 -->
      <PageHeader title="模型提供商" description="管理和配置您的LLM提供商">
        <template #actions>
          <el-button type="primary" @click="addAction">
            <el-icon><Plus /></el-icon>
            添加提供商
          </el-button>
        </template>
      </PageHeader>

      <!-- 搜索工具栏 -->
      <SearchToolbar
        v-model="searchKeyword"
        search-placeholder="搜索提供商..."
        @search="handleSearch"
        @clear="handleSearchClear"
      >
        <template #filters>
          <el-select
            v-model="filterType"
            placeholder="类型"
            clearable
            style="width: 120px"
            @change="handleFilterChange"
          >
            <el-option label="OpenAI" value="openai" />
            <el-option label="Anthropic" value="anthropic" />
            <el-option label="自定义" value="custom" />
          </el-select>
          <el-select
            v-model="filterStatus"
            placeholder="状态"
            clearable
            style="width: 120px"
            @change="handleFilterChange"
          >
            <el-option label="有效" :value="true" />
            <el-option label="无效" :value="false" />
          </el-select>
        </template>
      </SearchToolbar>

      <!-- 提供商列表（列表式布局） -->
      <div class="provider-list" v-loading="loading">
        <!-- 提供商卡片 -->
        <ProviderCard
          v-for="provider in filteredProviderList"
          :key="provider.id"
          :provider="provider"
          @edit="handleEdit"
          @test="handleTest"
          @delete="handleDelete"
        />
      </div>

      <!-- 空状态 -->
      <EmptyState
        v-if="
          !loading &&
          filteredProviderList.length === 0 &&
          !searchKeyword &&
          !filterType &&
          !filterStatus
        "
        type="empty"
        title="暂无提供商"
        description="点击添加开始使用"
        action-text="添加提供商"
        :can-action="true"
        @action="addAction"
      />

      <!-- 搜索结果为空 -->
      <EmptyState
        v-if="
          !loading &&
          filteredProviderList.length === 0 &&
          (searchKeyword || filterType || filterStatus)
        "
        type="search"
        title="未找到匹配的提供商"
        description="请尝试调整搜索条件"
      />

      <!-- 分页 -->
      <div class="pagination-wrapper" v-if="total > 0">
        <el-pagination
          v-model:current-page="currentPage"
          v-model:page-size="pageSize"
          :total="total"
          :page-sizes="[12, 24, 48, 96]"
          layout="total, sizes, prev, pager, next, jumper"
          @size-change="handleSizeChange"
          @current-change="handlePageChange"
        />
      </div>
    </ContentWrap>

    <!-- 编辑对话框 -->
    <Dialog v-model="dialogVisible" :title="dialogTitle" width="800px">
      <Write ref="writeRef" :current-row="currentRow" />

      <template #footer>
        <BaseButton type="primary" :loading="saveLoading" @click="save">
          {{ t('exampleDemo.save') }}
        </BaseButton>
        <BaseButton @click="dialogVisible = false">{{ t('dialogDemo.close') }}</BaseButton>
      </template>
    </Dialog>
  </div>
</template>

<script setup lang="ts">
import { ref, computed, unref } from 'vue'
import { Plus } from '@element-plus/icons-vue'
import {
  ElMessage,
  ElMessageBox,
  ElButton,
  ElIcon,
  ElSelect,
  ElOption,
  ElPagination
} from 'element-plus'
import {
  getProviderListApi,
  addProviderApi,
  delProviderApi,
  putProviderApi,
  testProviderConnectionApi
} from '@/api/llm/provider'
import { ContentWrap } from '@/components/ContentWrap'
import { Dialog } from '@/components/Dialog'
import { BaseButton } from '@/components/Button'
import { useI18n } from '@/hooks/web/useI18n'
import Write from './components/Write.vue'

defineOptions({
  name: 'LLMProvider'
})

const { t } = useI18n()

// 数据
const providerList = ref<any[]>([])
const loading = ref(false)
const total = ref(0)
const currentPage = ref(1)
const pageSize = ref(12)

// 搜索和筛选
const searchKeyword = ref('')
const filterType = ref<string | null>(null)
const filterStatus = ref<boolean | null>(null)

// 过滤后的列表
const filteredProviderList = computed(() => {
  return providerList.value.filter((provider) => {
    // 搜索过滤
    if (searchKeyword.value) {
      const keyword = searchKeyword.value.toLowerCase()
      const matchName = provider.name?.toLowerCase().includes(keyword)
      const matchDescription = provider.description?.toLowerCase().includes(keyword)
      if (!matchName && !matchDescription) {
        return false
      }
    }

    // 类型过滤
    if (filterType.value && provider.type !== filterType.value) {
      return false
    }

    // 状态过滤
    if (filterStatus.value !== null && provider.is_valid !== filterStatus.value) {
      return false
    }

    return true
  })
})

// 获取列表
const getList = async () => {
  loading.value = true
  try {
    const res = await getProviderListApi({
      page: currentPage.value,
      limit: pageSize.value
    })
    if (res.code === 200) {
      providerList.value = res.data || []
      total.value = res.count || 0
    }
  } catch (error: any) {
    ElMessage.error(error.message || '获取列表失败')
  } finally {
    loading.value = false
  }
}

// 搜索
const handleSearch = () => {
  currentPage.value = 1
  getList()
}

const handleSearchClear = () => {
  searchKeyword.value = ''
  handleSearch()
}

// 筛选
const handleFilterChange = () => {
  currentPage.value = 1
  // 筛选在客户端进行，不需要重新请求
}

// 分页
const handleSizeChange = (size: number) => {
  pageSize.value = size
  currentPage.value = 1
  getList()
}

const handlePageChange = (page: number) => {
  currentPage.value = page
  getList()
}

// 对话框
const dialogVisible = ref(false)
const dialogTitle = ref('')
const actionType = ref('')
const currentRow = ref()
const writeRef = ref()
const saveLoading = ref(false)

const addAction = () => {
  dialogTitle.value = '新增提供商'
  actionType.value = 'add'
  currentRow.value = undefined
  dialogVisible.value = true
}

const handleEdit = (provider: any) => {
  dialogTitle.value = '编辑提供商'
  actionType.value = 'edit'
  currentRow.value = { ...provider }
  dialogVisible.value = true
}

const handleDelete = async (provider: any) => {
  try {
    await ElMessageBox.confirm(
      `确定要删除提供商"${provider.name}"吗？删除后无法恢复。`,
      '确认删除',
      {
        confirmButtonText: '确定',
        cancelButtonText: '取消',
        type: 'warning'
      }
    )

    const res = await delProviderApi({ ids: [provider.id] })
    if (res && res.code === 200) {
      ElMessage.success('删除成功')
      getList()
    } else {
      ElMessage.error(res?.message || '删除失败')
    }
  } catch (error: any) {
    if (error !== 'cancel') {
      ElMessage.error(error.message || '删除失败')
    }
  }
}

const handleTest = async (provider: any) => {
  try {
    const res = await testProviderConnectionApi(provider.id)
    if (res.code === 200) {
      const success = res.data?.success
      if (success) {
        ElMessage.success('连接测试成功')
        getList() // 刷新列表，更新状态
      } else {
        ElMessage.warning(res.data?.message || '连接测试失败')
      }
    } else {
      ElMessage.error(res.msg || '测试失败')
    }
  } catch (error: any) {
    ElMessage.error(error.message || '测试失败')
  }
}

const save = async () => {
  const write = unref(writeRef)
  const formData = await write?.submit()
  if (formData) {
    saveLoading.value = true
    try {
      let res
      if (actionType.value === 'add') {
        res = await addProviderApi(formData)
      } else if (actionType.value === 'edit') {
        res = await putProviderApi(formData)
      }
      if (res && res.code === 200) {
        ElMessage.success('保存成功')
        dialogVisible.value = false
        getList()
      }
    } catch (error: any) {
      ElMessage.error(error.message || '保存失败')
    } finally {
      saveLoading.value = false
    }
  }
}

// 初始化
getList()
</script>

<style scoped lang="scss">
.provider-list-page {
  .provider-list {
    display: flex;
    flex-direction: column;
    gap: var(--spacing-md);
    margin-bottom: var(--spacing-lg);
  }

  .pagination-wrapper {
    display: flex;
    justify-content: center;
    padding: var(--spacing-lg) 0;
    margin-top: var(--spacing-lg);
  }
}
</style>
