<template>
  <div class="create-app-card" @click="$emit('click')">
    <div class="create-icon">
      <Icon icon="mdi:plus-circle-outline" :size="64" />
    </div>
    <div class="create-text">
      <h3>新建应用</h3>
      <p>从零开始创建，或使用模板快速开始</p>
    </div>
  </div>
</template>

<script setup lang="ts">
defineEmits<{
  click: []
}>()
</script>

<style scoped lang="less">
.create-app-card {
  position: relative;
  padding: 40px 20px;
  border: 2px dashed var(--el-border-color);
  border-radius: 12px;
  background: var(--el-fill-color-blank);
  cursor: pointer;
  transition: all 0.3s ease;
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  min-height: 280px;

  &:hover {
    border-color: var(--el-color-primary);
    background: var(--el-color-primary-light-9);

    .create-icon {
      color: var(--el-color-primary);
      transform: scale(1.1);
    }
  }

  .create-icon {
    color: var(--el-text-color-secondary);
    transition: all 0.3s ease;
    margin-bottom: 16px;
  }

  .create-text {
    text-align: center;

    h3 {
      margin: 0 0 8px 0;
      font-size: 18px;
      font-weight: 600;
      color: var(--el-text-color-primary);
    }

    p {
      margin: 0;
      font-size: 14px;
      color: var(--el-text-color-secondary);
    }
  }
}
</style>
