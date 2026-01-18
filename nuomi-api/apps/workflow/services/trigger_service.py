#!/usr/bin/python
# -*- coding: utf-8 -*-
# @version        : 1.0
# @Create Time    : 2026/01/18
# @File           : trigger_service.py
# @IDE            : PyCharm
# @desc           : 触发器服务

import uuid
import secrets
from typing import Dict, Any, List, Optional
from datetime import datetime, timedelta
from croniter import croniter
from loguru import logger
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, update

from apps.workflow.models.workflow_trigger import WorkflowTrigger, TriggerLog, TriggerType, TriggerStatus
from apps.workflow.engines.graph_engine import GraphEngine
from apps.workflow.crud import WorkflowDal


class TriggerService:
    """
    触发器服务
    
    管理工作流的各种触发方式
    """
    
    def __init__(self, db: AsyncSession):
        self.db = db
    
    # ============ 触发器管理 ============
    
    async def create_trigger(
        self,
        workflow_id: int,
        name: str,
        trigger_type: str,
        config: Dict[str, Any] = None,
        default_inputs: Dict[str, Any] = None,
        created_by: int = None
    ) -> WorkflowTrigger:
        """创建触发器"""
        trigger = WorkflowTrigger(
            workflow_id=workflow_id,
            name=name,
            trigger_type=trigger_type,
            config=config or {},
            default_inputs=default_inputs or {},
            created_by=created_by
        )
        
        # 根据类型设置特定配置
        if trigger_type == TriggerType.SCHEDULE.value:
            cron_expr = config.get("cron_expression") if config else None
            if cron_expr:
                trigger.cron_expression = cron_expr
                trigger.timezone = config.get("timezone", "Asia/Shanghai")
                trigger.next_trigger_at = self._calculate_next_trigger(cron_expr)
        
        elif trigger_type == TriggerType.WEBHOOK.value:
            # 生成唯一的 webhook 路径和密钥
            trigger.webhook_path = f"/webhook/{uuid.uuid4().hex[:16]}"
            trigger.webhook_secret = secrets.token_urlsafe(32)
        
        self.db.add(trigger)
        await self.db.commit()
        await self.db.refresh(trigger)
        
        logger.info(f"创建触发器: {name} (类型: {trigger_type})")
        return trigger
    
    async def update_trigger(
        self,
        trigger_id: int,
        updates: Dict[str, Any]
    ) -> Optional[WorkflowTrigger]:
        """更新触发器"""
        trigger = await self.db.get(WorkflowTrigger, trigger_id)
        if not trigger:
            return None
        
        for key, value in updates.items():
            if hasattr(trigger, key):
                setattr(trigger, key, value)
        
        # 如果更新了 cron 表达式，重新计算下次触发时间
        if "cron_expression" in updates:
            trigger.next_trigger_at = self._calculate_next_trigger(updates["cron_expression"])
        
        await self.db.commit()
        await self.db.refresh(trigger)
        return trigger
    
    async def delete_trigger(self, trigger_id: int) -> bool:
        """删除触发器"""
        trigger = await self.db.get(WorkflowTrigger, trigger_id)
        if not trigger:
            return False
        
        await self.db.delete(trigger)
        await self.db.commit()
        return True
    
    async def get_trigger(self, trigger_id: int) -> Optional[WorkflowTrigger]:
        """获取触发器"""
        return await self.db.get(WorkflowTrigger, trigger_id)
    
    async def get_workflow_triggers(self, workflow_id: int) -> List[WorkflowTrigger]:
        """获取工作流的所有触发器"""
        result = await self.db.execute(
            select(WorkflowTrigger).where(WorkflowTrigger.workflow_id == workflow_id)
        )
        return list(result.scalars().all())
    
    async def pause_trigger(self, trigger_id: int) -> bool:
        """暂停触发器"""
        await self.db.execute(
            update(WorkflowTrigger)
            .where(WorkflowTrigger.id == trigger_id)
            .values(status=TriggerStatus.PAUSED.value)
        )
        await self.db.commit()
        return True
    
    async def resume_trigger(self, trigger_id: int) -> bool:
        """恢复触发器"""
        trigger = await self.db.get(WorkflowTrigger, trigger_id)
        if not trigger:
            return False
        
        trigger.status = TriggerStatus.ACTIVE.value
        
        # 重新计算下次触发时间
        if trigger.cron_expression:
            trigger.next_trigger_at = self._calculate_next_trigger(trigger.cron_expression)
        
        await self.db.commit()
        return True
    
    # ============ 触发执行 ============
    
    async def trigger_by_schedule(self, trigger_id: int) -> Optional[str]:
        """
        定时触发执行
        
        返回工作流运行 ID
        """
        trigger = await self.db.get(WorkflowTrigger, trigger_id)
        if not trigger or trigger.status != TriggerStatus.ACTIVE.value:
            return None
        
        logger.info(f"定时触发执行: {trigger.name}")
        
        return await self._execute_trigger(
            trigger=trigger,
            trigger_source="schedule",
            trigger_data={"scheduled_at": datetime.now().isoformat()}
        )
    
    async def trigger_by_webhook(
        self,
        webhook_path: str,
        webhook_secret: str,
        data: Dict[str, Any]
    ) -> Optional[str]:
        """
        Webhook 触发执行
        
        返回工作流运行 ID
        """
        # 查找触发器
        result = await self.db.execute(
            select(WorkflowTrigger).where(
                WorkflowTrigger.webhook_path == webhook_path,
                WorkflowTrigger.status == TriggerStatus.ACTIVE.value
            )
        )
        trigger = result.scalar_one_or_none()
        
        if not trigger:
            logger.warning(f"Webhook 触发器未找到: {webhook_path}")
            return None
        
        # 验证密钥
        if trigger.webhook_secret != webhook_secret:
            logger.warning(f"Webhook 密钥验证失败: {webhook_path}")
            return None
        
        logger.info(f"Webhook 触发执行: {trigger.name}")
        
        return await self._execute_trigger(
            trigger=trigger,
            trigger_source="webhook",
            trigger_data=data
        )
    
    async def _execute_trigger(
        self,
        trigger: WorkflowTrigger,
        trigger_source: str,
        trigger_data: Dict[str, Any]
    ) -> Optional[str]:
        """执行触发"""
        start_time = datetime.now()
        log_entry = None
        
        try:
            # 创建日志
            log_entry = TriggerLog(
                trigger_id=trigger.id,
                trigger_source=trigger_source,
                trigger_data=trigger_data,
                status="running"
            )
            self.db.add(log_entry)
            
            # 获取工作流
            workflow_dal = WorkflowDal(self.db)
            workflow = await workflow_dal.get_data(trigger.workflow_id)
            
            if not workflow:
                raise ValueError(f"工作流不存在: {trigger.workflow_id}")
            
            # 合并输入
            inputs = {**trigger.default_inputs, **trigger_data.get("inputs", {})}
            
            # 创建执行引擎
            engine = GraphEngine(
                db=self.db,
                workflow_id=workflow.id,
                workflow_version=workflow.current_version or 0,
                graph=workflow.draft_graph or workflow.published_graph or {},
                inputs=inputs,
                environment_vars=workflow.environment_vars or {},
                user_id=trigger.created_by
            )
            
            # 执行工作流（非流式）
            async for event in engine.run():
                # 记录事件但不阻塞
                pass
            
            # 更新统计
            trigger.trigger_count += 1
            trigger.success_count += 1
            trigger.last_triggered_at = start_time
            
            # 更新下次触发时间
            if trigger.cron_expression:
                trigger.next_trigger_at = self._calculate_next_trigger(trigger.cron_expression)
            
            # 更新日志
            elapsed = (datetime.now() - start_time).total_seconds()
            log_entry.status = "succeeded"
            log_entry.elapsed_time = elapsed
            log_entry.workflow_run_id = engine.run_id  # TODO: 这里需要获取实际的 run record id
            
            await self.db.commit()
            
            return engine.run_id
            
        except Exception as e:
            logger.error(f"触发执行失败: {str(e)}")
            
            # 更新统计
            trigger.trigger_count += 1
            trigger.failure_count += 1
            
            # 更新日志
            if log_entry:
                log_entry.status = "failed"
                log_entry.error_message = str(e)
                log_entry.elapsed_time = (datetime.now() - start_time).total_seconds()
            
            await self.db.commit()
            return None
    
    # ============ 辅助方法 ============
    
    def _calculate_next_trigger(self, cron_expression: str) -> Optional[datetime]:
        """计算下次触发时间"""
        try:
            cron = croniter(cron_expression, datetime.now())
            return cron.get_next(datetime)
        except Exception as e:
            logger.error(f"无效的 Cron 表达式: {cron_expression}, 错误: {e}")
            return None
    
    async def get_due_triggers(self) -> List[WorkflowTrigger]:
        """获取所有到期的定时触发器"""
        now = datetime.now()
        result = await self.db.execute(
            select(WorkflowTrigger).where(
                WorkflowTrigger.trigger_type == TriggerType.SCHEDULE.value,
                WorkflowTrigger.status == TriggerStatus.ACTIVE.value,
                WorkflowTrigger.next_trigger_at <= now
            )
        )
        return list(result.scalars().all())

