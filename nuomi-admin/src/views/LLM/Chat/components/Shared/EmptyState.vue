<template>
  <div class="empty-state">
    <div class="empty-content">
      <div class="empty-icon">
        <Icon icon="mdi:chat-outline" :size="120" />
      </div>
      <h2>{{ app?.name }}</h2>
      <p class="empty-description">{{ app?.description || '开始新对话，或从左侧选择历史对话' }}</p>

      <BaseButton type="primary" size="large" @click="$emit('new-conversation')">
        <Icon icon="mdi:plus" />
        开始对话
      </BaseButton>

      <!-- 快速提示词（如果应用有配置） -->
      <div v-if="suggestedPrompts.length > 0" class="suggested-prompts">
        <h3>💬 常见问题</h3>
        <div class="prompt-grid">
          <div
            v-for="(prompt, index) in suggestedPrompts"
            :key="index"
            class="prompt-item"
            @click="handleSelectPrompt(prompt)"
          >
            {{ prompt }}
          </div>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import type { LLMApp } from '@/api/llm/app'

interface Props {
  app?: LLMApp | null
}

defineProps<Props>()

const emit = defineEmits<{
  'new-conversation': []
  'select-prompt': [prompt: string]
}>()

// TODO: 从应用配置中获取建议提示词
const suggestedPrompts = ['如何使用这个功能？', '能帮我解决什么问题？', '有哪些使用技巧？']

const handleSelectPrompt = (prompt: string) => {
  emit('select-prompt', prompt)
}
</script>

<style scoped lang="less">
.empty-state {
  height: 100%;
  display: flex;
  align-items: center;
  justify-content: center;
  padding: 40px;
  background: var(--el-bg-color);

  .empty-content {
    text-align: center;
    max-width: 600px;

    .empty-icon {
      margin-bottom: 24px;
      color: var(--el-color-primary);
      opacity: 0.3;
    }

    h2 {
      margin: 0 0 12px 0;
      font-size: 28px;
      font-weight: 600;
      color: var(--el-text-color-primary);
    }

    .empty-description {
      margin: 0 0 32px 0;
      font-size: 16px;
      color: var(--el-text-color-secondary);
      line-height: 1.6;
    }

    .suggested-prompts {
      margin-top: 48px;

      h3 {
        margin: 0 0 20px 0;
        font-size: 18px;
        font-weight: 600;
        color: var(--el-text-color-primary);
      }

      .prompt-grid {
        display: grid;
        grid-template-columns: repeat(auto-fit, minmax(200px, 1fr));
        gap: 12px;

        .prompt-item {
          padding: 16px;
          border: 1px solid var(--el-border-color);
          border-radius: 8px;
          background: var(--el-fill-color-blank);
          cursor: pointer;
          transition: all 0.2s;
          font-size: 14px;
          color: var(--el-text-color-regular);

          &:hover {
            border-color: var(--el-color-primary);
            background: var(--el-color-primary-light-9);
            color: var(--el-color-primary);
            transform: translateY(-2px);
          }
        }
      }
    }
  }
}
</style>
