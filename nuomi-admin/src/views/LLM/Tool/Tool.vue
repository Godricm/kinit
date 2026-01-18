<script setup lang="ts">
/**
 * 工具管理页面
 */
import { ref, reactive, onMounted } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { Plus, Refresh, Search, Delete, Edit, VideoPlay, Tools } from '@element-plus/icons-vue'
import {
  getToolsApi,
  deleteToolApi,
  getToolCategoriesApi,
  type Tool,
  type ToolCategory
} from '@/api/llm/tool'
import Write from './components/Write.vue'
import Test from './components/Test.vue'

// 工具列表
const loading = ref(false)
const tools = ref<Tool[]>([])
const total = ref(0)
const categories = ref<ToolCategory[]>([])

// 查询参数
const queryParams = reactive({
  category: '',
  tool_type: '',
  is_enabled: undefined as boolean | undefined,
  page: 1,
  limit: 20
})

// 弹窗控制
const writeDialogVisible = ref(false)
const testDialogVisible = ref(false)
const currentTool = ref<Tool | null>(null)

// 加载工具列表
const loadTools = async () => {
  loading.value = true
  try {
    const res = await getToolsApi(queryParams)
    tools.value = res.data || []
    total.value = res.count || 0
  } catch (error) {
    console.error('加载工具列表失败:', error)
  } finally {
    loading.value = false
  }
}

// 加载分类
const loadCategories = async () => {
  try {
    const res = await getToolCategoriesApi()
    categories.value = res.data || []
  } catch (error) {
    console.error('加载分类失败:', error)
  }
}

// 搜索
const handleSearch = () => {
  queryParams.page = 1
  loadTools()
}

// 重置
const handleReset = () => {
  queryParams.category = ''
  queryParams.tool_type = ''
  queryParams.is_enabled = undefined
  queryParams.page = 1
  loadTools()
}

// 新增工具
const handleAdd = () => {
  currentTool.value = null
  writeDialogVisible.value = true
}

// 编辑工具
const handleEdit = (tool: Tool) => {
  currentTool.value = tool
  writeDialogVisible.value = true
}

// 测试工具
const handleTest = (tool: Tool) => {
  currentTool.value = tool
  testDialogVisible.value = true
}

// 删除工具
const handleDelete = async (tool: Tool) => {
  if (tool.is_builtin) {
    ElMessage.warning('内置工具不能删除')
    return
  }
  
  try {
    await ElMessageBox.confirm(
      `确定要删除工具 "${tool.label}" 吗？`,
      '删除确认',
      { type: 'warning' }
    )
    
    await deleteToolApi(tool.id)
    ElMessage.success('删除成功')
    loadTools()
  } catch (error: any) {
    if (error !== 'cancel') {
      ElMessage.error('删除失败')
    }
  }
}

// 保存成功
const handleWriteSuccess = () => {
  writeDialogVisible.value = false
  loadTools()
}

// 分页
const handlePageChange = (page: number) => {
  queryParams.page = page
  loadTools()
}

// 获取分类标签
const getCategoryLabel = (value: string) => {
  const cat = categories.value.find(c => c.value === value)
  return cat?.label || value
}

// 获取类型标签
const getTypeLabel = (type: string) => {
  const types: Record<string, string> = {
    builtin: '内置',
    custom: '自定义',
    api: 'API'
  }
  return types[type] || type
}

// 获取类型颜色
type ElTagType = 'primary' | 'success' | 'warning' | 'info' | 'danger'
const getTypeColor = (type: string): ElTagType => {
  const colors: Record<string, ElTagType> = {
    builtin: 'primary',
    custom: 'success',
    api: 'warning'
  }
  return colors[type] || 'info'
}

onMounted(() => {
  loadTools()
  loadCategories()
})
</script>

<template>
  <div class="tool-container">
    <!-- 顶部操作栏 -->
    <div class="toolbar">
      <div class="toolbar-left">
        <el-button type="primary" @click="handleAdd">
          <el-icon><Plus /></el-icon>
          新增工具
        </el-button>
        <el-button @click="loadTools">
          <el-icon><Refresh /></el-icon>
          刷新
        </el-button>
      </div>
      <div class="toolbar-right">
        <el-select
          v-model="queryParams.category"
          placeholder="工具分类"
          clearable
          style="width: 140px"
        >
          <el-option
            v-for="cat in categories"
            :key="cat.value"
            :label="cat.label"
            :value="cat.value"
          />
        </el-select>
        <el-select
          v-model="queryParams.tool_type"
          placeholder="工具类型"
          clearable
          style="width: 120px"
        >
          <el-option label="内置" value="builtin" />
          <el-option label="自定义" value="custom" />
          <el-option label="API" value="api" />
        </el-select>
        <el-button type="primary" @click="handleSearch">
          <el-icon><Search /></el-icon>
          搜索
        </el-button>
        <el-button @click="handleReset">重置</el-button>
      </div>
    </div>

    <!-- 工具列表 -->
    <el-table
      v-loading="loading"
      :data="tools"
      stripe
      border
      style="width: 100%"
    >
      <el-table-column label="工具名称" min-width="180">
        <template #default="{ row }">
          <div class="tool-name">
            <el-icon v-if="row.is_builtin" class="builtin-icon"><Tools /></el-icon>
            <span class="label">{{ row.label }}</span>
            <span class="name">({{ row.name }})</span>
          </div>
        </template>
      </el-table-column>
      
      <el-table-column label="描述" prop="description" min-width="250" show-overflow-tooltip />
      
      <el-table-column label="类型" width="100" align="center">
        <template #default="{ row }">
          <el-tag :type="getTypeColor(row.type)" size="small">
            {{ getTypeLabel(row.type) }}
          </el-tag>
        </template>
      </el-table-column>
      
      <el-table-column label="分类" width="120" align="center">
        <template #default="{ row }">
          {{ getCategoryLabel(row.category) }}
        </template>
      </el-table-column>
      
      <el-table-column label="状态" width="100" align="center">
        <template #default="{ row }">
          <el-tag :type="row.is_enabled ? 'success' : 'danger'" size="small">
            {{ row.is_enabled ? '启用' : '禁用' }}
          </el-tag>
        </template>
      </el-table-column>
      
      <el-table-column label="操作" width="200" align="center" fixed="right">
        <template #default="{ row }">
          <el-button type="primary" link size="small" @click="handleTest(row)">
            <el-icon><VideoPlay /></el-icon>
            测试
          </el-button>
          <el-button
            v-if="!row.is_builtin"
            type="primary"
            link
            size="small"
            @click="handleEdit(row)"
          >
            <el-icon><Edit /></el-icon>
            编辑
          </el-button>
          <el-button
            v-if="!row.is_builtin"
            type="danger"
            link
            size="small"
            @click="handleDelete(row)"
          >
            <el-icon><Delete /></el-icon>
            删除
          </el-button>
        </template>
      </el-table-column>
    </el-table>

    <!-- 分页 -->
    <div class="pagination">
      <el-pagination
        v-model:current-page="queryParams.page"
        :page-size="queryParams.limit"
        :total="total"
        layout="total, prev, pager, next"
        @current-change="handlePageChange"
      />
    </div>

    <!-- 新增/编辑弹窗 -->
    <Write
      v-model:visible="writeDialogVisible"
      :tool="currentTool"
      :categories="categories"
      @success="handleWriteSuccess"
    />

    <!-- 测试弹窗 -->
    <Test
      v-model:visible="testDialogVisible"
      :tool="currentTool"
    />
  </div>
</template>

<style scoped lang="scss">
.tool-container {
  padding: 20px;
  background: var(--el-bg-color);
  min-height: calc(100vh - 100px);
}

.toolbar {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 16px;
  
  .toolbar-left {
    display: flex;
    gap: 8px;
  }
  
  .toolbar-right {
    display: flex;
    gap: 8px;
  }
}

.tool-name {
  display: flex;
  align-items: center;
  gap: 4px;
  
  .builtin-icon {
    color: var(--el-color-primary);
  }
  
  .label {
    font-weight: 500;
  }
  
  .name {
    color: var(--el-text-color-secondary);
    font-size: 12px;
  }
}

.pagination {
  margin-top: 16px;
  display: flex;
  justify-content: flex-end;
}
</style>

