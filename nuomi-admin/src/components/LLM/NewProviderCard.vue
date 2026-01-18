<template>
  <div class="provider-card new-card" @click="handleClick">
    <div class="new-card-content">
      <el-icon class="new-icon"><Plus /></el-icon>
      <p class="new-text">添加提供商</p>
    </div>
  </div>
</template>

<script setup lang="ts">
import { Plus } from '@element-plus/icons-vue'
import { ElIcon } from 'element-plus'

const emit = defineEmits<{
  click: []
}>()

const handleClick = () => {
  emit('click')
}
</script>

<style scoped lang="scss">
.provider-card.new-card {
  background: var(--bg-secondary);
  border: 2px dashed var(--border-base);
  border-radius: var(--border-radius-lg);
  cursor: pointer;
  transition: all var(--transition-duration-base) var(--transition-ease);
  margin-bottom: var(--spacing-md);
  min-height: 120px;

  &:hover {
    border-color: var(--color-primary);
    background: var(--color-primary-light-9);
    border-style: solid;
  }

  .new-card-content {
    display: flex;
    flex-direction: column;
    align-items: center;
    justify-content: center;
    height: 100%;
    min-height: 120px;
    padding: var(--spacing-lg);
    gap: var(--spacing-md);

    .new-icon {
      font-size: 32px;
      color: var(--color-primary);
    }

    .new-text {
      font-size: 14px;
      color: var(--text-secondary);
      margin: 0;
      font-weight: 500;
    }
  }
}
</style>
