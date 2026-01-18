#!/usr/bin/python
# -*- coding: utf-8 -*-
# @version        : 1.0
# @Create Time    : 2026/01/18
# @File           : human_executor.py
# @IDE            : PyCharm
# @desc           : 人工介入节点执行器

import uuid
from typing import Dict, Any, List, Optional
from datetime import datetime, timedelta
from loguru import logger
from ..node_executor import BaseNodeExecutor, NodeExecutionResult, NodeExecutorFactory


@NodeExecutorFactory.register("human")
class HumanNodeExecutor(BaseNodeExecutor):
    """
    人工介入节点执行器
    
    暂停工作流执行，等待人工审批或输入
    
    配置示例：
    {
        "action_type": "approval",  // approval/input/review/custom
        "title": "请审批此订单",
        "description": "订单金额超过10000元，需要经理审批",
        "assignees": [1, 2, 3],  // 指派给用户ID列表
        "assignee_roles": ["manager"],  // 或指派给角色
        "form_fields": [  // 自定义表单字段
            {"name": "approved", "type": "boolean", "label": "是否批准", "required": true},
            {"name": "comment", "type": "text", "label": "审批意见"}
        ],
        "timeout_hours": 24,  // 超时时间（小时）
        "timeout_action": "auto_approve",  // 超时操作: auto_approve/auto_reject/escalate
        "notification": {
            "email": true,
            "sms": false,
            "webhook": "https://..."
        }
    }
    """
    
    node_type = "human"
    
    async def execute(self) -> NodeExecutionResult:
        """执行人工介入节点"""
        try:
            action_type = self.node_config.get("action_type", "approval")
            title = self.resolve_variable(self.node_config.get("title", "人工审批"))
            description = self.resolve_variable(self.node_config.get("description", ""))
            assignees = self.node_config.get("assignees", [])
            assignee_roles = self.node_config.get("assignee_roles", [])
            form_fields = self.node_config.get("form_fields", [])
            timeout_hours = self.node_config.get("timeout_hours", 24)
            timeout_action = self.node_config.get("timeout_action", "escalate")
            
            # 生成任务 ID
            task_id = str(uuid.uuid4())
            
            # 计算截止时间
            deadline = datetime.now() + timedelta(hours=timeout_hours)
            
            await self.emit_event("node_running", {
                "message": f"等待人工{self._get_action_label(action_type)}..."
            })
            
            # 创建人工任务记录
            task_data = {
                "task_id": task_id,
                "node_id": self.node_id,
                "action_type": action_type,
                "title": title,
                "description": description,
                "assignees": assignees,
                "assignee_roles": assignee_roles,
                "form_fields": form_fields,
                "deadline": deadline.isoformat(),
                "timeout_action": timeout_action,
                "status": "pending",
                "created_at": datetime.now().isoformat()
            }
            
            # 发送人工任务创建事件
            await self.emit_event("human_task_created", {
                "task_id": task_id,
                "task_data": task_data
            })
            
            # 发送通知（异步）
            await self._send_notifications(task_data)
            
            # 人工节点需要挂起工作流
            # 返回特殊状态，告诉引擎需要等待
            return NodeExecutionResult(
                success=True,
                outputs={
                    "task_id": task_id,
                    "status": "waiting",
                    "action_type": action_type,
                    "deadline": deadline.isoformat()
                },
                metadata={
                    "requires_human_input": True,
                    "task_id": task_id,
                    "action_type": action_type,
                    "assignees": assignees,
                    "deadline": deadline.isoformat()
                }
            )
            
        except Exception as e:
            logger.error(f"人工介入节点执行失败: {str(e)}")
            return NodeExecutionResult(
                success=False,
                outputs={},
                error=str(e)
            )
    
    def _get_action_label(self, action_type: str) -> str:
        """获取操作类型标签"""
        labels = {
            "approval": "审批",
            "input": "输入",
            "review": "审核",
            "custom": "操作"
        }
        return labels.get(action_type, "操作")
    
    async def _send_notifications(self, task_data: Dict[str, Any]):
        """发送通知"""
        notification_config = self.node_config.get("notification", {})
        
        # 这里是简化实现，实际应该调用通知服务
        if notification_config.get("email"):
            logger.info(f"发送邮件通知: {task_data['title']}")
        
        if notification_config.get("sms"):
            logger.info(f"发送短信通知: {task_data['title']}")
        
        webhook_url = notification_config.get("webhook")
        if webhook_url:
            logger.info(f"发送 Webhook 通知: {webhook_url}")


@NodeExecutorFactory.register("wait")
class WaitNodeExecutor(BaseNodeExecutor):
    """
    等待节点执行器
    
    暂停执行指定时间或等待特定事件
    
    配置示例：
    {
        "wait_type": "duration",  // duration/datetime/event
        "duration_seconds": 60,
        "target_datetime": "2024-01-01T12:00:00",
        "event_name": "order_paid",
        "timeout_seconds": 3600
    }
    """
    
    node_type = "wait"
    
    async def execute(self) -> NodeExecutionResult:
        """执行等待节点"""
        import asyncio
        
        try:
            wait_type = self.node_config.get("wait_type", "duration")
            
            await self.emit_event("node_running", {
                "message": f"等待中 ({wait_type})..."
            })
            
            if wait_type == "duration":
                duration_seconds = self.node_config.get("duration_seconds", 60)
                
                # 实际等待（注意：这会阻塞执行）
                # 在生产环境中应该使用定时任务
                await asyncio.sleep(min(duration_seconds, 300))  # 最多等待5分钟
                
                return NodeExecutionResult(
                    success=True,
                    outputs={
                        "waited_seconds": duration_seconds,
                        "completed_at": datetime.now().isoformat()
                    },
                    metadata={"wait_type": "duration"}
                )
            
            elif wait_type == "datetime":
                target_datetime_str = self.node_config.get("target_datetime")
                if target_datetime_str:
                    target_datetime = datetime.fromisoformat(target_datetime_str)
                    now = datetime.now()
                    
                    if target_datetime > now:
                        wait_seconds = (target_datetime - now).total_seconds()
                        # 限制最大等待时间
                        await asyncio.sleep(min(wait_seconds, 300))
                
                return NodeExecutionResult(
                    success=True,
                    outputs={
                        "target_datetime": target_datetime_str,
                        "completed_at": datetime.now().isoformat()
                    },
                    metadata={"wait_type": "datetime"}
                )
            
            elif wait_type == "event":
                event_name = self.node_config.get("event_name")
                timeout_seconds = self.node_config.get("timeout_seconds", 3600)
                
                # 事件等待需要特殊处理，这里返回挂起状态
                return NodeExecutionResult(
                    success=True,
                    outputs={
                        "status": "waiting_for_event",
                        "event_name": event_name,
                        "timeout_seconds": timeout_seconds
                    },
                    metadata={
                        "wait_type": "event",
                        "requires_event": True,
                        "event_name": event_name
                    }
                )
            
            return NodeExecutionResult(
                success=False,
                outputs={},
                error=f"不支持的等待类型: {wait_type}"
            )
            
        except Exception as e:
            logger.error(f"等待节点执行失败: {str(e)}")
            return NodeExecutionResult(
                success=False,
                outputs={},
                error=str(e)
            )


@NodeExecutorFactory.register("subworkflow")
class SubworkflowNodeExecutor(BaseNodeExecutor):
    """
    子工作流节点执行器
    
    调用另一个工作流作为子流程
    
    配置示例：
    {
        "workflow_id": 123,
        "workflow_version": "1.0.0",  // 可选，不指定则使用最新版本
        "input_mapping": {
            "sub_input1": "{{start.input1}}",
            "sub_input2": "{{node1.output}}"
        },
        "output_mapping": {
            "result": "{{sub.output}}"
        },
        "async": false,  // 是否异步执行
        "timeout": 3600
    }
    """
    
    node_type = "subworkflow"
    
    async def execute(self) -> NodeExecutionResult:
        """执行子工作流"""
        try:
            workflow_id = self.node_config.get("workflow_id")
            workflow_version = self.node_config.get("workflow_version")
            input_mapping = self.node_config.get("input_mapping", {})
            output_mapping = self.node_config.get("output_mapping", {})
            is_async = self.node_config.get("async", False)
            timeout = self.node_config.get("timeout", 3600)
            
            if not workflow_id:
                return NodeExecutionResult(
                    success=False,
                    outputs={},
                    error="未指定子工作流 ID"
                )
            
            # 解析输入映射
            sub_inputs = {}
            for key, value in input_mapping.items():
                sub_inputs[key] = self.resolve_variable(value)
            
            await self.emit_event("node_running", {
                "message": f"调用子工作流 {workflow_id}..."
            })
            
            # 获取数据库会话
            db = self.variable_pool.get_system_var("db")
            
            if db:
                from apps.workflow.crud import WorkflowDal
                from apps.workflow.engines.graph_engine import GraphEngine
                
                workflow_dal = WorkflowDal(db)
                workflow = await workflow_dal.get_data(workflow_id)
                
                if not workflow:
                    return NodeExecutionResult(
                        success=False,
                        outputs={},
                        error=f"子工作流不存在: {workflow_id}"
                    )
                
                # 获取图数据
                graph = workflow.draft_graph or workflow.published_graph
                if not graph:
                    return NodeExecutionResult(
                        success=False,
                        outputs={},
                        error="子工作流没有图数据"
                    )
                
                # 创建子工作流执行引擎
                sub_engine = GraphEngine(
                    db=db,
                    workflow_id=workflow_id,
                    workflow_version=workflow.current_version or 0,
                    graph=graph,
                    inputs=sub_inputs,
                    environment_vars=workflow.environment_vars or {},
                    user_id=self.variable_pool.get_system_var("user_id")
                )
                
                # 执行子工作流
                sub_outputs = {}
                async for event in sub_engine.run():
                    # 转发事件
                    await self.emit_event("subworkflow_event", {
                        "workflow_id": workflow_id,
                        "event": event.dict()
                    })
                    
                    # 收集输出
                    if event.event.value == "workflow_finished":
                        sub_outputs = event.data.get("outputs", {})
                
                # 应用输出映射
                mapped_outputs = {}
                for key, value in output_mapping.items():
                    # 从子工作流输出中获取值
                    if "{{sub." in value:
                        output_key = value.replace("{{sub.", "").replace("}}", "")
                        mapped_outputs[key] = sub_outputs.get(output_key)
                    else:
                        mapped_outputs[key] = sub_outputs.get(key)
                
                return NodeExecutionResult(
                    success=True,
                    outputs={
                        "sub_run_id": sub_engine.run_id,
                        **mapped_outputs
                    },
                    metadata={
                        "workflow_id": workflow_id,
                        "sub_run_id": sub_engine.run_id
                    }
                )
            
            # 如果没有数据库会话，返回模拟结果
            return NodeExecutionResult(
                success=True,
                outputs={
                    "status": "simulated",
                    "workflow_id": workflow_id
                },
                metadata={"simulated": True}
            )
            
        except Exception as e:
            logger.error(f"子工作流执行失败: {str(e)}")
            return NodeExecutionResult(
                success=False,
                outputs={},
                error=str(e)
            )

