<template>
  <div class="empty-state">
    <div class="empty-content">
      <el-icon class="empty-icon" :size="iconSize">
        <component :is="iconComponent" />
      </el-icon>
      <p class="empty-title">{{ title }}</p>
      <p class="empty-description" v-if="description">{{ description }}</p>
      <div class="empty-action" v-if="$slots.action || canAction">
        <slot name="action">
          <el-button v-if="canAction" type="primary" @click="$emit('action')">
            {{ actionText }}
          </el-button>
        </slot>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { computed } from 'vue'
import { ElIcon, ElButton } from 'element-plus'
import { Document, FolderOpened, Search, Box } from '@element-plus/icons-vue'

interface Props {
  type?: 'empty' | 'search' | 'folder' | 'box'
  title?: string
  description?: string
  actionText?: string
  canAction?: boolean
  iconSize?: number
}

const props = withDefaults(defineProps<Props>(), {
  type: 'empty',
  title: '暂无数据',
  description: '',
  actionText: '创建',
  canAction: false,
  iconSize: 64
})

const emit = defineEmits<{
  action: []
}>()

const iconComponent = computed(() => {
  const iconMap = {
    empty: Document,
    search: Search,
    folder: FolderOpened,
    box: Box
  }
  return iconMap[props.type] || Document
})
</script>

<style scoped lang="scss">
.empty-state {
  display: flex;
  align-items: center;
  justify-content: center;
  min-height: 400px;
  padding: 48px 24px;

  .empty-content {
    text-align: center;

    .empty-icon {
      color: var(--text-placeholder);
      margin-bottom: 16px;
    }

    .empty-title {
      font-size: 16px;
      font-weight: 500;
      color: var(--text-primary);
      margin: 0 0 8px 0;
    }

    .empty-description {
      font-size: 14px;
      color: var(--text-secondary);
      margin: 0 0 24px 0;
    }

    .empty-action {
      margin-top: 24px;
    }
  }
}
</style>
