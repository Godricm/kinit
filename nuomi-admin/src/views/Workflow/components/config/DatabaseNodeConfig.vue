<template>
  <div class="database-config">
    <!-- 数据库连接 -->
    <div class="config-section">
      <div class="section-title">数据库连接</div>
      <div class="form-item">
        <span class="form-label">连接类型</span>
        <el-select v-model="modelValue.database.type" size="small" style="width: 100%">
          <el-option label="MySQL" value="mysql" />
          <el-option label="PostgreSQL" value="postgresql" />
          <el-option label="SQLite" value="sqlite" />
          <el-option label="系统数据库" value="system" />
        </el-select>
      </div>
      <div v-if="modelValue.database.type !== 'system'" class="form-item">
        <span class="form-label">连接ID</span>
        <el-select
          v-model="modelValue.database.connection_id"
          placeholder="选择数据库连接"
          size="small"
          style="width: 100%"
        >
          <el-option
            v-for="conn in connections"
            :key="conn.id"
            :label="conn.name"
            :value="conn.id"
          />
        </el-select>
        <div class="tip">在系统设置中配置数据库连接</div>
      </div>
    </div>

    <!-- 操作类型 -->
    <div class="config-section">
      <div class="section-title">操作配置</div>
      <div class="form-item">
        <span class="form-label">操作类型</span>
        <el-select v-model="modelValue.operation" size="small" style="width: 100%">
          <el-option label="查询 (SELECT)" value="query" />
          <el-option label="插入 (INSERT)" value="insert" />
          <el-option label="更新 (UPDATE)" value="update" />
          <el-option label="删除 (DELETE)" value="delete" />
          <el-option label="执行原始SQL" value="execute" />
        </el-select>
      </div>
    </div>

    <!-- 查询/表操作 -->
    <template v-if="modelValue.operation !== 'execute'">
      <div class="config-section">
        <div class="section-title">表配置</div>
        <div class="form-item">
          <span class="form-label">表名</span>
          <el-input
            v-model="modelValue.table"
            placeholder="表名或变量引用 {{node.table}}"
            size="small"
          />
        </div>
      </div>

      <!-- 条件 -->
      <div v-if="['query', 'update', 'delete'].includes(modelValue.operation)" class="config-section">
        <div class="section-title">查询条件</div>
        <div class="condition-list">
          <div v-for="(cond, index) in modelValue.conditions" :key="index" class="condition-item">
            <el-input v-model="cond.field" placeholder="字段" size="small" style="width: 80px" />
            <el-select v-model="cond.operator" size="small" style="width: 70px">
              <el-option label="=" value="=" />
              <el-option label="!=" value="!=" />
              <el-option label=">" value=">" />
              <el-option label=">=" value=">=" />
              <el-option label="<" value="<" />
              <el-option label="<=" value="<=" />
              <el-option label="LIKE" value="like" />
              <el-option label="IN" value="in" />
            </el-select>
            <el-input v-model="cond.value" placeholder="值" size="small" />
            <el-button
              :icon="Delete"
              circle
              size="small"
              type="danger"
              plain
              @click="removeCondition(index)"
            />
          </div>
        </div>
        <el-button type="primary" plain size="small" :icon="Plus" @click="addCondition">
          添加条件
        </el-button>
      </div>

      <!-- 字段（插入/更新） -->
      <div v-if="['insert', 'update'].includes(modelValue.operation)" class="config-section">
        <div class="section-title">字段设置</div>
        <div class="field-list">
          <div v-for="(_value, key, index) in modelValue.fields" :key="index" class="field-item">
            <el-input v-model="fieldKeys[index]" placeholder="字段名" size="small" />
            <el-input v-model="modelValue.fields[key]" placeholder="值" size="small" />
            <el-button
              :icon="Delete"
              circle
              size="small"
              type="danger"
              plain
              @click="removeField(key)"
            />
          </div>
        </div>
        <el-button type="primary" plain size="small" :icon="Plus" @click="addField">
          添加字段
        </el-button>
      </div>
    </template>

    <!-- 原始SQL -->
    <template v-else>
      <div class="config-section">
        <div class="section-title">SQL语句</div>
        <el-input
          v-model="modelValue.sql.raw"
          type="textarea"
          :rows="8"
          placeholder="SELECT * FROM users WHERE id = {{start.user_id}}"
          resize="vertical"
          class="sql-editor"
        />
        <div class="tip">支持变量引用 {'{'}node.output{'}'}</div>
      </div>
    </template>

    <!-- 输出说明 -->
    <div class="config-section">
      <div class="section-title">输出变量</div>
      <div class="output-hint">
        <ul>
          <li><code>{'{'}node_id.data{'}'}</code> - 查询结果数组</li>
          <li><code>{'{'}node_id.affected_rows{'}'}</code> - 影响行数</li>
          <li><code>{'{'}node_id.last_insert_id{'}'}</code> - 最后插入ID</li>
          <li><code>{'{'}node_id.row_count{'}'}</code> - 结果数量</li>
        </ul>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, watch } from 'vue'
import { Delete, Plus } from '@element-plus/icons-vue'

interface Props {
  modelValue: {
    title: string
    database: {
      type: string
      connection_id?: string
    }
    operation: string
    table: string
    sql: {
      raw: string
    }
    conditions: Array<{ field: string; operator: string; value: string }>
    fields: Record<string, string>
  }
}

const props = defineProps<Props>()

const emit = defineEmits<{
  'update:modelValue': [value: any]
}>()

// 数据库连接列表（暂时为空，需要从后端获取）
const connections = ref<Array<{ id: string; name: string }>>([])

// 字段键列表
const fieldKeys = ref<string[]>([])

watch(
  () => props.modelValue.fields,
  (fields) => {
    if (fields) {
      fieldKeys.value = Object.keys(fields)
    }
  },
  { immediate: true }
)

const addCondition = () => {
  const updated = {
    ...props.modelValue,
    conditions: [
      ...(props.modelValue.conditions || []),
      { field: '', operator: '=', value: '' }
    ]
  }
  emit('update:modelValue', updated)
}

const removeCondition = (index: number) => {
  const conditions = [...props.modelValue.conditions]
  conditions.splice(index, 1)
  emit('update:modelValue', { ...props.modelValue, conditions })
}

const addField = () => {
  const newKey = `field_${Date.now()}`
  const fields = { ...props.modelValue.fields, [newKey]: '' }
  fieldKeys.value.push(newKey)
  emit('update:modelValue', { ...props.modelValue, fields })
}

const removeField = (key: string) => {
  const fields = { ...props.modelValue.fields }
  delete fields[key]
  fieldKeys.value = fieldKeys.value.filter((k) => k !== key)
  emit('update:modelValue', { ...props.modelValue, fields })
}
</script>

<style scoped lang="scss">
@import './config-base.scss';

.condition-list,
.field-list {
  display: flex;
  flex-direction: column;
  gap: 8px;
  margin-bottom: 12px;
}

.condition-item,
.field-item {
  display: flex;
  gap: 8px;
  align-items: center;
}

.sql-editor {
  :deep(.el-textarea__inner) {
    font-family: 'Monaco', 'Menlo', 'Consolas', monospace;
    font-size: 12px;
  }
}

.output-hint {
  font-size: 12px;
  color: #606266;
  background: #f5f7fa;
  padding: 12px;
  border-radius: 4px;

  ul {
    margin: 0;
    padding-left: 20px;
  }

  li {
    margin: 4px 0;
  }

  code {
    background: #e4e7ed;
    padding: 2px 6px;
    border-radius: 3px;
    font-family: monospace;
  }
}
</style>

