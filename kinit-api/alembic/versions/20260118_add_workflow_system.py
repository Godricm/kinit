"""add workflow system

Revision ID: 20260118_workflow
Revises: 20260118_add_tools_system
Create Date: 2026-01-18 18:00:00.000000

"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import mysql

# revision identifiers, used by Alembic.
revision = '20260118_workflow'
down_revision = '20260118_add_tools_system'
branch_labels = None
depends_on = None


def upgrade():
    # 创建工作流主表
    op.create_table(
        'wf_workflows',
        sa.Column('id', sa.Integer(), autoincrement=True, nullable=False),
        sa.Column('uuid', sa.String(36), nullable=False, unique=True, index=True, comment='工作流UUID'),
        sa.Column('name', sa.String(255), nullable=False, comment='工作流名称'),
        sa.Column('description', sa.Text(), nullable=True, comment='工作流描述'),
        sa.Column('icon', sa.String(255), nullable=True, comment='图标'),
        sa.Column('status', sa.String(20), nullable=False, server_default='draft', comment='状态'),
        sa.Column('current_version', sa.Integer(), nullable=False, server_default='0', comment='当前发布版本号'),
        sa.Column('draft_graph', sa.JSON(), nullable=True, comment='草稿图结构'),
        sa.Column('environment_vars', sa.JSON(), nullable=True, comment='环境变量'),
        sa.Column('features', sa.JSON(), nullable=True, comment='特性配置'),
        sa.Column('created_by', sa.Integer(), sa.ForeignKey('vadmin_auth_user.id', ondelete='CASCADE'), nullable=False, comment='创建人ID'),
        sa.Column('create_datetime', sa.DateTime(), nullable=True, comment='创建时间'),
        sa.Column('update_datetime', sa.DateTime(), nullable=True, comment='更新时间'),
        sa.Column('delete_datetime', sa.DateTime(), nullable=True, comment='删除时间'),
        sa.Column('is_delete', sa.Boolean(), nullable=False, server_default='0', comment='是否删除'),
        sa.PrimaryKeyConstraint('id'),
        comment='工作流表'
    )
    
    # 创建工作流版本表
    op.create_table(
        'wf_workflow_versions',
        sa.Column('id', sa.Integer(), autoincrement=True, nullable=False),
        sa.Column('workflow_id', sa.Integer(), sa.ForeignKey('wf_workflows.id', ondelete='CASCADE'), nullable=False, index=True, comment='工作流ID'),
        sa.Column('version', sa.Integer(), nullable=False, comment='版本号'),
        sa.Column('graph', sa.JSON(), nullable=False, comment='图结构'),
        sa.Column('environment_vars', sa.JSON(), nullable=True, comment='环境变量'),
        sa.Column('features', sa.JSON(), nullable=True, comment='特性配置'),
        sa.Column('change_message', sa.String(500), nullable=True, comment='版本变更说明'),
        sa.Column('created_by', sa.Integer(), sa.ForeignKey('vadmin_auth_user.id', ondelete='CASCADE'), nullable=False, comment='发布人ID'),
        sa.Column('is_current', sa.Boolean(), nullable=False, server_default='0', comment='是否为当前版本'),
        sa.Column('create_datetime', sa.DateTime(), nullable=True, comment='创建时间'),
        sa.Column('update_datetime', sa.DateTime(), nullable=True, comment='更新时间'),
        sa.Column('delete_datetime', sa.DateTime(), nullable=True, comment='删除时间'),
        sa.Column('is_delete', sa.Boolean(), nullable=False, server_default='0', comment='是否删除'),
        sa.PrimaryKeyConstraint('id'),
        sa.UniqueConstraint('workflow_id', 'version', name='uix_workflow_version'),
        comment='工作流版本表'
    )
    
    # 创建工作流执行记录表
    op.create_table(
        'wf_workflow_runs',
        sa.Column('id', sa.Integer(), autoincrement=True, nullable=False),
        sa.Column('uuid', sa.String(36), nullable=False, unique=True, index=True, comment='执行UUID'),
        sa.Column('workflow_id', sa.Integer(), sa.ForeignKey('wf_workflows.id', ondelete='CASCADE'), nullable=False, index=True, comment='工作流ID'),
        sa.Column('workflow_version', sa.Integer(), nullable=False, comment='执行的工作流版本'),
        sa.Column('status', sa.String(20), nullable=False, server_default='pending', index=True, comment='执行状态'),
        sa.Column('inputs', sa.JSON(), nullable=True, comment='输入参数'),
        sa.Column('outputs', sa.JSON(), nullable=True, comment='输出结果'),
        sa.Column('error', sa.Text(), nullable=True, comment='错误信息'),
        sa.Column('elapsed_time', sa.Float(), nullable=True, comment='执行耗时(秒)'),
        sa.Column('total_tokens', sa.Integer(), nullable=False, server_default='0', comment='总Token消耗'),
        sa.Column('total_steps', sa.Integer(), nullable=False, server_default='0', comment='总执行步骤数'),
        sa.Column('trigger_type', sa.String(20), nullable=False, server_default='manual', comment='触发类型'),
        sa.Column('triggered_by', sa.Integer(), sa.ForeignKey('vadmin_auth_user.id', ondelete='SET NULL'), nullable=True, comment='触发人ID'),
        sa.Column('started_at', sa.DateTime(), nullable=True, comment='开始时间'),
        sa.Column('finished_at', sa.DateTime(), nullable=True, comment='完成时间'),
        sa.Column('graph_snapshot', sa.JSON(), nullable=True, comment='执行时的图快照'),
        sa.Column('create_datetime', sa.DateTime(), nullable=True, comment='创建时间'),
        sa.Column('update_datetime', sa.DateTime(), nullable=True, comment='更新时间'),
        sa.Column('delete_datetime', sa.DateTime(), nullable=True, comment='删除时间'),
        sa.Column('is_delete', sa.Boolean(), nullable=False, server_default='0', comment='是否删除'),
        sa.PrimaryKeyConstraint('id'),
        comment='工作流执行记录表'
    )
    
    # 创建工作流节点执行记录表
    op.create_table(
        'wf_workflow_run_nodes',
        sa.Column('id', sa.Integer(), autoincrement=True, nullable=False),
        sa.Column('run_id', sa.Integer(), sa.ForeignKey('wf_workflow_runs.id', ondelete='CASCADE'), nullable=False, index=True, comment='执行记录ID'),
        sa.Column('node_id', sa.String(100), nullable=False, comment='节点ID'),
        sa.Column('node_type', sa.String(50), nullable=False, comment='节点类型'),
        sa.Column('title', sa.String(255), nullable=False, comment='节点标题'),
        sa.Column('index', sa.Integer(), nullable=False, server_default='0', comment='执行顺序'),
        sa.Column('status', sa.String(20), nullable=False, server_default='pending', comment='执行状态'),
        sa.Column('inputs', sa.JSON(), nullable=True, comment='输入参数'),
        sa.Column('outputs', sa.JSON(), nullable=True, comment='输出结果'),
        sa.Column('process_data', sa.JSON(), nullable=True, comment='处理过程数据'),
        sa.Column('error', sa.Text(), nullable=True, comment='错误信息'),
        sa.Column('elapsed_time', sa.Float(), nullable=True, comment='执行耗时(秒)'),
        sa.Column('execution_metadata', sa.JSON(), nullable=True, comment='执行元数据'),
        sa.Column('started_at', sa.DateTime(), nullable=True, comment='开始时间'),
        sa.Column('finished_at', sa.DateTime(), nullable=True, comment='完成时间'),
        sa.Column('retry_count', sa.Integer(), nullable=False, server_default='0', comment='重试次数'),
        sa.Column('create_datetime', sa.DateTime(), nullable=True, comment='创建时间'),
        sa.Column('update_datetime', sa.DateTime(), nullable=True, comment='更新时间'),
        sa.Column('delete_datetime', sa.DateTime(), nullable=True, comment='删除时间'),
        sa.Column('is_delete', sa.Boolean(), nullable=False, server_default='0', comment='是否删除'),
        sa.PrimaryKeyConstraint('id'),
        comment='工作流节点执行记录表'
    )


def downgrade():
    op.drop_table('wf_workflow_run_nodes')
    op.drop_table('wf_workflow_runs')
    op.drop_table('wf_workflow_versions')
    op.drop_table('wf_workflows')

