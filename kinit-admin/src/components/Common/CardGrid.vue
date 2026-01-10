<template>
  <div class="card-grid" :class="gridClass">
    <slot></slot>
  </div>
</template>

<script setup lang="ts">
import { computed } from 'vue'

interface Props {
  columns?: number // 自定义列数，0 表示自动响应式
}

const props = withDefaults(defineProps<Props>(), {
  columns: 0
})

const gridClass = computed(() => {
  if (props.columns > 0) {
    return `grid-cols-${props.columns}`
  }
  return 'grid-responsive'
})
</script>

<style scoped lang="scss">
.card-grid {
  display: grid;
  gap: var(--spacing-lg);

  &.grid-responsive {
    grid-template-columns: repeat(auto-fill, minmax(280px, 1fr));
  }

  // 响应式断点
  @media (max-width: 767px) {
    grid-template-columns: 1fr;
  }

  @media (min-width: 768px) and (max-width: 1023px) {
    &.grid-responsive {
      grid-template-columns: repeat(2, 1fr);
    }
  }

  @media (min-width: 1024px) and (max-width: 1279px) {
    &.grid-responsive {
      grid-template-columns: repeat(3, 1fr);
    }
  }

  @media (min-width: 1280px) {
    &.grid-responsive {
      grid-template-columns: repeat(4, 1fr);
    }
  }
}
</style>

