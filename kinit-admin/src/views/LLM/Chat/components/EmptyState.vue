<template>
  <div class="empty-state">
    <div class="empty-content">
      <!-- 应用图标 -->
      <div class="app-icon">
        <Icon :icon="app?.icon || 'mdi:robot'" :size="64" />
      </div>

      <!-- 欢迎信息 -->
      <h2 class="welcome-title">欢迎使用 {{ app?.name || '应用' }}</h2>
      <p class="welcome-description">{{
        app?.description || '开始新对话，或从左侧选择历史对话'
      }}</p>

      <!-- 快速开始 -->
      <div class="quick-start">
        <h3>快速开始</h3>
        <ElButton type="primary" size="large" @click="handleNewConversation">
          <Icon icon="mdi:plus-circle" />
          开始新对话
        </ElButton>
      </div>

      <!-- 示例问题 (可选) -->
      <div v-if="suggestedPrompts.length > 0" class="suggested-prompts">
        <h3>您可以问我</h3>
        <div class="prompt-list">
          <div
            v-for="(prompt, index) in suggestedPrompts"
            :key="index"
            class="prompt-item"
            @click="$emit('selectPrompt', prompt)"
          >
            <Icon icon="mdi:lightbulb-outline" />
            <span>{{ prompt }}</span>
          </div>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ElButton } from 'element-plus'
import type { AppForm } from '@/api/llm/app'

interface Props {
  app: AppForm | null
}

const props = defineProps<Props>()
const emit = defineEmits<{
  newConversation: []
  selectPrompt: [prompt: string]
}>()

const handleNewConversation = () => {
  emit('newConversation')
}

// 示例提示词（可以从应用配置中读取）
const suggestedPrompts = ['帮我写一篇产品介绍', '如何提高工作效率？', '给我一些创意灵感']
</script>

<style scoped lang="less">
.empty-state {
  flex: 1;
  display: flex;
  align-items: center;
  justify-content: center;
  padding: 40px;
  background: var(--el-bg-color);

  .empty-content {
    max-width: 600px;
    text-align: center;

    .app-icon {
      margin: 0 auto 24px;
      width: 96px;
      height: 96px;
      display: flex;
      align-items: center;
      justify-content: center;
      background: linear-gradient(
        135deg,
        var(--el-color-primary-light-9),
        var(--el-color-primary-light-8)
      );
      border-radius: 24px;
      color: var(--el-color-primary);
    }

    .welcome-title {
      margin: 0 0 12px 0;
      font-size: 28px;
      font-weight: 600;
      color: var(--el-text-color-primary);
    }

    .welcome-description {
      margin: 0 0 32px 0;
      font-size: 16px;
      color: var(--el-text-color-secondary);
      line-height: 1.6;
    }

    .quick-start {
      margin-bottom: 40px;

      h3 {
        margin: 0 0 16px 0;
        font-size: 16px;
        font-weight: 600;
        color: var(--el-text-color-primary);
      }
    }

    .suggested-prompts {
      h3 {
        margin: 0 0 16px 0;
        font-size: 16px;
        font-weight: 600;
        color: var(--el-text-color-primary);
      }

      .prompt-list {
        display: flex;
        flex-direction: column;
        gap: 12px;

        .prompt-item {
          display: flex;
          align-items: center;
          gap: 12px;
          padding: 16px;
          background: var(--el-fill-color-blank);
          border: 1px solid var(--el-border-color);
          border-radius: 12px;
          cursor: pointer;
          transition: all 0.3s;
          text-align: left;

          &:hover {
            border-color: var(--el-color-primary);
            background: var(--el-color-primary-light-9);
            transform: translateY(-2px);
            box-shadow: 0 4px 12px rgba(0, 0, 0, 0.08);
          }

          span {
            flex: 1;
            font-size: 14px;
            color: var(--el-text-color-primary);
          }
        }
      }
    }
  }
}
</style>
