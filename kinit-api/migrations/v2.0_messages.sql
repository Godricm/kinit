-- ============================================
-- Kinit v2.0 数据库迁移 - messages 表
-- ============================================

-- 1. 修改 messages 表
ALTER TABLE `messages`
-- 添加 UUID 字段
ADD COLUMN `uuid` VARCHAR(36) NOT NULL DEFAULT '' COMMENT 'UUID' AFTER `id`,
ADD UNIQUE INDEX `idx_msg_uuid` (`uuid`),

-- 修改 conversation_id 关联（保留 INT）
ADD COLUMN `conversation_uuid` VARCHAR(36) COMMENT '对话UUID' AFTER `conversation_id`,
ADD INDEX `idx_msg_conv_uuid` (`conversation_uuid`),

-- 新增字段
ADD COLUMN `workflow_run_id` VARCHAR(36) COMMENT '工作流运行ID' AFTER `conversation_uuid`,
ADD COLUMN `model_provider` VARCHAR(255) COMMENT '模型提供商' AFTER `meta_info`,
ADD COLUMN `model_id` VARCHAR(255) COMMENT '模型ID' AFTER `model_provider`,
ADD COLUMN `override_model_configs` JSON COMMENT '覆盖模型配置' AFTER `model_id`,
ADD COLUMN `total_price` DECIMAL(10,7) COMMENT '总价格' AFTER `answer_price`,
ADD COLUMN `currency` VARCHAR(20) DEFAULT 'USD' COMMENT '货币单位' AFTER `total_price`,
ADD COLUMN `provider_response_latency` DECIMAL(10,4) COMMENT '提供商响应延迟' AFTER `currency`,
ADD COLUMN `feedback_rating` INT COMMENT '反馈评分 (1-5)' AFTER `provider_response_latency`,
ADD COLUMN `feedback_content` TEXT COMMENT '反馈内容' AFTER `feedback_rating`,
ADD COLUMN `feedback_from_user_id` INT COMMENT '反馈用户ID' AFTER `feedback_content`,
ADD COLUMN `feedback_at` DATETIME COMMENT '反馈时间' AFTER `feedback_from_user_id`,
ADD COLUMN `annotation_id` VARCHAR(36) COMMENT '标注ID' AFTER `feedback_at`,
ADD COLUMN `annotation_hit_history_id` VARCHAR(36) COMMENT '标注命中历史ID' AFTER `annotation_id`,
ADD COLUMN `agent_based` TINYINT(1) DEFAULT 0 COMMENT '是否基于Agent' AFTER `annotation_hit_history_id`,
ADD COLUMN `status` VARCHAR(255) DEFAULT 'normal' COMMENT '消息状态' AFTER `agent_based`,
ADD COLUMN `error` JSON COMMENT '错误信息' AFTER `status`,
ADD COLUMN `parent_message_id` VARCHAR(36) COMMENT '父消息ID' AFTER `error`;

-- 修改 Token 和价格字段精度
ALTER TABLE `messages`
MODIFY COLUMN `message_tokens` INT COMMENT '消息Token数量',
MODIFY COLUMN `answer_tokens` INT COMMENT '回答Token数量',
MODIFY COLUMN `message_price` DECIMAL(10,7) COMMENT '消息价格',
MODIFY COLUMN `answer_price` DECIMAL(10,7) COMMENT '回答价格';

-- 为已有记录生成 UUID
UPDATE `messages` SET `uuid` = UUID() WHERE `uuid` = '';

-- 更新 conversation_uuid（关联 conversations 表）
UPDATE `messages` m 
INNER JOIN `conversations` c ON m.conversation_id = c.id 
SET m.conversation_uuid = c.uuid 
WHERE m.conversation_uuid IS NULL OR m.conversation_uuid = '';

-- 输出完成信息
SELECT '✅ messages 表迁移完成' as status;


