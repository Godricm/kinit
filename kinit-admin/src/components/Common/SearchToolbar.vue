<template>
  <div class="search-toolbar">
    <el-input
      v-model="searchKeyword"
      :placeholder="searchPlaceholder"
      clearable
      style="width: 240px"
      @clear="handleSearch"
      @keyup.enter="handleSearch"
    >
      <template #prefix>
        <el-icon><Search /></el-icon>
      </template>
    </el-input>

    <slot name="filters"></slot>

    <div class="toolbar-actions">
      <slot name="actions"></slot>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, watch } from 'vue'
import { Search } from '@element-plus/icons-vue'
import { ElInput, ElIcon } from 'element-plus'

interface Props {
  modelValue?: string
  searchPlaceholder?: string
}

const props = withDefaults(defineProps<Props>(), {
  searchPlaceholder: '搜索...'
})

const emit = defineEmits<{
  'update:modelValue': [value: string]
  search: [keyword: string]
  clear: []
}>()

const searchKeyword = ref(props.modelValue || '')

watch(
  () => props.modelValue,
  (val) => {
    searchKeyword.value = val || ''
  }
)

watch(searchKeyword, (val) => {
  emit('update:modelValue', val)
})

const handleSearch = () => {
  emit('search', searchKeyword.value)
}

watch(searchKeyword, (val) => {
  if (!val) {
    emit('clear')
  }
})
</script>

<style scoped lang="scss">
.search-toolbar {
  display: flex;
  align-items: center;
  gap: var(--spacing-md);
  margin-bottom: var(--spacing-lg);
  flex-wrap: wrap;

  .toolbar-actions {
    display: flex;
    align-items: center;
    gap: var(--spacing-sm);
    margin-left: auto;
  }
}

@media (max-width: 768px) {
  .search-toolbar {
    .toolbar-actions {
      margin-left: 0;
      width: 100%;
      flex-direction: column;
      align-items: stretch;
    }
  }
}
</style>
