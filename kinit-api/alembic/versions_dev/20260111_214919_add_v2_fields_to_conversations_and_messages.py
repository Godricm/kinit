"""add v2.0 fields to conversations and messages tables

Revision ID: 20260111_214919
Revises: 20260109_000000
Create Date: 2026-01-11 21:49:19

"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import mysql
import uuid

# revision identifiers, used by Alembic.
revision = '20260111_214919'
down_revision = '20250108_000000'
branch_labels = None
depends_on = None


def upgrade():
    # ==================== conversations 表添加 v2.0 字段 ====================

    # UUID 支持
    op.add_column('conversations',
                  sa.Column('uuid', sa.String(length=36), nullable=True, comment='UUID 标识符（分布式友好）'))
    op.create_index('idx_conv_uuid', 'conversations', ['uuid'], unique=True)

    # 对话模式
    op.add_column('conversations', sa.Column('mode', sa.String(length=50), nullable=True, server_default='chat',
                                             comment='对话模式：chat/agent/workflow/completion'))
    op.create_index('idx_conv_mode', 'conversations', ['mode'])

    # 对话来源
    op.add_column('conversations', sa.Column('from_source', sa.String(length=50), nullable=True, server_default='api',
                                             comment='来源：api/console/web'))
    op.add_column('conversations', sa.Column('from_end_user_id', sa.String(length=255), nullable=True,
                                             comment='终端用户标识（如果来源是 API）'))
    op.add_column('conversations',
                  sa.Column('from_account_id', sa.Integer(), nullable=True, comment='账户 ID（如果来源是控制台）'))
    op.create_foreign_key('fk_conversations_from_account_id', 'conversations', 'vadmin_auth_user', ['from_account_id'],
                          ['id'], ondelete='SET NULL')
    op.create_index('idx_conv_app_from_user', 'conversations', ['app_id', 'from_source', 'from_end_user_id'])

    # 模型配置快照
    op.add_column('conversations',
                  sa.Column('app_model_config_id', sa.Integer(), nullable=True, comment='模型配置快照 ID'))
    op.add_column('conversations', sa.Column('model_provider', sa.String(length=255), nullable=True,
                                             comment='模型提供商（如：openai/anthropic）'))
    op.add_column('conversations',
                  sa.Column('model_id', sa.String(length=255), nullable=True, comment='模型 ID（如：gpt-4）'))
    op.add_column('conversations', sa.Column('override_model_configs', sa.JSON(), nullable=True,
                                             comment='运行时覆盖的模型配置（JSON格式）'))

    # 对话摘要
    op.add_column('conversations', sa.Column('summary', sa.Text(), nullable=True, comment='AI 生成的对话摘要'))

    # 系统指令
    op.add_column('conversations',
                  sa.Column('system_instruction', sa.Text(), nullable=True, comment='系统指令（system prompt）'))
    op.add_column('conversations',
                  sa.Column('system_instruction_tokens', sa.Integer(), nullable=True, server_default='0',
                            comment='系统指令的 token 数'))

    # 输入参数
    op.add_column('conversations',
                  sa.Column('inputs', sa.JSON(), nullable=True, comment='用户输入参数（JSON格式）'))

    # 对话状态
    op.add_column('conversations', sa.Column('status', sa.String(length=20), nullable=True, server_default='normal',
                                             comment='状态：normal/deleted/archived'))
    op.create_index('idx_conv_status', 'conversations', ['status'])

    # 调用来源
    op.add_column('conversations', sa.Column('invoke_from', sa.String(length=50), nullable=True,
                                             comment='调用来源：web-app/service-api/explore'))

    # 阅读状态
    op.add_column('conversations', sa.Column('read_at', sa.DateTime(), nullable=True, comment='阅读时间'))
    op.add_column('conversations', sa.Column('read_account_id', sa.Integer(), nullable=True, comment='阅读者账户 ID'))
    op.create_foreign_key('fk_conversations_read_account_id', 'conversations', 'vadmin_auth_user', ['read_account_id'],
                          ['id'], ondelete='SET NULL')

    # 对话轮数
    op.add_column('conversations', sa.Column('dialogue_count', sa.Integer(), nullable=True, server_default='0',
                                             comment='对话轮数（一问一答算一轮）'))

    # 是否被标记
    op.add_column('conversations', sa.Column('is_pinned', mysql.TINYINT(1), nullable=True, server_default='0',
                                             comment='是否置顶（0-否 1-是）'))

    # 注意：BaseModel 已经有 is_delete 字段用于软删除，不需要额外的 is_deleted 字段

    # 创建时间索引
    op.create_index('idx_conv_created', 'conversations', ['create_datetime'])

    # 为现有记录生成 UUID 和设置默认值
    # 注意：使用 Python 生成 UUID，因为 MySQL 的 UUID() 函数可能不可用
    connection = op.get_bind()
    result = connection.execute(sa.text("SELECT id FROM conversations WHERE uuid IS NULL"))
    rows = result.fetchall()
    
    for row in rows:
        new_uuid = str(uuid.uuid4())
        # 处理 inputs 字段：如果为 NULL，设置为空 JSON 对象
        connection.execute(
            sa.text("""
                UPDATE conversations 
                SET uuid = :uuid,
                    mode = COALESCE(mode, 'chat'),
                    from_source = COALESCE(from_source, 'api'),
                    status = COALESCE(status, 'normal'),
            dialogue_count = COALESCE(dialogue_count, 0),
            is_pinned = COALESCE(is_pinned, 0),
            system_instruction_tokens = COALESCE(system_instruction_tokens, 0),
                    inputs = CASE 
                        WHEN inputs IS NULL THEN CAST('{}' AS JSON)
                        ELSE inputs
                    END
                WHERE id = :id
            """),
            {"uuid": new_uuid, "id": row[0]}
        )

    # 将字段设置为 NOT NULL（在生成 UUID 后）
    op.alter_column('conversations', 'uuid', nullable=False)
    op.alter_column('conversations', 'mode', nullable=False)
    op.alter_column('conversations', 'from_source', nullable=False)
    op.alter_column('conversations', 'status', nullable=False)
    op.alter_column('conversations', 'dialogue_count', nullable=False)
    op.alter_column('conversations', 'is_pinned', nullable=False)
    op.alter_column('conversations', 'system_instruction_tokens', nullable=False)

    # ==================== messages 表添加 v2.0 字段 ====================

    # UUID 支持
    op.add_column('messages', sa.Column('uuid', sa.String(length=36), nullable=True, comment='UUID 标识符（分布式友好）'))
    op.create_index('idx_msg_uuid', 'messages', ['uuid'], unique=True)
    op.add_column('messages',
                  sa.Column('conversation_uuid', sa.String(length=36), nullable=True, comment='对话 UUID（外键引用）'))
    op.create_index('idx_msg_conv_uuid', 'messages', ['conversation_uuid'])

    # 工作流相关
    op.add_column('messages',
                  sa.Column('workflow_run_id', sa.String(length=36), nullable=True, comment='工作流运行 ID'))
    op.create_index('idx_msg_workflow_run', 'messages', ['workflow_run_id'])

    # 消息来源
    op.add_column('messages', sa.Column('from_source', sa.String(length=50), nullable=True, server_default='api',
                                        comment='来源：api/console/web'))
    op.add_column('messages', sa.Column('from_end_user_id', sa.String(length=255), nullable=True,
                                        comment='终端用户标识（如果来源是 API）'))
    op.add_column('messages',
                  sa.Column('from_account_id', sa.Integer(), nullable=True, comment='账户 ID（如果来源是控制台）'))
    op.create_foreign_key('fk_messages_from_account_id', 'messages', 'vadmin_auth_user', ['from_account_id'], ['id'],
                          ondelete='SET NULL')
    op.create_index('idx_msg_end_user', 'messages', ['from_source', 'from_end_user_id'])
    op.create_index('idx_msg_account', 'messages', ['from_source', 'from_account_id'])

    # 消息角色和内容（content已存在，但需要确保有默认值）
    op.alter_column('messages', 'content', server_default='', existing_nullable=False)

    # 模型配置
    op.add_column('messages', sa.Column('model_provider', sa.String(length=255), nullable=True,
                                        comment='模型提供商（如：openai/anthropic）'))
    op.add_column('messages', sa.Column('model_id', sa.String(length=255), nullable=True, comment='模型 ID（如：gpt-4）'))
    op.add_column('messages', sa.Column('override_model_configs', sa.JSON(), nullable=True,
                                        comment='运行时覆盖的模型配置（JSON格式）'))

    # Token 和费用统计（精度提升）
    op.add_column('messages', sa.Column('message_tokens', sa.Numeric(10, 7), nullable=True, server_default='0',
                                        comment='输入 tokens 数量'))
    op.add_column('messages', sa.Column('message_unit_price', sa.Numeric(10, 7), nullable=True, server_default='0',
                                        comment='输入 token 单价'))
    op.add_column('messages', sa.Column('message_price_unit', sa.Numeric(10, 7), nullable=True, server_default='0.001',
                                        comment='输入价格单位（默认每千tokens）'))
    op.add_column('messages', sa.Column('message_price', sa.Numeric(10, 7), nullable=True, server_default='0',
                                        comment='输入总费用'))
    op.add_column('messages', sa.Column('answer_tokens', sa.Numeric(10, 7), nullable=True, server_default='0',
                                        comment='输出 tokens 数量'))
    op.add_column('messages', sa.Column('answer_unit_price', sa.Numeric(10, 7), nullable=True, server_default='0',
                                        comment='输出 token 单价'))
    op.add_column('messages', sa.Column('answer_price_unit', sa.Numeric(10, 7), nullable=True, server_default='0.001',
                                        comment='输出价格单位（默认每千tokens）'))
    op.add_column('messages',
                  sa.Column('answer_price', sa.Numeric(10, 7), nullable=True, server_default='0', comment='输出总费用'))
    op.add_column('messages', sa.Column('total_price', sa.Numeric(10, 7), nullable=True, server_default='0',
                                        comment='总费用（输入+输出）'))
    op.add_column('messages',
                  sa.Column('currency', sa.String(length=10), nullable=True, server_default='USD', comment='货币单位'))

    # 性能指标
    op.add_column('messages', sa.Column('provider_response_latency', sa.Float(), nullable=True, server_default='0',
                                        comment='模型提供商响应延迟（毫秒）'))

    # 元数据（metadata已存在，保持列名不变，只更新注释）
    # 注意：模型中 meta_info 映射到数据库列名 metadata
    op.alter_column('messages', 'metadata', comment='元数据（JSON格式，如：引用、工具调用等）')

    # 反馈系统
    op.add_column('messages', sa.Column('feedback_rating', sa.String(length=20), nullable=True,
                                        comment='反馈评级：like/dislike/null'))
    op.add_column('messages', sa.Column('feedback_content', sa.Text(), nullable=True, comment='反馈内容（用户评论）'))
    op.add_column('messages', sa.Column('feedback_from_user_id', sa.Integer(), nullable=True, comment='反馈者用户 ID'))
    op.create_foreign_key('fk_messages_feedback_from_user_id', 'messages', 'vadmin_auth_user',
                          ['feedback_from_user_id'], ['id'], ondelete='SET NULL')
    op.add_column('messages', sa.Column('feedback_at', sa.DateTime(), nullable=True, comment='反馈时间'))

    # 注释系统
    op.add_column('messages', sa.Column('annotation_id', sa.Integer(), nullable=True, comment='注释 ID（如果被标注）'))
    op.add_column('messages',
                  sa.Column('annotation_hit_history_id', sa.Integer(), nullable=True, comment='注释命中历史 ID'))

    # Agent 相关
    op.add_column('messages', sa.Column('agent_based', mysql.TINYINT(1), nullable=True, server_default='0',
                                        comment='是否基于 Agent（0-否 1-是）'))

    # 消息状态
    op.add_column('messages', sa.Column('status', sa.String(length=20), nullable=True, server_default='normal',
                                        comment='状态：normal/stopped/error'))
    op.create_index('idx_msg_status', 'messages', ['status'])
    op.add_column('messages', sa.Column('error', sa.Text(), nullable=True, comment='错误信息（如果状态为 error）'))

    # 消息树（多版本回答）
    op.add_column('messages', sa.Column('parent_message_id', sa.String(length=36), nullable=True,
                                        comment='父消息 ID（用于消息树和多版本回答）'))
    op.create_index('idx_msg_parent', 'messages', ['parent_message_id'])

    # 为现有记录生成 UUID 和设置默认值
    # 注意：使用 Python 生成 UUID，因为 MySQL 的 UUID() 函数可能不可用
    connection = op.get_bind()
    result = connection.execute(sa.text("""
        SELECT m.id, c.uuid as conv_uuid
        FROM messages m
        INNER JOIN conversations c ON m.conversation_id = c.id
        WHERE m.uuid IS NULL
    """))
    rows = result.fetchall()
    
    for row in rows:
        new_uuid = str(uuid.uuid4())
        connection.execute(
            sa.text("""
                UPDATE messages 
                SET uuid = :uuid,
                    conversation_uuid = :conv_uuid,
                    from_source = COALESCE(from_source, 'api'),
                    status = COALESCE(status, 'normal'),
                    agent_based = COALESCE(agent_based, 0),
                    message_tokens = COALESCE(message_tokens, 0),
                    message_unit_price = COALESCE(message_unit_price, 0),
                    message_price_unit = COALESCE(message_price_unit, 0.001),
                    message_price = COALESCE(message_price, 0),
                    answer_tokens = COALESCE(answer_tokens, 0),
                    answer_unit_price = COALESCE(answer_unit_price, 0),
                    answer_price_unit = COALESCE(answer_price_unit, 0.001),
                    answer_price = COALESCE(answer_price, 0),
                    total_price = COALESCE(total_price, 0),
                    currency = COALESCE(currency, 'USD'),
                    provider_response_latency = COALESCE(provider_response_latency, 0)
                WHERE id = :id
            """),
            {
                "uuid": new_uuid,
                "conv_uuid": row[1],
                "id": row[0]
            }
        )

    # 将字段设置为 NOT NULL（在生成 UUID 后）
    op.alter_column('messages', 'uuid', nullable=False)
    op.alter_column('messages', 'conversation_uuid', nullable=False)
    op.alter_column('messages', 'from_source', nullable=False)
    op.alter_column('messages', 'status', nullable=False)
    op.alter_column('messages', 'agent_based', nullable=False)
    op.alter_column('messages', 'message_tokens', nullable=False)
    op.alter_column('messages', 'message_unit_price', nullable=False)
    op.alter_column('messages', 'message_price_unit', nullable=False)
    op.alter_column('messages', 'message_price', nullable=False)
    op.alter_column('messages', 'answer_tokens', nullable=False)
    op.alter_column('messages', 'answer_unit_price', nullable=False)
    op.alter_column('messages', 'answer_price_unit', nullable=False)
    op.alter_column('messages', 'answer_price', nullable=False)
    op.alter_column('messages', 'total_price', nullable=False)
    op.alter_column('messages', 'currency', nullable=False)
    op.alter_column('messages', 'provider_response_latency', nullable=False)


def downgrade():
    # ==================== messages 表移除 v2.0 字段 ====================

    # 移除消息表的新字段
    op.drop_index('idx_msg_parent', table_name='messages')
    op.drop_index('idx_msg_status', table_name='messages')
    op.drop_index('idx_msg_account', table_name='messages')
    op.drop_index('idx_msg_end_user', table_name='messages')
    op.drop_index('idx_msg_workflow_run', table_name='messages')
    op.drop_index('idx_msg_conv_uuid', table_name='messages')
    op.drop_index('idx_msg_uuid', table_name='messages')

    op.drop_constraint('fk_messages_feedback_from_user_id', 'messages', type_='foreignkey')
    op.drop_constraint('fk_messages_from_account_id', 'messages', type_='foreignkey')

    op.drop_column('messages', 'parent_message_id')
    op.drop_column('messages', 'error')
    op.drop_column('messages', 'status')
    op.drop_column('messages', 'agent_based')
    op.drop_column('messages', 'annotation_hit_history_id')
    op.drop_column('messages', 'annotation_id')
    op.drop_column('messages', 'feedback_at')
    op.drop_column('messages', 'feedback_from_user_id')
    op.drop_column('messages', 'feedback_content')
    op.drop_column('messages', 'feedback_rating')
    # 恢复 metadata 列的注释（列名保持为 metadata，因为模型中 meta_info 映射到 metadata）
    op.alter_column('messages', 'metadata', comment='元数据（JSON格式）')
    op.drop_column('messages', 'provider_response_latency')
    op.drop_column('messages', 'currency')
    op.drop_column('messages', 'total_price')
    op.drop_column('messages', 'answer_price')
    op.drop_column('messages', 'answer_price_unit')
    op.drop_column('messages', 'answer_unit_price')
    op.drop_column('messages', 'answer_tokens')
    op.drop_column('messages', 'message_price')
    op.drop_column('messages', 'message_price_unit')
    op.drop_column('messages', 'message_unit_price')
    op.drop_column('messages', 'message_tokens')
    op.drop_column('messages', 'override_model_configs')
    op.drop_column('messages', 'model_id')
    op.drop_column('messages', 'model_provider')
    op.drop_column('messages', 'from_account_id')
    op.drop_column('messages', 'from_end_user_id')
    op.drop_column('messages', 'from_source')
    op.drop_column('messages', 'workflow_run_id')
    op.drop_column('messages', 'conversation_uuid')
    op.drop_column('messages', 'uuid')

    # ==================== conversations 表移除 v2.0 字段 ====================

    op.drop_index('idx_conv_created', table_name='conversations')
    op.drop_index('idx_conv_status', table_name='conversations')
    op.drop_index('idx_conv_app_from_user', table_name='conversations')
    op.drop_index('idx_conv_mode', table_name='conversations')
    op.drop_index('idx_conv_uuid', table_name='conversations')

    op.drop_constraint('fk_conversations_read_account_id', 'conversations', type_='foreignkey')
    op.drop_constraint('fk_conversations_from_account_id', 'conversations', type_='foreignkey')

    op.drop_column('conversations', 'is_pinned')
    op.drop_column('conversations', 'dialogue_count')
    op.drop_column('conversations', 'read_account_id')
    op.drop_column('conversations', 'read_at')
    op.drop_column('conversations', 'invoke_from')
    op.drop_column('conversations', 'status')
    op.drop_column('conversations', 'inputs')
    op.drop_column('conversations', 'system_instruction_tokens')
    op.drop_column('conversations', 'system_instruction')
    op.drop_column('conversations', 'summary')
    op.drop_column('conversations', 'override_model_configs')
    op.drop_column('conversations', 'model_id')
    op.drop_column('conversations', 'model_provider')
    op.drop_column('conversations', 'app_model_config_id')
    op.drop_column('conversations', 'from_account_id')
    op.drop_column('conversations', 'from_end_user_id')
    op.drop_column('conversations', 'from_source')
    op.drop_column('conversations', 'mode')
    op.drop_column('conversations', 'uuid')