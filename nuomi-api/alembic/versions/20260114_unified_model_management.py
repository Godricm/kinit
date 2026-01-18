"""统一模型管理系统

Revision ID: 20260114_unified_model_management
Revises: 20260114_rag_enhancement
Create Date: 2026-01-14 20:00:00.000000

"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import mysql

# revision identifiers, used by Alembic.
revision = '20260114_unified_model_management'
down_revision = '20260114_rag_enhancement'
branch_labels = None
depends_on = None


def upgrade():
    # 扩展 model_type 支持更多类型
    op.execute("""
        ALTER TABLE llm_models 
        MODIFY COLUMN model_type VARCHAR(50) 
        COMMENT '模型类型：text/embedding/rerank/audio/video/image/speech/tts'
    """)
    
    # 添加 category 字段
    op.add_column('llm_models', 
        sa.Column('category', sa.String(50), nullable=True, comment='模型分类：llm/embedding/rerank/audio/video/multimodal')
    )
    
    # 添加 tags 字段
    op.add_column('llm_models',
        sa.Column('tags', sa.JSON, nullable=True, comment='能力标签：["multimodal", "vision", "function-calling", "recommended"]')
    )
    
    # 添加 category 索引
    op.create_index('idx_llm_models_category', 'llm_models', ['category'])
    
    # 更新现有数据的 category
    op.execute("""
        UPDATE llm_models 
        SET category = CASE 
            WHEN model_type = 'text' THEN 'llm'
            WHEN model_type = 'embedding' THEN 'embedding'
            WHEN model_type = 'image' THEN 'multimodal'
            ELSE 'other'
        END
    """)


def downgrade():
    # 删除索引
    op.drop_index('idx_llm_models_category', table_name='llm_models')
    
    # 删除字段
    op.drop_column('llm_models', 'tags')
    op.drop_column('llm_models', 'category')
    
    # 恢复 model_type 注释
    op.execute("""
        ALTER TABLE llm_models 
        MODIFY COLUMN model_type VARCHAR(50) 
        COMMENT '模型类型：text/embedding/image'
    """)








