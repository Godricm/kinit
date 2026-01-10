"""add conversations and messages tables

Revision ID: 20260109_000000
Revises: 20260107_000622
Create Date: 2026-01-09 00:00:00

"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import mysql

# revision identifiers, used by Alembic.
revision = '20260109_000000'
down_revision = '20260107_000622'
branch_labels = None
depends_on = None


def upgrade():
    # 创建 conversations 表
    op.create_table(
        'conversations',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('create_datetime', sa.DateTime(), server_default=sa.text('CURRENT_TIMESTAMP'), nullable=True, comment='创建时间'),
        sa.Column('update_datetime', sa.DateTime(), server_default=sa.text('CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP'), nullable=True, comment='更新时间'),
        sa.Column('delete_datetime', sa.DateTime(), nullable=True, comment='删除时间'),
        sa.Column('is_delete', sa.Boolean(), nullable=True, server_default='0', comment='是否软删除'),
        sa.Column('app_id', sa.Integer(), nullable=False, comment='应用ID'),
        sa.Column('user_id', sa.Integer(), nullable=False, comment='用户ID'),
        sa.Column('title', sa.String(length=255), nullable=False, comment='对话标题'),
        sa.Column('last_message_id', sa.Integer(), nullable=True, comment='最后一条消息ID'),
        sa.ForeignKeyConstraint(['app_id'], ['llm_apps.id'], ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['user_id'], ['vadmin_auth_user.id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id'),
        sa.Index('idx_conversations_app_id', 'app_id'),
        sa.Index('idx_conversations_user_id', 'user_id'),
        comment='对话表'
    )
    
    # 创建 messages 表
    op.create_table(
        'messages',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('create_datetime', sa.DateTime(), server_default=sa.text('CURRENT_TIMESTAMP'), nullable=True, comment='创建时间'),
        sa.Column('update_datetime', sa.DateTime(), server_default=sa.text('CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP'), nullable=True, comment='更新时间'),
        sa.Column('delete_datetime', sa.DateTime(), nullable=True, comment='删除时间'),
        sa.Column('is_delete', sa.Boolean(), nullable=True, server_default='0', comment='是否软删除'),
        sa.Column('conversation_id', sa.Integer(), nullable=False, comment='对话ID'),
        sa.Column('role', sa.String(length=20), nullable=False, comment='角色：user/assistant/system'),
        sa.Column('content', sa.Text(), nullable=False, comment='消息内容'),
        sa.Column('metadata', sa.JSON(), nullable=True, comment='元数据（JSON格式）'),
        sa.Column('token_count', sa.Integer(), nullable=True, comment='Token数量'),
        sa.Column('model', sa.String(length=255), nullable=True, comment='使用的模型'),
        sa.ForeignKeyConstraint(['conversation_id'], ['conversations.id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id'),
        sa.Index('idx_messages_conversation_id', 'conversation_id'),
        sa.Index('idx_messages_role', 'role'),
        comment='消息表'
    )


def downgrade():
    # 删除表的顺序与创建相反
    op.drop_table('messages')
    op.drop_table('conversations')





