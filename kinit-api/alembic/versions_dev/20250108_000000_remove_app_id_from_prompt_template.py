"""remove app_id from prompt_template - make it independent

Revision ID: 20250108_000000
Revises: 20260109_000000
Create Date: 2025-01-08 00:00:00.000000

"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import mysql

# revision identifiers, used by Alembic.
revision = '20250108_000000'
down_revision = '20260109_000000'
branch_labels = None
depends_on = None


def upgrade():
    # 如果存在中间表，先删除中间表
    try:
        op.drop_table('app_prompt_templates')
    except Exception:
        pass  # 如果表不存在，忽略错误
    
    # 删除外键约束
    try:
        op.drop_constraint('prompt_templates_ibfk_1', 'prompt_templates', type_='foreignkey')
    except Exception:
        pass  # 如果约束不存在，忽略错误
    
    # 删除索引
    try:
        op.drop_index('idx_prompt_templates_app_id', table_name='prompt_templates')
    except Exception:
        pass  # 如果索引不存在，忽略错误
    
    # 删除 app_id 列
    op.drop_column('prompt_templates', 'app_id')


def downgrade():
    # 重新添加 app_id 列
    op.add_column('prompt_templates', 
        sa.Column('app_id', sa.Integer(), nullable=True, comment='应用ID')
    )
    
    # 如果有数据，需要手动设置 app_id（这里设置为 NULL，因为无法自动恢复）
    # 实际使用中，应该从备份中恢复数据
    
    # 重新创建索引
    op.create_index('idx_prompt_templates_app_id', 'prompt_templates', ['app_id'])
    
    # 重新创建外键约束
    op.create_foreign_key(
        'prompt_templates_ibfk_1',
        'prompt_templates', 'llm_apps',
        ['app_id'], ['id'],
        ondelete='CASCADE'
    )

