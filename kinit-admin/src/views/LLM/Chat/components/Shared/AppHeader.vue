<template>
  <div class="app-header">
    <div class="header-left">
      <ElButton circle size="default" @click="$emit('back')">
        <Icon icon="mdi:arrow-left" />
      </ElButton>
      <div class="app-info">
        <h2 class="app-name">{{ app?.name || '加载中...' }}</h2>
        <span v-if="app?.description" class="app-description">{{ app.description }}</span>
      </div>
    </div>

    <div class="header-right">
      <ElButton circle size="default" @click="handleSettings">
        <Icon icon="mdi:cog" />
      </ElButton>
    </div>
  </div>
</template>

<script setup lang="ts">
import { useRouter } from 'vue-router'
import type { LLMApp } from '@/api/llm/app'

interface Props {
  app?: LLMApp | null
}

const props = defineProps<Props>()

defineEmits<{
  back: []
}>()

const router = useRouter()

const handleSettings = () => {
  if (props.app) {
    router.push(`/llm/app/${props.app.id}?tab=configuration`)
  }
}
</script>

<style scoped lang="less">
.app-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 16px 24px;
  border-bottom: 1px solid var(--el-border-color);
  background: var(--el-bg-color);

  .header-left {
    display: flex;
    align-items: center;
    gap: 16px;
    flex: 1;
    overflow: hidden;

    .app-info {
      display: flex;
      flex-direction: column;
      gap: 4px;
      overflow: hidden;

      .app-name {
        margin: 0;
        font-size: 18px;
        font-weight: 600;
        color: var(--el-text-color-primary);
        overflow: hidden;
        text-overflow: ellipsis;
        white-space: nowrap;
      }

      .app-description {
        font-size: 13px;
        color: var(--el-text-color-secondary);
        overflow: hidden;
        text-overflow: ellipsis;
        white-space: nowrap;
      }
    }
  }

  .header-right {
    display: flex;
    align-items: center;
    gap: 8px;
  }
}
</style>
