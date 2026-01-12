<script setup lang="ts">
import { ref } from 'vue'
import { ElButton, ElIcon, ElDialog, ElInput, ElMessage } from 'element-plus'
import { Edit } from '@element-plus/icons-vue'
import { addMessageAnnotationApi, type MessageAnnotation } from '@/api/llm/chat'

interface Props {
  messageId?: number
  messageContent?: string
}

const props = defineProps<Props>()

const dialogVisible = ref(false)
const annotationForm = ref({
  question: '',
  content: ''
})
const isSubmitting = ref(false)
const hasAnnotation = ref(false)

// 打开注释对话框
const openDialog = () => {
  annotationForm.value = {
    question: '',
    content: props.messageContent || ''
  }
  dialogVisible.value = true
}

// 提交注释
const submitAnnotation = async () => {
  if (!props.messageId) {
    ElMessage.warning('消息 ID 不存在')
    return
  }

  if (!annotationForm.value.content.trim()) {
    ElMessage.warning('请输入改进后的回答')
    return
  }

  isSubmitting.value = true
  try {
    const annotation: MessageAnnotation = {
      question: annotationForm.value.question || undefined,
      content: annotationForm.value.content
    }

    await addMessageAnnotationApi(props.messageId, annotation)
    hasAnnotation.value = true
    dialogVisible.value = false
    ElMessage.success('注释已保存')
  } catch (error: any) {
    console.error('提交注释失败:', error)
    ElMessage.error(error.message || '提交注释失败')
  } finally {
    isSubmitting.value = false
  }
}
</script>

<template>
  <div class="message-annotation">
    <!-- 注释按钮 -->
    <ElButton
      :type="hasAnnotation ? 'warning' : 'default'"
      size="small"
      text
      @click="openDialog"
      :title="hasAnnotation ? '已标注' : '标注改进'"
    >
      <ElIcon :size="16">
        <Edit />
      </ElIcon>
      <span style="margin-left: 4px">{{ hasAnnotation ? '已标注' : '标注' }}</span>
    </ElButton>

    <!-- 注释对话框 -->
    <ElDialog v-model="dialogVisible" title="标注改进" width="600px" :close-on-click-modal="false">
      <div style="padding: 0 20px">
        <div style="margin-bottom: 20px">
          <div style="font-weight: 500; margin-bottom: 8px; color: var(--el-text-color-primary)">
            原始问题（可选）
          </div>
          <ElInput
            v-model="annotationForm.question"
            placeholder="如果原始问题有歧义，可以在这里澄清..."
            maxlength="500"
          />
        </div>

        <div style="margin-bottom: 20px">
          <div style="font-weight: 500; margin-bottom: 8px; color: var(--el-text-color-primary)">
            改进后的回答 <span style="color: #f56c6c">*</span>
          </div>
          <ElInput
            v-model="annotationForm.content"
            type="textarea"
            :rows="8"
            placeholder="请输入更好的回答..."
            maxlength="2000"
            show-word-limit
          />
          <div style="margin-top: 8px; font-size: 12px; color: #909399; line-height: 1.6">
            💡 提示：标注的内容将用于改进 AI 回答质量
          </div>
        </div>
      </div>

      <template #footer>
        <div style="text-align: right">
          <ElButton @click="dialogVisible = false">取消</ElButton>
          <ElButton type="primary" :loading="isSubmitting" @click="submitAnnotation">
            提交标注
          </ElButton>
        </div>
      </template>
    </ElDialog>
  </div>
</template>

<style scoped>
.message-annotation {
  display: inline-block;
}

.message-annotation :deep(.el-button) {
  padding: 4px 8px;
}

.message-annotation :deep(.el-button):hover {
  background-color: var(--el-fill-color-light);
}

.message-annotation :deep(.el-button.is-text.el-button--warning) {
  color: var(--el-color-warning);
}
</style>
