#!/usr/bin/python
# -*- coding: utf-8 -*-
# @version        : 1.0
# @Create Time    : 2026/01/18
# @File           : scheduler.py
# @IDE            : PyCharm
# @desc           : 工作流定时调度任务

import asyncio
from celery import shared_task
from loguru import logger
from db.session import async_engine
from sqlalchemy.ext.asyncio import AsyncSession


@shared_task(name="workflow.check_scheduled_triggers")
def check_scheduled_triggers():
    """
    检查并执行到期的定时触发器
    
    这个任务应该每分钟执行一次
    """
    loop = asyncio.new_event_loop()
    asyncio.set_event_loop(loop)
    try:
        return loop.run_until_complete(_check_scheduled_triggers_async())
    finally:
        loop.close()


async def _check_scheduled_triggers_async():
    """异步检查定时触发器"""
    from apps.workflow.services.trigger_service import TriggerService
    
    async with AsyncSession(async_engine) as db:
        try:
            trigger_service = TriggerService(db)
            
            # 获取所有到期的触发器
            due_triggers = await trigger_service.get_due_triggers()
            
            if not due_triggers:
                return {"triggered": 0}
            
            logger.info(f"发现 {len(due_triggers)} 个到期的定时触发器")
            
            triggered_count = 0
            for trigger in due_triggers:
                try:
                    run_id = await trigger_service.trigger_by_schedule(trigger.id)
                    if run_id:
                        triggered_count += 1
                        logger.info(f"触发器 {trigger.name} 执行成功: {run_id}")
                    else:
                        logger.warning(f"触发器 {trigger.name} 执行失败")
                except Exception as e:
                    logger.error(f"触发器 {trigger.name} 执行异常: {str(e)}")
            
            return {"triggered": triggered_count, "total": len(due_triggers)}
            
        except Exception as e:
            logger.error(f"检查定时触发器失败: {str(e)}")
            return {"error": str(e)}


@shared_task(name="workflow.execute_workflow_trigger")
def execute_workflow_trigger(trigger_id: int):
    """
    执行指定的工作流触发器
    
    用于异步执行触发器
    """
    loop = asyncio.new_event_loop()
    asyncio.set_event_loop(loop)
    try:
        return loop.run_until_complete(_execute_trigger_async(trigger_id))
    finally:
        loop.close()


async def _execute_trigger_async(trigger_id: int):
    """异步执行触发器"""
    from apps.workflow.services.trigger_service import TriggerService
    
    async with AsyncSession(async_engine) as db:
        try:
            trigger_service = TriggerService(db)
            run_id = await trigger_service.trigger_by_schedule(trigger_id)
            
            if run_id:
                return {"success": True, "run_id": run_id}
            else:
                return {"success": False, "error": "执行失败"}
                
        except Exception as e:
            logger.error(f"执行触发器失败: {str(e)}")
            return {"success": False, "error": str(e)}

