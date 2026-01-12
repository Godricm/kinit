-- ============================================
-- Kinit v2.0 数据库迁移 - conversations 表
-- ============================================

-- 1. 修改 conversations 表
ALTER TABLE `conversations`
-- 修改 ID 字段类型（保留 INT，添加 UUID）
ADD COLUMN `uuid` VARCHAR(36) NOT NULL DEFAULT '' COMMENT 'UUID' AFTER `id`,
ADD UNIQUE INDEX `idx_conv_uuid` (`uuid`),

-- 新增字段
ADD COLUMN `app_model_config_id` VARCHAR(36) COMMENT '应用模型配置ID' AFTER `last_message_id`,
ADD COLUMN `model_provider` VARCHAR(255) COMMENT '模型提供商' AFTER `app_model_config_id`,
ADD COLUMN `model_id` VARCHAR(255) COMMENT '模型ID' AFTER `model_provider`,
ADD COLUMN `override_model_configs` JSON COMMENT '覆盖模型配置' AFTER `model_id`,
ADD COLUMN `summary` TEXT COMMENT '对话总结' AFTER `override_model_configs`,
ADD COLUMN `system_instruction` TEXT COMMENT '系统指令' AFTER `summary`,
ADD COLUMN `system_instruction_tokens` INT COMMENT '系统指令Token数量' AFTER `system_instruction`,
ADD COLUMN `invoke_from` VARCHAR(255) COMMENT '调用来源' AFTER `system_instruction_tokens`,
ADD COLUMN `from_account_id` INT COMMENT '来源账户ID' AFTER `invoke_from`,
ADD COLUMN `read_at` DATETIME COMMENT '阅读时间' AFTER `from_account_id`,
ADD COLUMN `read_account_id` INT COMMENT '阅读账户ID' AFTER `read_at`,
ADD COLUMN `dialogue_count` INT DEFAULT 0 COMMENT '对话轮次' AFTER `read_account_id`,
ADD COLUMN `mode` VARCHAR(255) DEFAULT 'chat' COMMENT '对话模式' AFTER `dialogue_count`,
ADD COLUMN `status` VARCHAR(255) DEFAULT 'normal' COMMENT '对话状态' AFTER `mode`,
ADD COLUMN `pin_at` DATETIME COMMENT '置顶时间' AFTER `status`,
ADD COLUMN `pin_from_account_id` INT COMMENT '置顶操作账户ID' AFTER `pin_at`;

-- 修改 inputs 默认值
ALTER TABLE `conversations`
MODIFY COLUMN `inputs` JSON DEFAULT (JSON_OBJECT()) COMMENT '对话输入';

-- 为已有记录生成 UUID
UPDATE `conversations` SET `uuid` = UUID() WHERE `uuid` = '';

-- 输出完成信息
SELECT '✅ conversations 表迁移完成' as status;


