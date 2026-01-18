"""RAG增强功能迁移

Revision ID: 20260114_rag_enhancement
Revises: 
Create Date: 2026-01-14 12:00:00.000000

"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import mysql

# revision identifiers, used by Alembic.
revision = '20260114_rag_enhancement'
down_revision = None  # 请根据实际情况修改
branch_labels = None
depends_on = None


def upgrade():
    """添加RAG增强字段"""
    
    # 1. 扩展datasets表
    op.add_column('datasets', sa.Column('embedding_config', sa.JSON(), nullable=True, comment='Embedding配置（提供商、模型、API密钥等）'))
    op.add_column('datasets', sa.Column('chunk_config', sa.JSON(), nullable=True, comment='分块配置（策略、大小、重叠等）'))
    op.add_column('datasets', sa.Column('retrieval_config', sa.JSON(), nullable=True, comment='检索配置（检索策略、重排序、混合搜索等）'))
    
    # 2. 扩展document_chunks表
    op.add_column('document_chunks', sa.Column('parent_chunk_id', sa.Integer(), nullable=True, comment='父分块ID（用于Parent-Child策略）'))
    op.add_column('document_chunks', sa.Column('chunk_hash', sa.String(64), nullable=True, comment='分块内容哈希（用于去重）'))
    op.add_column('document_chunks', sa.Column('chunk_strategy', sa.String(50), nullable=True, comment='分块策略（recursive/semantic/markdown等）'))
    op.add_column('document_chunks', sa.Column('quality_score', sa.Float(), nullable=True, comment='分块质量分数'))
    
    # 添加外键约束
    op.create_foreign_key(
        'fk_document_chunks_parent_chunk_id',
        'document_chunks', 'document_chunks',
        ['parent_chunk_id'], ['id'],
        ondelete='SET NULL'
    )
    
    # 添加索引
    op.create_index('idx_document_chunks_hash', 'document_chunks', ['chunk_hash'])
    op.create_index('idx_document_chunks_parent', 'document_chunks', ['parent_chunk_id'])
    
    # 3. 创建分块配置模板表
    op.create_table(
        'chunk_config_templates',
        sa.Column('id', sa.Integer(), autoincrement=True, nullable=False),
        sa.Column('name', sa.String(100), nullable=False, comment='模板名称'),
        sa.Column('description', sa.Text(), nullable=True, comment='模板描述'),
        sa.Column('config', sa.JSON(), nullable=False, comment='配置内容'),
        sa.Column('category', sa.String(50), nullable=True, comment='分类（通用/专业/高级等）'),
        sa.Column('is_builtin', sa.Boolean(), default=False, comment='是否内置模板'),
        sa.Column('created_by', sa.Integer(), nullable=True, comment='创建人ID'),
        sa.Column('create_datetime', sa.DateTime(), nullable=True),
        sa.Column('update_datetime', sa.DateTime(), nullable=True),
        sa.Column('delete_datetime', sa.DateTime(), nullable=True),
        sa.PrimaryKeyConstraint('id'),
        comment='分块配置模板表'
    )
    op.create_index('idx_chunk_templates_category', 'chunk_config_templates', ['category'])
    
    # 4. 创建分块质量报告表
    op.create_table(
        'chunk_quality_reports',
        sa.Column('id', sa.Integer(), autoincrement=True, nullable=False),
        sa.Column('dataset_id', sa.Integer(), nullable=False, comment='知识库ID'),
        sa.Column('document_id', sa.Integer(), nullable=True, comment='文档ID（可选）'),
        sa.Column('total_chunks', sa.Integer(), default=0, comment='总分块数'),
        sa.Column('avg_quality_score', sa.Float(), nullable=True, comment='平均质量分数'),
        sa.Column('low_quality_count', sa.Integer(), default=0, comment='低质量分块数'),
        sa.Column('duplicate_count', sa.Integer(), default=0, comment='重复分块数'),
        sa.Column('report_data', sa.JSON(), nullable=True, comment='详细报告数据'),
        sa.Column('created_at', sa.DateTime(), nullable=True, comment='创建时间'),
        sa.PrimaryKeyConstraint('id'),
        comment='分块质量报告表'
    )
    op.create_index('idx_quality_reports_dataset', 'chunk_quality_reports', ['dataset_id'])
    op.create_index('idx_quality_reports_document', 'chunk_quality_reports', ['document_id'])


def downgrade():
    """回滚RAG增强字段"""
    
    # 删除新表
    op.drop_table('chunk_quality_reports')
    op.drop_table('chunk_config_templates')
    
    # 删除document_chunks表的字段
    op.drop_constraint('fk_document_chunks_parent_chunk_id', 'document_chunks', type_='foreignkey')
    op.drop_index('idx_document_chunks_hash', 'document_chunks')
    op.drop_index('idx_document_chunks_parent', 'document_chunks')
    op.drop_column('document_chunks', 'quality_score')
    op.drop_column('document_chunks', 'chunk_strategy')
    op.drop_column('document_chunks', 'chunk_hash')
    op.drop_column('document_chunks', 'parent_chunk_id')
    
    # 删除datasets表的字段
    op.drop_column('datasets', 'retrieval_config')
    op.drop_column('datasets', 'chunk_config')
    op.drop_column('datasets', 'embedding_config')








