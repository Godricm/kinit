-- ============================================
-- Kinit v2.0 数据库迁移 - 新表创建
-- ============================================

-- 1. 创建 message_agent_thoughts 表
CREATE TABLE IF NOT EXISTS `message_agent_thoughts` (
  `id` INT NOT NULL AUTO_INCREMENT COMMENT '主键ID',
  `uuid` VARCHAR(36) NOT NULL COMMENT 'UUID',
  `message_id` INT NOT NULL COMMENT '消息ID',
  `message_uuid` VARCHAR(36) NOT NULL COMMENT '消息UUID',
  `position` INT NOT NULL COMMENT '思考步骤顺序',
  `thought` TEXT COMMENT '思考内容',
  `tool_name` VARCHAR(255) COMMENT '工具名称',
  `tool_input` JSON COMMENT '工具输入',
  `observation` TEXT COMMENT '观察结果',
  `process_status` VARCHAR(255) DEFAULT 'normal' COMMENT '处理状态',
  `tokens` INT COMMENT 'Token数量',
  `price` DECIMAL(10,7) COMMENT '价格',
  `tool_invoke_latency` DECIMAL(10,4) COMMENT '工具调用延迟（秒）',
  `prompt_tokens` INT COMMENT '提示Token数量',
  `completion_tokens` INT COMMENT '完成Token数量',
  `create_datetime` DATETIME DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
  `update_datetime` DATETIME DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
  `delete_datetime` DATETIME COMMENT '删除时间',
  PRIMARY KEY (`id`),
  UNIQUE KEY `idx_agent_thought_uuid` (`uuid`),
  KEY `idx_agent_thought_message_id` (`message_id`),
  KEY `idx_agent_thought_message_uuid` (`message_uuid`),
  KEY `idx_agent_thought_created` (`create_datetime`),
  CONSTRAINT `fk_agent_thought_message` FOREIGN KEY (`message_id`) REFERENCES `messages` (`id`) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='消息 Agent 思考过程表';

-- 2. 创建 message_files 表
CREATE TABLE IF NOT EXISTS `message_files` (
  `id` INT NOT NULL AUTO_INCREMENT COMMENT '主键ID',
  `uuid` VARCHAR(36) NOT NULL COMMENT 'UUID',
  `message_id` INT NOT NULL COMMENT '消息ID',
  `message_uuid` VARCHAR(36) NOT NULL COMMENT '消息UUID',
  `file_id` VARCHAR(36) NOT NULL COMMENT '文件ID (MinIO)',
  `file_type` VARCHAR(255) COMMENT '文件类型',
  `file_name` VARCHAR(255) COMMENT '文件名称',
  `file_size` INT COMMENT '文件大小 (字节)',
  `file_url` TEXT COMMENT '文件URL',
  `created_by` INT COMMENT '创建者用户ID',
  `create_datetime` DATETIME DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
  `update_datetime` DATETIME DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
  `delete_datetime` DATETIME COMMENT '删除时间',
  PRIMARY KEY (`id`),
  UNIQUE KEY `idx_message_file_uuid` (`uuid`),
  KEY `idx_message_file_message_id` (`message_id`),
  KEY `idx_message_file_message_uuid` (`message_uuid`),
  CONSTRAINT `fk_message_file_message` FOREIGN KEY (`message_id`) REFERENCES `messages` (`id`) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='消息文件表';

-- 3. 创建 message_annotations 表
CREATE TABLE IF NOT EXISTS `message_annotations` (
  `id` INT NOT NULL AUTO_INCREMENT COMMENT '主键ID',
  `uuid` VARCHAR(36) NOT NULL COMMENT 'UUID',
  `message_id` INT NOT NULL COMMENT '消息ID',
  `message_uuid` VARCHAR(36) NOT NULL COMMENT '消息UUID',
  `original_content` TEXT NOT NULL COMMENT '原始消息内容',
  `annotated_content` TEXT NOT NULL COMMENT '标注后的消息内容',
  `status` VARCHAR(255) DEFAULT 'pending' COMMENT '标注状态 (pending, approved, rejected)',
  `annotated_by` INT COMMENT '标注人用户ID',
  `annotated_at` DATETIME COMMENT '标注时间',
  `review_by` INT COMMENT '审核人用户ID',
  `review_at` DATETIME COMMENT '审核时间',
  `review_feedback` TEXT COMMENT '审核反馈',
  `create_datetime` DATETIME DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
  `update_datetime` DATETIME DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
  `delete_datetime` DATETIME COMMENT '删除时间',
  PRIMARY KEY (`id`),
  UNIQUE KEY `idx_message_annotation_uuid` (`uuid`),
  KEY `idx_message_annotation_message_id` (`message_id`),
  KEY `idx_message_annotation_message_uuid` (`message_uuid`),
  KEY `idx_message_annotation_status` (`status`),
  CONSTRAINT `fk_message_annotation_message` FOREIGN KEY (`message_id`) REFERENCES `messages` (`id`) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='消息标注表';

-- 4. 创建 message_annotation_hit_histories 表
CREATE TABLE IF NOT EXISTS `message_annotation_hit_histories` (
  `id` INT NOT NULL AUTO_INCREMENT COMMENT '主键ID',
  `uuid` VARCHAR(36) NOT NULL COMMENT 'UUID',
  `annotation_id` INT NOT NULL COMMENT '标注ID',
  `annotation_uuid` VARCHAR(36) NOT NULL COMMENT '标注UUID',
  `message_id` INT NOT NULL COMMENT '消息ID',
  `message_uuid` VARCHAR(36) NOT NULL COMMENT '消息UUID',
  `hit_at` DATETIME DEFAULT CURRENT_TIMESTAMP COMMENT '命中时间',
  `hit_by` INT COMMENT '命中操作用户ID',
  `is_active` TINYINT(1) DEFAULT 1 COMMENT '是否激活',
  `create_datetime` DATETIME DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
  `update_datetime` DATETIME DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
  `delete_datetime` DATETIME COMMENT '删除时间',
  PRIMARY KEY (`id`),
  UNIQUE KEY `idx_annotation_hit_uuid` (`uuid`),
  KEY `idx_annotation_hit_annotation_id` (`annotation_id`),
  KEY `idx_annotation_hit_message_id` (`message_id`),
  CONSTRAINT `fk_annotation_hit_annotation` FOREIGN KEY (`annotation_id`) REFERENCES `message_annotations` (`id`) ON DELETE CASCADE,
  CONSTRAINT `fk_annotation_hit_message` FOREIGN KEY (`message_id`) REFERENCES `messages` (`id`) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='消息标注命中历史表';

-- 输出完成信息
SELECT '✅ 新表创建完成' as status;
SELECT '✅ 数据库迁移全部完成！' as final_status;


