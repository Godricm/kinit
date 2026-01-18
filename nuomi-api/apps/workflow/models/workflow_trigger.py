#!/usr/bin/python
# -*- coding: utf-8 -*-
# @version        : 1.0
# @Create Time    : 2026/01/18
# @File           : workflow_trigger.py
# @IDE            : PyCharm
# @desc           : 工作流触发器模型

from sqlalchemy import String, Text, Boolean, Integer, ForeignKey, JSON, DateTime
from sqlalchemy.orm import Mapped, mapped_column, relationship
from db.db_base import BaseModel
from typing import Optional, Dict, Any
from datetime import datetime
from enum import Enum


class TriggerType(str, Enum):
    """触发器类型"""
    SCHEDULE = "schedule"    # 定时触发
    WEBHOOK = "webhook"      # Webhook 触发
    EVENT = "event"          # 事件触发
    MANUAL = "manual"        # 手动触发


class TriggerStatus(str, Enum):
    """触发器状态"""
    ACTIVE = "active"
    PAUSED = "paused"
    DISABLED = "disabled"


class WorkflowTrigger(BaseModel):
    """
    工作流触发器模型
    
    支持多种触发方式：
    - 定时触发（Cron 表达式）
    - Webhook 触发
    - 事件触发
    """
    __tablename__ = "wf_workflow_triggers"
    __table_args__ = ({'comment': '工作流触发器表'})
    
    # 关联工作流
    workflow_id: Mapped[int] = mapped_column(
        Integer, 
        ForeignKey("wf_workflows.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
        comment="工作流ID"
    )
    
    # 触发器信息
    name: Mapped[str] = mapped_column(String(255), nullable=False, comment="触发器名称")
    description: Mapped[Optional[str]] = mapped_column(Text, comment="触发器描述")
    trigger_type: Mapped[str] = mapped_column(String(50), nullable=False, comment="触发类型")
    status: Mapped[str] = mapped_column(
        String(20), 
        default=TriggerStatus.ACTIVE.value, 
        comment="状态"
    )
    
    # 触发器配置
    config: Mapped[Dict[str, Any]] = mapped_column(JSON, default=dict, comment="触发器配置")
    
    # 定时触发配置
    cron_expression: Mapped[Optional[str]] = mapped_column(String(100), comment="Cron表达式")
    timezone: Mapped[Optional[str]] = mapped_column(String(50), default="Asia/Shanghai", comment="时区")
    
    # Webhook 触发配置
    webhook_secret: Mapped[Optional[str]] = mapped_column(String(255), comment="Webhook密钥")
    webhook_path: Mapped[Optional[str]] = mapped_column(String(255), unique=True, comment="Webhook路径")
    
    # 默认输入
    default_inputs: Mapped[Dict[str, Any]] = mapped_column(JSON, default=dict, comment="默认输入参数")
    
    # 执行配置
    max_retries: Mapped[int] = mapped_column(Integer, default=3, comment="最大重试次数")
    retry_delay: Mapped[int] = mapped_column(Integer, default=60, comment="重试延迟（秒）")
    timeout: Mapped[int] = mapped_column(Integer, default=3600, comment="超时时间（秒）")
    
    # 统计信息
    last_triggered_at: Mapped[Optional[datetime]] = mapped_column(DateTime, comment="上次触发时间")
    next_trigger_at: Mapped[Optional[datetime]] = mapped_column(DateTime, comment="下次触发时间")
    trigger_count: Mapped[int] = mapped_column(Integer, default=0, comment="触发次数")
    success_count: Mapped[int] = mapped_column(Integer, default=0, comment="成功次数")
    failure_count: Mapped[int] = mapped_column(Integer, default=0, comment="失败次数")
    
    # 创建人
    created_by: Mapped[Optional[int]] = mapped_column(
        Integer,
        ForeignKey("vadmin_auth_user.id", ondelete="SET NULL"),
        comment="创建人ID"
    )


class TriggerLog(BaseModel):
    """
    触发器执行日志
    """
    __tablename__ = "wf_trigger_logs"
    __table_args__ = ({'comment': '触发器执行日志表'})
    
    trigger_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("wf_workflow_triggers.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
        comment="触发器ID"
    )
    
    workflow_run_id: Mapped[Optional[int]] = mapped_column(
        Integer,
        ForeignKey("wf_workflow_runs.id", ondelete="SET NULL"),
        comment="工作流运行ID"
    )
    
    # 触发信息
    triggered_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.now, comment="触发时间")
    trigger_source: Mapped[str] = mapped_column(String(50), comment="触发来源")
    trigger_data: Mapped[Dict[str, Any]] = mapped_column(JSON, default=dict, comment="触发数据")
    
    # 执行结果
    status: Mapped[str] = mapped_column(String(20), comment="执行状态")
    error_message: Mapped[Optional[str]] = mapped_column(Text, comment="错误信息")
    elapsed_time: Mapped[Optional[float]] = mapped_column(comment="执行耗时（秒）")

