<template>
  <div class="app-card new-card">
    <div class="new-card-content">
      <div class="create-app-title">创建应用</div>
      <button type="button" class="create-option" @click="handleCreateBlank">
        <el-icon class="option-icon"><Plus /></el-icon>
        <span>创建空白应用</span>
      </button>
      <button type="button" class="create-option" @click="handleCreateFromTemplate">
        <el-icon class="option-icon"><Document /></el-icon>
        <span>从应用模板创建</span>
      </button>
      <button type="button" class="create-option" @click="handleImportDSL">
        <el-icon class="option-icon"><Upload /></el-icon>
        <span>导入 DSL 文件</span>
      </button>
    </div>
  </div>
</template>

<script setup lang="ts">
import { Plus, Document, Upload } from '@element-plus/icons-vue'
import { ElIcon } from 'element-plus'

const emit = defineEmits<{
  createBlank: []
  createFromTemplate: []
  importDSL: []
}>()

const handleCreateBlank = () => {
  emit('createBlank')
}

const handleCreateFromTemplate = () => {
  emit('createFromTemplate')
}

const handleImportDSL = () => {
  emit('importDSL')
}
</script>

<style scoped lang="scss">
.app-card.new-card {
  position: relative;
  background: var(--card-bg, #fff);
  border: 1px solid var(--border-light, #e5e7eb);
  border-radius: 12px;
  box-shadow: 0 1px 2px 0 rgba(0, 0, 0, 0.05);
  height: 160px;
  display: flex;
  flex-direction: column;
  overflow: hidden;
  transition: all 0.2s ease-in-out;

  &:hover {
    box-shadow:
      0 10px 15px -3px rgba(0, 0, 0, 0.1),
      0 4px 6px -2px rgba(0, 0, 0, 0.05);
  }

  .new-card-content {
    flex: 1;
    display: flex;
    flex-direction: column;
    padding: 8px 0;

    .create-app-title {
      padding: 8px 24px 4px;
      font-size: 12px;
      font-weight: 500;
      line-height: 18px;
      color: var(--text-tertiary, #9ca3af);
    }

    .create-option {
      display: flex;
      align-items: center;
      width: 100%;
      padding: 7px 24px;
      font-size: 13px;
      font-weight: 500;
      line-height: 18px;
      color: var(--text-tertiary, #9ca3af);
      background: transparent;
      border: none;
      cursor: pointer;
      transition: all 0.15s ease;
      text-align: left;

      &:hover {
        background: var(--state-base-hover, #f3f4f6);
        color: var(--text-secondary, #6b7280);
      }

      .option-icon {
        width: 16px;
        height: 16px;
        margin-right: 8px;
        flex-shrink: 0;
      }
    }
  }
}
</style>
