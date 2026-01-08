"""add llm and rag tables for phase 0

Revision ID: 20260107_000622
Revises: 
Create Date: 2025-01-07 00:06:22

"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import mysql

# revision identifiers, used by Alembic.
revision = '20260107_000622'
down_revision = '0c738c531dfa'
branch_labels = None
depends_on = None


def upgrade():
    # 创建 llm_providers 表
    op.create_table(
        'llm_providers',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('create_datetime', sa.DateTime(), server_default=sa.text('CURRENT_TIMESTAMP'), nullable=True, comment='创建时间'),
        sa.Column('update_datetime', sa.DateTime(), server_default=sa.text('CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP'), nullable=True, comment='更新时间'),
        sa.Column('delete_datetime', sa.DateTime(), nullable=True, comment='删除时间'),
        sa.Column('is_delete', sa.Boolean(), nullable=True, server_default='0', comment='是否软删除'),
        sa.Column('name', sa.String(length=255), nullable=False, comment='提供商名称'),
        sa.Column('type', sa.String(length=50), nullable=False, comment='提供商类型：openai/anthropic/custom'),
        sa.Column('icon', sa.String(length=255), nullable=True, comment='图标URL'),
        sa.Column('description', sa.Text(), nullable=True, comment='描述'),
        sa.Column('config_encrypted', sa.Text(), nullable=False, comment='加密配置（JSON格式）'),
        sa.Column('is_valid', sa.Boolean(), nullable=True, server_default='0', comment='是否有效'),
        sa.Column('created_by', sa.Integer(), nullable=False, comment='创建人ID'),
        sa.ForeignKeyConstraint(['created_by'], ['vadmin_auth_user.id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id'),
        sa.Index('idx_llm_providers_type', 'type'),
        sa.Index('idx_llm_providers_created_by', 'created_by'),
        comment='模型提供商表'
    )
    
    # 创建 llm_models 表
    op.create_table(
        'llm_models',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('create_datetime', sa.DateTime(), server_default=sa.text('CURRENT_TIMESTAMP'), nullable=True, comment='创建时间'),
        sa.Column('update_datetime', sa.DateTime(), server_default=sa.text('CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP'), nullable=True, comment='更新时间'),
        sa.Column('delete_datetime', sa.DateTime(), nullable=True, comment='删除时间'),
        sa.Column('is_delete', sa.Boolean(), nullable=True, server_default='0', comment='是否软删除'),
        sa.Column('provider_id', sa.Integer(), nullable=False, comment='提供商ID'),
        sa.Column('model_id', sa.String(length=255), nullable=False, comment='模型ID，如：gpt-4, claude-3-sonnet'),
        sa.Column('model_name', sa.String(length=255), nullable=False, comment='模型显示名称'),
        sa.Column('model_type', sa.String(length=50), nullable=False, comment='模型类型：text/embedding/image'),
        sa.Column('capabilities', sa.JSON(), nullable=True, comment='能力配置（JSON格式）'),
        sa.Column('config', sa.JSON(), nullable=True, comment='模型特定配置（JSON格式）'),
        sa.Column('is_enabled', sa.Boolean(), nullable=True, server_default='1', comment='是否启用'),
        sa.ForeignKeyConstraint(['provider_id'], ['llm_providers.id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id'),
        sa.Index('idx_llm_models_provider_id', 'provider_id'),
        sa.Index('idx_llm_models_type', 'model_type'),
        comment='模型列表表'
    )
    
    # 创建 llm_apps 表
    op.create_table(
        'llm_apps',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('create_datetime', sa.DateTime(), server_default=sa.text('CURRENT_TIMESTAMP'), nullable=True, comment='创建时间'),
        sa.Column('update_datetime', sa.DateTime(), server_default=sa.text('CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP'), nullable=True, comment='更新时间'),
        sa.Column('delete_datetime', sa.DateTime(), nullable=True, comment='删除时间'),
        sa.Column('is_delete', sa.Boolean(), nullable=True, server_default='0', comment='是否软删除'),
        sa.Column('name', sa.String(length=255), nullable=False, comment='应用名称'),
        sa.Column('description', sa.Text(), nullable=True, comment='应用描述'),
        sa.Column('icon', sa.String(length=500), nullable=True, comment='图标URL'),
        sa.Column('mode', sa.String(length=50), nullable=False, comment='应用模式：chat/completion/agent/workflow'),
        sa.Column('config', sa.JSON(), nullable=False, comment='应用配置（JSON格式）'),
        sa.Column('status', sa.String(length=20), nullable=True, server_default='draft', comment='应用状态：draft/published/archived'),
        sa.Column('is_public', sa.Boolean(), nullable=True, server_default='0', comment='是否公开'),
        sa.Column('created_by', sa.Integer(), nullable=False, comment='创建人ID'),
        sa.ForeignKeyConstraint(['created_by'], ['vadmin_auth_user.id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id'),
        sa.Index('idx_llm_apps_mode', 'mode'),
        sa.Index('idx_llm_apps_status', 'status'),
        sa.Index('idx_llm_apps_created_by', 'created_by'),
        comment='LLM应用主表'
    )
    
    # 创建 prompt_templates 表
    op.create_table(
        'prompt_templates',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('create_datetime', sa.DateTime(), server_default=sa.text('CURRENT_TIMESTAMP'), nullable=True, comment='创建时间'),
        sa.Column('update_datetime', sa.DateTime(), server_default=sa.text('CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP'), nullable=True, comment='更新时间'),
        sa.Column('delete_datetime', sa.DateTime(), nullable=True, comment='删除时间'),
        sa.Column('is_delete', sa.Boolean(), nullable=True, server_default='0', comment='是否软删除'),
        sa.Column('app_id', sa.Integer(), nullable=False, comment='应用ID'),
        sa.Column('name', sa.String(length=255), nullable=False, comment='模板名称'),
        sa.Column('content', sa.Text(), nullable=False, comment='Prompt内容'),
        sa.Column('variables', sa.JSON(), nullable=True, comment='变量列表（JSON格式）'),
        sa.Column('is_system', sa.Boolean(), nullable=True, server_default='0', comment='是否系统提示词'),
        sa.ForeignKeyConstraint(['app_id'], ['llm_apps.id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id'),
        sa.Index('idx_prompt_templates_app_id', 'app_id'),
        comment='提示词模板表'
    )
    
    # 创建 datasets 表
    op.create_table(
        'datasets',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('create_datetime', sa.DateTime(), server_default=sa.text('CURRENT_TIMESTAMP'), nullable=True, comment='创建时间'),
        sa.Column('update_datetime', sa.DateTime(), server_default=sa.text('CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP'), nullable=True, comment='更新时间'),
        sa.Column('delete_datetime', sa.DateTime(), nullable=True, comment='删除时间'),
        sa.Column('is_delete', sa.Boolean(), nullable=True, server_default='0', comment='是否软删除'),
        sa.Column('name', sa.String(length=255), nullable=False, comment='知识库名称'),
        sa.Column('description', sa.Text(), nullable=True, comment='知识库描述'),
        sa.Column('indexing_technique', sa.String(length=50), nullable=True, comment='索引技术：high_quality/economy'),
        sa.Column('embedding_model', sa.String(length=255), nullable=True, comment='嵌入模型'),
        sa.Column('embedding_model_provider', sa.String(length=255), nullable=True, comment='嵌入模型提供商'),
        sa.Column('permission', sa.String(length=50), nullable=True, server_default='only_me', comment='权限：only_me/all_team/partial'),
        sa.Column('data_source_type', sa.String(length=50), nullable=True, comment='数据源类型：manual/website/api'),
        sa.Column('document_count', sa.Integer(), nullable=True, server_default='0', comment='文档数量'),
        sa.Column('word_count', sa.Integer(), nullable=True, server_default='0', comment='总字数'),
        sa.Column('created_by', sa.Integer(), nullable=False, comment='创建人ID'),
        sa.ForeignKeyConstraint(['created_by'], ['vadmin_auth_user.id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id'),
        sa.Index('idx_datasets_created_by', 'created_by'),
        comment='知识库表'
    )
    
    # 创建 dataset_documents 表
    op.create_table(
        'dataset_documents',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('create_datetime', sa.DateTime(), server_default=sa.text('CURRENT_TIMESTAMP'), nullable=True, comment='创建时间'),
        sa.Column('update_datetime', sa.DateTime(), server_default=sa.text('CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP'), nullable=True, comment='更新时间'),
        sa.Column('delete_datetime', sa.DateTime(), nullable=True, comment='删除时间'),
        sa.Column('is_delete', sa.Boolean(), nullable=True, server_default='0', comment='是否软删除'),
        sa.Column('dataset_id', sa.Integer(), nullable=False, comment='知识库ID'),
        sa.Column('name', sa.String(length=255), nullable=False, comment='文档名称'),
        sa.Column('file_name', sa.String(length=500), nullable=True, comment='文件名'),
        sa.Column('file_type', sa.String(length=50), nullable=True, comment='文件类型：pdf/docx/md/txt'),
        sa.Column('file_size', sa.Integer(), nullable=True, comment='文件大小（字节）'),
        sa.Column('file_url', sa.String(length=1000), nullable=True, comment='文件URL（MinIO/OSS/本地）'),
        sa.Column('storage_type', sa.String(length=20), nullable=True, comment='存储类型：local/oss/minio'),
        sa.Column('data_source_info', sa.JSON(), nullable=True, comment='数据源信息（JSON格式）'),
        sa.Column('indexing_status', sa.String(length=20), nullable=True, server_default='waiting', comment='索引状态：waiting/indexing/indexed/error'),
        sa.Column('error', sa.Text(), nullable=True, comment='错误信息'),
        sa.Column('word_count', sa.Integer(), nullable=True, server_default='0', comment='字数'),
        sa.Column('chunk_count', sa.Integer(), nullable=True, server_default='0', comment='分段数量'),
        sa.Column('created_by', sa.Integer(), nullable=False, comment='创建人ID'),
        sa.ForeignKeyConstraint(['dataset_id'], ['datasets.id'], ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['created_by'], ['vadmin_auth_user.id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id'),
        sa.Index('idx_dataset_documents_dataset_id', 'dataset_id'),
        sa.Index('idx_dataset_documents_status', 'indexing_status'),
        sa.Index('idx_dataset_documents_created_at', 'create_datetime'),
        comment='文档表'
    )
    
    # 创建 document_chunks 表
    op.create_table(
        'document_chunks',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('create_datetime', sa.DateTime(), server_default=sa.text('CURRENT_TIMESTAMP'), nullable=True, comment='创建时间'),
        sa.Column('update_datetime', sa.DateTime(), server_default=sa.text('CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP'), nullable=True, comment='更新时间'),
        sa.Column('delete_datetime', sa.DateTime(), nullable=True, comment='删除时间'),
        sa.Column('is_delete', sa.Boolean(), nullable=True, server_default='0', comment='是否软删除'),
        sa.Column('document_id', sa.Integer(), nullable=False, comment='文档ID'),
        sa.Column('dataset_id', sa.Integer(), nullable=False, comment='知识库ID'),
        sa.Column('content', sa.Text(), nullable=False, comment='分段内容'),
        sa.Column('word_count', sa.Integer(), nullable=True, server_default='0', comment='字数'),
        sa.Column('position', sa.Integer(), nullable=True, comment='分段位置'),
        sa.Column('metadata', sa.JSON(), nullable=True, comment='元数据（JSON格式）'),
        sa.Column('vector_id', sa.String(length=255), nullable=True, comment='Qdrant中的向量ID（字符串类型）'),
        sa.ForeignKeyConstraint(['document_id'], ['dataset_documents.id'], ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['dataset_id'], ['datasets.id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id'),
        sa.Index('idx_document_chunks_document_id', 'document_id'),
        sa.Index('idx_document_chunks_dataset_id', 'dataset_id'),
        sa.Index('idx_document_chunks_position', 'position'),
        comment='文档分段表'
    )


def downgrade():
    # 删除表的顺序与创建相反
    op.drop_table('document_chunks')
    op.drop_table('dataset_documents')
    op.drop_table('datasets')
    op.drop_table('prompt_templates')
    op.drop_table('llm_apps')
    op.drop_table('llm_models')
    op.drop_table('llm_providers')

