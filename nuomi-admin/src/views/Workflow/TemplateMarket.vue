<template>
  <div class="template-market">
    <!-- 顶部搜索区 -->
    <div class="market-header">
      <div class="header-title">
        <el-icon :size="28"><Shop /></el-icon>
        <h1>模板市场</h1>
      </div>
      <div class="header-search">
        <el-input
          v-model="searchKeyword"
          placeholder="搜索模板..."
          prefix-icon="Search"
          clearable
          style="width: 400px"
          @keyup.enter="handleSearch"
        />
        <el-button type="primary" @click="handleSearch">搜索</el-button>
      </div>
    </div>

    <!-- 分类和筛选 -->
    <div class="market-filters">
      <div class="filter-categories">
        <el-radio-group v-model="selectedCategory" @change="handleCategoryChange">
          <el-radio-button value="">全部</el-radio-button>
          <el-radio-button
            v-for="cat in categories"
            :key="cat.category"
            :value="cat.category"
          >
            {{ cat.label }} ({{ cat.count }})
          </el-radio-button>
        </el-radio-group>
      </div>
      <div class="filter-options">
        <el-checkbox v-model="showOfficial">官方模板</el-checkbox>
        <el-checkbox v-model="showFeatured">推荐模板</el-checkbox>
        <el-select v-model="orderBy" size="small" style="width: 120px">
          <el-option label="最热门" value="use_count" />
          <el-option label="评分最高" value="rating" />
          <el-option label="最新发布" value="latest" />
          <el-option label="最多点赞" value="like_count" />
        </el-select>
      </div>
    </div>

    <!-- 推荐模板 -->
    <div v-if="!searchKeyword && !selectedCategory && featuredTemplates.length" class="featured-section">
      <h2>🌟 精选推荐</h2>
      <div class="template-grid featured">
        <div
          v-for="template in featuredTemplates"
          :key="template.id"
          class="template-card featured"
          @click="openTemplate(template)"
        >
          <div class="card-cover" :style="{ backgroundColor: getRandomColor(template.id) }">
            <el-icon :size="48" color="white"><Folder /></el-icon>
          </div>
          <div class="card-content">
            <div class="card-header">
              <span class="template-name">{{ template.name }}</span>
              <el-tag v-if="template.is_official" type="danger" size="small">官方</el-tag>
            </div>
            <p class="template-desc">{{ template.description || '暂无描述' }}</p>
            <div class="card-stats">
              <span><el-icon><View /></el-icon> {{ template.use_count }}</span>
              <span><el-icon><Star /></el-icon> {{ template.rating.toFixed(1) }}</span>
            </div>
          </div>
        </div>
      </div>
    </div>

    <!-- 模板列表 -->
    <div class="templates-section">
      <h2 v-if="searchKeyword || selectedCategory">搜索结果</h2>
      <h2 v-else>所有模板</h2>
      
      <div v-if="loading" class="loading-state">
        <el-skeleton :rows="3" animated />
      </div>
      
      <div v-else-if="templates.length" class="template-grid">
        <div
          v-for="template in templates"
          :key="template.id"
          class="template-card"
          @click="openTemplate(template)"
        >
          <div class="card-cover" :style="{ backgroundColor: getRandomColor(template.id) }">
            <el-icon :size="36" color="white"><Folder /></el-icon>
          </div>
          <div class="card-content">
            <div class="card-header">
              <span class="template-name">{{ template.name }}</span>
              <div class="template-badges">
                <el-tag v-if="template.is_official" type="danger" size="small">官方</el-tag>
                <el-tag v-if="template.is_featured" type="warning" size="small">推荐</el-tag>
              </div>
            </div>
            <p class="template-desc">{{ template.description || '暂无描述' }}</p>
            <div class="template-tags">
              <el-tag v-for="tag in (template.tags || []).slice(0, 3)" :key="tag" size="small" type="info">
                {{ tag }}
              </el-tag>
            </div>
            <div class="card-footer">
              <div class="card-stats">
                <span><el-icon><View /></el-icon> {{ template.use_count }}</span>
                <span><el-icon><Star /></el-icon> {{ template.rating.toFixed(1) }}</span>
                <span><el-icon><Pointer /></el-icon> {{ template.like_count }}</span>
              </div>
              <el-button type="primary" size="small" @click.stop="handleUse(template)">
                使用
              </el-button>
            </div>
          </div>
        </div>
      </div>
      
      <el-empty v-else description="暂无模板" />
      
      <!-- 分页 -->
      <div v-if="total > pageSize" class="pagination">
        <el-pagination
          v-model:current-page="currentPage"
          :page-size="pageSize"
          :total="total"
          layout="prev, pager, next"
          @current-change="loadTemplates"
        />
      </div>
    </div>

    <!-- 模板详情对话框 -->
    <el-dialog v-model="detailVisible" :title="selectedTemplate?.name" width="700px">
      <div v-if="selectedTemplate" class="template-detail">
        <div class="detail-header">
          <div class="detail-meta">
            <el-tag>{{ getCategoryLabel(selectedTemplate.category) }}</el-tag>
            <span class="version">v{{ selectedTemplate.version }}</span>
          </div>
          <div class="detail-stats">
            <span><el-icon><View /></el-icon> {{ selectedTemplate.use_count }} 次使用</span>
            <span><el-icon><Star /></el-icon> {{ selectedTemplate.rating.toFixed(1) }} 分</span>
            <span><el-icon><Pointer /></el-icon> {{ selectedTemplate.like_count }} 点赞</span>
          </div>
        </div>
        
        <el-divider />
        
        <div class="detail-description">
          <h4>描述</h4>
          <p>{{ selectedTemplate.description || '暂无描述' }}</p>
        </div>
        
        <div v-if="selectedTemplate.readme" class="detail-readme">
          <h4>使用说明</h4>
          <div class="readme-content" v-html="selectedTemplate.readme"></div>
        </div>
        
        <div class="detail-tags">
          <h4>标签</h4>
          <el-tag v-for="tag in selectedTemplate.tags" :key="tag" style="margin-right: 8px">
            {{ tag }}
          </el-tag>
        </div>
      </div>
      
      <template #footer>
        <el-button @click="handleLike" :loading="liking">
          <el-icon><Pointer /></el-icon>
          {{ isLiked ? '取消点赞' : '点赞' }}
        </el-button>
        <el-button type="primary" @click="handleUse(selectedTemplate)" :loading="using">
          使用此模板
        </el-button>
      </template>
    </el-dialog>

    <!-- 使用模板对话框 -->
    <el-dialog v-model="useDialogVisible" title="使用模板" width="400px">
      <el-form>
        <el-form-item label="工作流名称">
          <el-input v-model="newWorkflowName" placeholder="输入新工作流名称" />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="useDialogVisible = false">取消</el-button>
        <el-button type="primary" @click="confirmUse" :loading="using">创建</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup lang="ts">
import { ref, onMounted } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import { Shop, Folder, View, Star, Pointer } from '@element-plus/icons-vue'
import {
  searchTemplatesApi,
  getFeaturedTemplatesApi,
  getTemplateCategoriesApi,
  getTemplateApi,
  useTemplateApi,
  likeTemplateApi,
  type WorkflowTemplate
} from '@/api/workflow'

const router = useRouter()

// 状态
const loading = ref(false)
const templates = ref<WorkflowTemplate[]>([])
const featuredTemplates = ref<WorkflowTemplate[]>([])
const categories = ref<Array<{ category: string; count: number; label: string }>>([])
const total = ref(0)
const currentPage = ref(1)
const pageSize = ref(12)

// 筛选
const searchKeyword = ref('')
const selectedCategory = ref('')
const showOfficial = ref(false)
const showFeatured = ref(false)
const orderBy = ref('use_count')

// 详情
const detailVisible = ref(false)
const selectedTemplate = ref<WorkflowTemplate | null>(null)
const isLiked = ref(false)
const liking = ref(false)

// 使用模板
const useDialogVisible = ref(false)
const newWorkflowName = ref('')
const using = ref(false)

const loadTemplates = async () => {
  loading.value = true
  try {
    const res = await searchTemplatesApi({
      keyword: searchKeyword.value || undefined,
      category: selectedCategory.value || undefined,
      is_official: showOfficial.value || undefined,
      is_featured: showFeatured.value || undefined,
      order_by: orderBy.value,
      page: currentPage.value,
      limit: pageSize.value
    })
    
    if (res.code === 200) {
      templates.value = res.data.items
      total.value = res.data.total
    }
  } catch (error) {
    console.error('加载模板失败:', error)
  } finally {
    loading.value = false
  }
}

const loadFeaturedTemplates = async () => {
  try {
    const res = await getFeaturedTemplatesApi(6)
    if (res.code === 200) {
      featuredTemplates.value = res.data || []
    }
  } catch (error) {
    console.error('加载推荐模板失败:', error)
  }
}

const loadCategories = async () => {
  try {
    const res = await getTemplateCategoriesApi()
    if (res.code === 200) {
      categories.value = res.data || []
    }
  } catch (error) {
    console.error('加载分类失败:', error)
  }
}

const handleSearch = () => {
  currentPage.value = 1
  loadTemplates()
}

const handleCategoryChange = () => {
  currentPage.value = 1
  loadTemplates()
}

const openTemplate = async (template: WorkflowTemplate) => {
  try {
    const res = await getTemplateApi(template.id)
    if (res.code === 200) {
      selectedTemplate.value = res.data
      detailVisible.value = true
    }
  } catch (error) {
    ElMessage.error('加载模板详情失败')
  }
}

const handleLike = async () => {
  if (!selectedTemplate.value) return
  liking.value = true
  try {
    const res = await likeTemplateApi(selectedTemplate.value.id)
    if (res.code === 200) {
      isLiked.value = res.data.is_liked
      ElMessage.success(isLiked.value ? '已点赞' : '已取消点赞')
    }
  } catch (error) {
    ElMessage.error('操作失败')
  } finally {
    liking.value = false
  }
}

const handleUse = (template: WorkflowTemplate | null) => {
  if (!template) return
  selectedTemplate.value = template
  newWorkflowName.value = `${template.name} - 副本`
  useDialogVisible.value = true
}

const confirmUse = async () => {
  if (!selectedTemplate.value || !newWorkflowName.value) {
    ElMessage.warning('请输入工作流名称')
    return
  }
  
  using.value = true
  try {
    const res = await useTemplateApi(selectedTemplate.value.id, newWorkflowName.value)
    if (res.code === 200) {
      ElMessage.success('工作流创建成功')
      useDialogVisible.value = false
      detailVisible.value = false
      router.push({ name: 'WorkflowEditor', params: { workflowId: res.data.workflow_id } })
    }
  } catch (error) {
    ElMessage.error('创建失败')
  } finally {
    using.value = false
  }
}

const getRandomColor = (id: number) => {
  const colors = [
    '#409eff', '#67c23a', '#e6a23c', '#f56c6c', '#909399',
    '#9c27b0', '#00bcd4', '#ff5722', '#795548', '#607d8b'
  ]
  return colors[id % colors.length]
}

const getCategoryLabel = (category: string) => {
  const cat = categories.value.find(c => c.category === category)
  return cat?.label || category
}

onMounted(() => {
  loadTemplates()
  loadFeaturedTemplates()
  loadCategories()
})
</script>

<style scoped lang="scss">
.template-market {
  padding: 24px;
  background: #f5f7fa;
  min-height: 100vh;
}

.market-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 24px;
  
  .header-title {
    display: flex;
    align-items: center;
    gap: 12px;
    
    h1 {
      margin: 0;
      font-size: 24px;
    }
  }
  
  .header-search {
    display: flex;
    gap: 12px;
  }
}

.market-filters {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 24px;
  
  .filter-options {
    display: flex;
    align-items: center;
    gap: 16px;
  }
}

.featured-section,
.templates-section {
  margin-bottom: 32px;
  
  h2 {
    margin: 0 0 16px 0;
    font-size: 18px;
  }
}

.template-grid {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(280px, 1fr));
  gap: 20px;
  
  &.featured {
    grid-template-columns: repeat(auto-fill, minmax(320px, 1fr));
  }
}

.template-card {
  background: white;
  border-radius: 8px;
  overflow: hidden;
  box-shadow: 0 2px 12px rgba(0, 0, 0, 0.08);
  cursor: pointer;
  transition: transform 0.2s, box-shadow 0.2s;
  
  &:hover {
    transform: translateY(-4px);
    box-shadow: 0 8px 24px rgba(0, 0, 0, 0.12);
  }
  
  &.featured .card-cover {
    height: 140px;
  }
}

.card-cover {
  height: 100px;
  display: flex;
  align-items: center;
  justify-content: center;
}

.card-content {
  padding: 16px;
}

.card-header {
  display: flex;
  justify-content: space-between;
  align-items: flex-start;
  margin-bottom: 8px;
}

.template-name {
  font-weight: 500;
  font-size: 16px;
}

.template-badges {
  display: flex;
  gap: 4px;
}

.template-desc {
  color: #606266;
  font-size: 13px;
  margin: 0 0 8px 0;
  display: -webkit-box;
  -webkit-line-clamp: 2;
  -webkit-box-orient: vertical;
  overflow: hidden;
}

.template-tags {
  display: flex;
  gap: 4px;
  margin-bottom: 12px;
}

.card-footer {
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.card-stats {
  display: flex;
  gap: 12px;
  font-size: 12px;
  color: #909399;
  
  span {
    display: flex;
    align-items: center;
    gap: 4px;
  }
}

.pagination {
  margin-top: 24px;
  display: flex;
  justify-content: center;
}

.loading-state {
  padding: 40px;
}

.template-detail {
  .detail-header {
    display: flex;
    justify-content: space-between;
    align-items: center;
  }
  
  .detail-meta {
    display: flex;
    align-items: center;
    gap: 12px;
  }
  
  .version {
    color: #909399;
  }
  
  .detail-stats {
    display: flex;
    gap: 16px;
    color: #606266;
    
    span {
      display: flex;
      align-items: center;
      gap: 4px;
    }
  }
  
  .detail-description,
  .detail-readme,
  .detail-tags {
    margin-bottom: 16px;
    
    h4 {
      margin: 0 0 8px 0;
      color: #303133;
    }
    
    p {
      color: #606266;
      margin: 0;
    }
  }
  
  .readme-content {
    background: #f5f7fa;
    padding: 12px;
    border-radius: 4px;
    max-height: 200px;
    overflow-y: auto;
  }
}
</style>

