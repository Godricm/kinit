<script setup lang="ts">
import { ref } from 'vue'
import { ElButton, ElIcon, ElPopover, ElInput, ElMessage } from 'element-plus'
import { CircleCheck, CircleClose } from '@element-plus/icons-vue'
import { addMessageFeedbackApi, type MessageFeedback } from '@/api/llm/chat'

interface Props {
  messageId?: number
  currentRating?: string | null
  currentContent?: string | null
}

const props = defineProps<Props>()

const feedbackContent = ref(props.currentContent || '')
const isSubmitting = ref(false)
const localRating = ref(props.currentRating || null)

// 提交反馈
const submitFeedback = async (rating: 'like' | 'dislike') => {
  if (!props.messageId) {
    ElMessage.warning('消息 ID 不存在')
    return
  }

  isSubmitting.value = true
  try {
    const feedback: MessageFeedback = {
      rating,
      content: feedbackContent.value || undefined
    }

    await addMessageFeedbackApi(props.messageId, feedback)
    localRating.value = rating
    ElMessage.success('反馈已提交')
  } catch (error: any) {
    console.error('提交反馈失败:', error)
    ElMessage.error(error.message || '提交反馈失败')
  } finally {
    isSubmitting.value = false
  }
}

// 快速点赞/点踩（无需内容）
const quickFeedback = async (rating: 'like' | 'dislike') => {
  feedbackContent.value = ''
  await submitFeedback(rating)
}
</script>

<template>
  <div class="message-feedback">
    <!-- 点赞按钮 -->
    <ElButton
      :type="localRating === 'like' ? 'success' : 'default'"
      :disabled="isSubmitting"
      size="small"
      text
      @click="quickFeedback('like')"
      title="有帮助"
    >
      <ElIcon :size="16">
        <CircleCheck />
      </ElIcon>
    </ElButton>

    <!-- 点踩按钮（带反馈内容输入） -->
    <ElPopover placement="top" :width="300" trigger="click" :disabled="isSubmitting">
      <template #reference>
        <ElButton
          :type="localRating === 'dislike' ? 'danger' : 'default'"
          :disabled="isSubmitting"
          size="small"
          text
          title="没有帮助"
        >
          <ElIcon :size="16">
            <CircleClose />
          </ElIcon>
        </ElButton>
      </template>

      <div style="padding: 8px 0">
        <div style="font-weight: 500; margin-bottom: 8px; font-size: 14px">
          这个回答有什么问题？（可选）
        </div>
        <ElInput
          v-model="feedbackContent"
          type="textarea"
          :rows="3"
          placeholder="请描述问题，帮助我们改进..."
          maxlength="500"
          show-word-limit
        />
        <div style="margin-top: 12px; text-align: right">
          <ElButton
            type="primary"
            size="small"
            :loading="isSubmitting"
            @click="submitFeedback('dislike')"
          >
            提交反馈
          </ElButton>
        </div>
      </div>
    </ElPopover>
  </div>
</template>

<style scoped>
.message-feedback {
  display: inline-flex;
  gap: 4px;
  align-items: center;
}

.message-feedback :deep(.el-button) {
  padding: 4px 8px;
}

.message-feedback :deep(.el-button):hover {
  background-color: var(--el-fill-color-light);
}

.message-feedback :deep(.el-button.is-text.el-button--success) {
  color: var(--el-color-success);
}

.message-feedback :deep(.el-button.is-text.el-button--danger) {
  color: var(--el-color-danger);
}
</style>
