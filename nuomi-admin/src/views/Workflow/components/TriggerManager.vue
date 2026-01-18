<template>
  <el-dialog v-model="visible" title="触发器管理" width="700px" @close="handleClose">
    <!-- 触发器列表 -->
    <div class="trigger-list">
      <div v-for="trigger in triggers" :key="trigger.id" class="trigger-item">
        <div class="trigger-info">
          <div class="trigger-header">
            <span class="trigger-name">{{ trigger.name }}</span>
            <el-tag :type="getStatusType(trigger.status)" size="small">
              {{ getStatusLabel(trigger.status) }}
            </el-tag>
            <el-tag size="small">{{ getTriggerTypeLabel(trigger.trigger_type) }}</el-tag>
          </div>
          <div class="trigger-details">
            <span v-if="trigger.cron_expression" class="detail-item">
              <el-icon><Clock /></el-icon>
              {{ trigger.cron_expression }}
            </span>
            <span v-if="trigger.webhook_path" class="detail-item">
              <el-icon><Link /></el-icon>
              {{ trigger.webhook_path }}
            </span>
            <span v-if="trigger.next_trigger_at" class="detail-item">
              下次: {{ formatTime(trigger.next_trigger_at) }}
            </span>
          </div>
          <div class="trigger-stats">
            <span>总计: {{ trigger.trigger_count }}</span>
            <span class="success">成功: {{ trigger.success_count }}</span>
            <span class="failure">失败: {{ trigger.failure_count }}</span>
          </div>
        </div>
        <div class="trigger-actions">
          <el-button
            v-if="trigger.status === 'active'"
            type="warning"
            size="small"
            plain
            @click="handlePause(trigger.id)"
          >
            暂停
          </el-button>
          <el-button
            v-else
            type="success"
            size="small"
            plain
            @click="handleResume(trigger.id)"
          >
            恢复
          </el-button>
          <el-button size="small" plain @click="handleTest(trigger.id)">测试</el-button>
          <el-button type="danger" size="small" plain @click="handleDelete(trigger.id)">
            删除
          </el-button>
        </div>
      </div>

      <el-empty v-if="triggers.length === 0" description="暂无触发器" />
    </div>

    <!-- 添加触发器 -->
    <div class="add-trigger">
      <el-divider>添加触发器</el-divider>
      <el-form :model="newTrigger" label-width="100px" size="small">
        <el-form-item label="名称">
          <el-input v-model="newTrigger.name" placeholder="触发器名称" />
        </el-form-item>
        <el-form-item label="类型">
          <el-select v-model="newTrigger.trigger_type" style="width: 100%">
            <el-option label="定时触发" value="schedule" />
            <el-option label="Webhook" value="webhook" />
          </el-select>
        </el-form-item>
        <el-form-item v-if="newTrigger.trigger_type === 'schedule'" label="Cron 表达式">
          <el-input v-model="newTrigger.config.cron_expression" placeholder="0 0 * * *" />
          <div class="tip">例如: 0 9 * * * (每天9点)</div>
        </el-form-item>
        <el-form-item label="默认输入">
          <el-input
            v-model="defaultInputsJson"
            type="textarea"
            :rows="3"
            placeholder='{"key": "value"}'
          />
        </el-form-item>
      </el-form>
      <div class="form-actions">
        <el-button type="primary" @click="handleCreate" :loading="creating">创建触发器</el-button>
      </div>
    </div>

    <template #footer>
      <el-button @click="handleClose">关闭</el-button>
    </template>
  </el-dialog>
</template>

<script setup lang="ts">
import { ref, computed, watch } from 'vue'
import { Clock, Link } from '@element-plus/icons-vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import {
  getTriggersApi,
  createTriggerApi,
  deleteTriggerApi,
  pauseTriggerApi,
  resumeTriggerApi,
  testTriggerApi,
  type WorkflowTrigger
} from '@/api/workflow'

interface Props {
  modelValue: boolean
  workflowId: number | null
}

const props = defineProps<Props>()

const emit = defineEmits<{
  'update:modelValue': [value: boolean]
}>()

const visible = computed({
  get: () => props.modelValue,
  set: (val) => emit('update:modelValue', val)
})

const triggers = ref<WorkflowTrigger[]>([])
const creating = ref(false)

const newTrigger = ref({
  name: '',
  trigger_type: 'schedule',
  config: {
    cron_expression: ''
  }
})

const defaultInputsJson = ref('{}')

const loadTriggers = async () => {
  if (!props.workflowId) return
  try {
    const res = await getTriggersApi(props.workflowId)
    if (res.code === 200) {
      triggers.value = res.data || []
    }
  } catch (error) {
    console.error('加载触发器失败:', error)
  }
}

const handleCreate = async () => {
  if (!props.workflowId || !newTrigger.value.name) {
    ElMessage.warning('请填写触发器名称')
    return
  }

  creating.value = true
  try {
    let defaultInputs = {}
    try {
      defaultInputs = JSON.parse(defaultInputsJson.value)
    } catch {
      ElMessage.warning('默认输入格式错误')
      return
    }

    const res = await createTriggerApi(props.workflowId, {
      name: newTrigger.value.name,
      trigger_type: newTrigger.value.trigger_type,
      config: newTrigger.value.config,
      default_inputs: defaultInputs
    })

    if (res.code === 200) {
      ElMessage.success('触发器创建成功')
      // 重置表单
      newTrigger.value = { name: '', trigger_type: 'schedule', config: { cron_expression: '' } }
      defaultInputsJson.value = '{}'
      await loadTriggers()
    }
  } catch (error) {
    ElMessage.error('创建失败')
  } finally {
    creating.value = false
  }
}

const handlePause = async (triggerId: number) => {
  try {
    await pauseTriggerApi(triggerId)
    ElMessage.success('触发器已暂停')
    await loadTriggers()
  } catch (error) {
    ElMessage.error('操作失败')
  }
}

const handleResume = async (triggerId: number) => {
  try {
    await resumeTriggerApi(triggerId)
    ElMessage.success('触发器已恢复')
    await loadTriggers()
  } catch (error) {
    ElMessage.error('操作失败')
  }
}

const handleTest = async (triggerId: number) => {
  try {
    const res = await testTriggerApi(triggerId)
    if (res.code === 200) {
      ElMessage.success(`触发成功，运行ID: ${res.data?.run_id}`)
    }
  } catch (error) {
    ElMessage.error('测试失败')
  }
}

const handleDelete = async (triggerId: number) => {
  try {
    await ElMessageBox.confirm('确定要删除这个触发器吗？', '提示', {
      type: 'warning'
    })
    await deleteTriggerApi(triggerId)
    ElMessage.success('删除成功')
    await loadTriggers()
  } catch (error) {
    // 取消删除或删除失败
  }
}

const handleClose = () => {
  visible.value = false
}

type ElTagType = 'primary' | 'success' | 'warning' | 'info' | 'danger'

const getStatusType = (status: string): ElTagType => {
  const types: Record<string, ElTagType> = {
    active: 'success',
    paused: 'warning',
    disabled: 'info'
  }
  return types[status] || 'info'
}

const getStatusLabel = (status: string) => {
  const labels: Record<string, string> = {
    active: '运行中',
    paused: '已暂停',
    disabled: '已禁用'
  }
  return labels[status] || status
}

const getTriggerTypeLabel = (type: string) => {
  const labels: Record<string, string> = {
    schedule: '定时',
    webhook: 'Webhook',
    event: '事件'
  }
  return labels[type] || type
}

const formatTime = (isoString: string) => {
  return new Date(isoString).toLocaleString()
}

watch(visible, (val) => {
  if (val && props.workflowId) {
    loadTriggers()
  }
})
</script>

<style scoped lang="scss">
.trigger-list {
  max-height: 300px;
  overflow-y: auto;
}

.trigger-item {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 12px;
  border: 1px solid #ebeef5;
  border-radius: 4px;
  margin-bottom: 8px;

  &:hover {
    border-color: #409eff;
  }
}

.trigger-info {
  flex: 1;
}

.trigger-header {
  display: flex;
  align-items: center;
  gap: 8px;
  margin-bottom: 6px;
}

.trigger-name {
  font-weight: 500;
}

.trigger-details {
  display: flex;
  gap: 16px;
  font-size: 12px;
  color: #909399;
  margin-bottom: 4px;
}

.detail-item {
  display: flex;
  align-items: center;
  gap: 4px;
}

.trigger-stats {
  font-size: 11px;
  color: #c0c4cc;
  display: flex;
  gap: 12px;

  .success {
    color: #67c23a;
  }

  .failure {
    color: #f56c6c;
  }
}

.trigger-actions {
  display: flex;
  gap: 8px;
}

.add-trigger {
  margin-top: 16px;
}

.form-actions {
  text-align: right;
  margin-top: 12px;
}

.tip {
  font-size: 11px;
  color: #909399;
  margin-top: 4px;
}
</style>

