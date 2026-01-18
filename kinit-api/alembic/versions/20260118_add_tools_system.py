"""add tools system

Revision ID: 20260118_tools
Revises: 
Create Date: 2026-01-18

"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import mysql

# revision identifiers, used by Alembic.
revision = '20260118_tools'
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    # 创建工具表
    op.create_table(
        'llm_tools',
        sa.Column('id', sa.Integer(), autoincrement=True, nullable=False, comment='主键ID'),
        sa.Column('name', sa.String(100), nullable=False, unique=True, comment='工具名称（英文标识符）'),
        sa.Column('label', sa.String(255), nullable=False, comment='工具显示名称'),
        sa.Column('description', sa.Text(), nullable=False, comment='工具描述（供LLM理解）'),
        sa.Column('icon', sa.String(500), nullable=True, comment='工具图标URL'),
        sa.Column('type', sa.String(50), nullable=False, server_default='builtin', comment='工具类型：builtin/custom/api'),
        sa.Column('category', sa.String(50), nullable=False, server_default='general', comment='工具分类'),
        sa.Column('parameters', sa.JSON(), nullable=False, comment='工具参数定义（JSON Schema格式）'),
        sa.Column('runtime_config', sa.JSON(), nullable=False, comment='运行时配置'),
        sa.Column('is_builtin', sa.Boolean(), server_default='0', comment='是否内置工具'),
        sa.Column('is_enabled', sa.Boolean(), server_default='1', comment='是否启用'),
        sa.Column('created_by', sa.Integer(), nullable=True, comment='创建人ID'),
        sa.Column('create_datetime', sa.DateTime(), server_default=sa.text('CURRENT_TIMESTAMP'), comment='创建时间'),
        sa.Column('update_datetime', sa.DateTime(), server_default=sa.text('CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP'), comment='更新时间'),
        sa.Column('delete_datetime', sa.DateTime(), nullable=True, comment='删除时间'),
        sa.Column('is_delete', sa.Boolean(), server_default='0', comment='是否删除'),
        sa.PrimaryKeyConstraint('id'),
        sa.ForeignKeyConstraint(['created_by'], ['vadmin_auth_user.id'], ondelete='SET NULL'),
        mysql_charset='utf8mb4',
        mysql_collate='utf8mb4_general_ci',
        comment='LLM工具定义表'
    )
    
    # 创建索引
    op.create_index('idx_llm_tools_type', 'llm_tools', ['type'])
    op.create_index('idx_llm_tools_category', 'llm_tools', ['category'])
    op.create_index('idx_llm_tools_is_builtin', 'llm_tools', ['is_builtin'])
    op.create_index('idx_llm_tools_is_enabled', 'llm_tools', ['is_enabled'])
    
    # 创建应用-工具关联表
    op.create_table(
        'llm_app_tools',
        sa.Column('id', sa.Integer(), autoincrement=True, nullable=False, comment='主键ID'),
        sa.Column('app_id', sa.Integer(), nullable=False, comment='应用ID'),
        sa.Column('tool_id', sa.Integer(), nullable=False, comment='工具ID'),
        sa.Column('config_override', sa.JSON(), nullable=False, comment='工具配置覆盖'),
        sa.Column('is_enabled', sa.Boolean(), server_default='1', comment='是否启用'),
        sa.Column('priority', sa.Integer(), server_default='0', comment='优先级'),
        sa.Column('create_datetime', sa.DateTime(), server_default=sa.text('CURRENT_TIMESTAMP'), comment='创建时间'),
        sa.Column('update_datetime', sa.DateTime(), server_default=sa.text('CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP'), comment='更新时间'),
        sa.Column('delete_datetime', sa.DateTime(), nullable=True, comment='删除时间'),
        sa.Column('is_delete', sa.Boolean(), server_default='0', comment='是否删除'),
        sa.PrimaryKeyConstraint('id'),
        sa.ForeignKeyConstraint(['app_id'], ['llm_apps.id'], ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['tool_id'], ['llm_tools.id'], ondelete='CASCADE'),
        mysql_charset='utf8mb4',
        mysql_collate='utf8mb4_general_ci',
        comment='LLM应用工具关联表'
    )
    
    # 创建索引
    op.create_index('idx_app_tools_app_id', 'llm_app_tools', ['app_id'])
    op.create_index('idx_app_tools_tool_id', 'llm_app_tools', ['tool_id'])
    
    # 扩展 message_agent_thoughts 表
    op.add_column('message_agent_thoughts', sa.Column('agent_type', sa.String(50), server_default='react', comment='Agent类型'))
    op.add_column('message_agent_thoughts', sa.Column('step_type', sa.String(50), nullable=True, comment='步骤类型'))
    op.add_column('message_agent_thoughts', sa.Column('parent_thought_id', sa.String(36), nullable=True, comment='父思考ID'))
    op.add_column('message_agent_thoughts', sa.Column('iteration', sa.Integer(), server_default='1', comment='迭代次数'))
    
    # 创建索引
    op.create_index('idx_agent_type', 'message_agent_thoughts', ['agent_type'])
    op.create_index('idx_step_type', 'message_agent_thoughts', ['step_type'])


def downgrade() -> None:
    # 删除 message_agent_thoughts 的新列和索引
    op.drop_index('idx_step_type', 'message_agent_thoughts')
    op.drop_index('idx_agent_type', 'message_agent_thoughts')
    op.drop_column('message_agent_thoughts', 'iteration')
    op.drop_column('message_agent_thoughts', 'parent_thought_id')
    op.drop_column('message_agent_thoughts', 'step_type')
    op.drop_column('message_agent_thoughts', 'agent_type')
    
    # 删除应用-工具关联表
    op.drop_index('idx_app_tools_tool_id', 'llm_app_tools')
    op.drop_index('idx_app_tools_app_id', 'llm_app_tools')
    op.drop_table('llm_app_tools')
    
    # 删除工具表
    op.drop_index('idx_llm_tools_is_enabled', 'llm_tools')
    op.drop_index('idx_llm_tools_is_builtin', 'llm_tools')
    op.drop_index('idx_llm_tools_category', 'llm_tools')
    op.drop_index('idx_llm_tools_type', 'llm_tools')
    op.drop_table('llm_tools')

