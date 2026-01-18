"""移除category字段（与model_type重复）

Revision ID: 20260114_remove_category_field
Revises: 20260114_unified_model_management
Create Date: 2026-01-14 21:00:00.000000

"""
from alembic import op
import sqlalchemy as sa

# revision identifiers, used by Alembic.
revision = '20260114_remove_category_field'
down_revision = '20260114_unified_model_management'
branch_labels = None
depends_on = None


def upgrade():
    # 删除 category 索引
    op.drop_index('idx_llm_models_category', table_name='llm_models')
    
    # 删除 category 字段
    op.drop_column('llm_models', 'category')


def downgrade():
    # 恢复 category 字段
    op.add_column('llm_models', 
        sa.Column('category', sa.String(50), nullable=True, comment='模型分类：llm/embedding/rerank/audio/video/multimodal')
    )
    
    # 恢复 category 索引
    op.create_index('idx_llm_models_category', 'llm_models', ['category'])
    
    # 恢复数据（从model_type推导）
    op.execute("""
        UPDATE llm_models 
        SET category = CASE 
            WHEN model_type = 'text' THEN 'llm'
            WHEN model_type = 'embedding' THEN 'embedding'
            WHEN model_type = 'rerank' THEN 'rerank'
            WHEN model_type IN ('audio', 'speech', 'tts') THEN 'audio'
            WHEN model_type = 'video' THEN 'video'
            WHEN model_type = 'image' THEN 'multimodal'
            ELSE 'other'
        END
    """)








