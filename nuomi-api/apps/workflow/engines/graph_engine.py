#!/usr/bin/python
# -*- coding: utf-8 -*-
# @version        : 1.0
# @Create Time    : 2026/01/18
# @File           : graph_engine.py
# @IDE            : PyCharm
# @desc           : 图执行引擎

import uuid
import asyncio
from typing import Dict, Any, List, Optional, Set, AsyncIterator
from datetime import datetime
from collections import defaultdict
from loguru import logger
from sqlalchemy.ext.asyncio import AsyncSession

from .variable_pool import VariablePool
from .events import EventEmitter, EventType, WorkflowEvent
from .node_executor import NodeExecutorFactory, NodeExecutionResult
from .debugger import WorkflowDebugger, DebugMode, DebugCommand, StopDebugException

# 导入所有执行器以触发注册
from .executors import *


class GraphEngine:
    """
    图执行引擎
    
    负责解析工作流图结构并按正确顺序执行节点
    """
    
    def __init__(
        self,
        db: AsyncSession,
        workflow_id: int,
        workflow_version: int,
        graph: Dict[str, Any],
        inputs: Dict[str, Any] = None,
        environment_vars: Dict[str, Any] = None,
        user_id: int = None
    ):
        self.db = db
        self.workflow_id = workflow_id
        self.workflow_version = workflow_version
        self.graph = graph
        self.inputs = inputs or {}
        self.environment_vars = environment_vars or {}
        self.user_id = user_id
        
        # 生成运行 ID
        self.run_id = str(uuid.uuid4())
        
        # 解析图结构
        self.nodes: Dict[str, Dict[str, Any]] = {}
        self.edges: List[Dict[str, Any]] = []
        self._parse_graph()
        
        # 构建依赖关系
        self.dependencies: Dict[str, Set[str]] = defaultdict(set)
        self.dependents: Dict[str, Set[str]] = defaultdict(set)
        self._build_dependencies()
        
        # 执行状态
        self.completed_nodes: Set[str] = set()
        self.failed_nodes: Set[str] = set()
        self.node_results: Dict[str, NodeExecutionResult] = {}
        
        # 变量池
        self.variable_pool = VariablePool(
            workflow_inputs=self.inputs,
            environment_vars=self.environment_vars,
            system_vars={
                "workflow_id": workflow_id,
                "run_id": self.run_id,
                "user_id": user_id,
                "db": db
            }
        )
        
        # 事件发射器
        self.event_emitter = EventEmitter(self.run_id)
        
        # 调试器
        self.debugger: Optional[WorkflowDebugger] = None
        
        # 统计信息
        self.total_tokens = 0
        self.total_steps = 0
        self.start_time: Optional[datetime] = None
        self.end_time: Optional[datetime] = None
    
    def enable_debug(self, mode: DebugMode = DebugMode.DEBUG, breakpoints: List[str] = None):
        """
        启用调试模式
        
        Args:
            mode: 调试模式
            breakpoints: 初始断点列表
        """
        self.debugger = WorkflowDebugger(self.run_id)
        self.debugger.set_mode(mode)
        
        if breakpoints:
            for node_id in breakpoints:
                self.debugger.add_breakpoint(node_id)
        
        logger.info(f"工作流调试模式已启用: {mode.value}")
    
    async def send_debug_command(self, command: DebugCommand, params: Dict = None):
        """发送调试命令"""
        if self.debugger:
            return await self.debugger.send_command(command, params)
    
    def get_debug_state(self) -> Optional[Dict[str, Any]]:
        """获取调试状态"""
        if self.debugger:
            return self.debugger.get_state()
        return None
    
    def _parse_graph(self):
        """解析图结构"""
        for node in self.graph.get("nodes", []):
            node_id = node.get("id")
            self.nodes[node_id] = {
                "id": node_id,
                "type": node.get("type"),
                "position": node.get("position", {}),
                "data": node.get("data", {})
            }
        
        self.edges = self.graph.get("edges", [])
    
    def _build_dependencies(self):
        """构建节点依赖关系"""
        for edge in self.edges:
            source = edge.get("source")
            target = edge.get("target")
            
            if source and target:
                self.dependencies[target].add(source)
                self.dependents[source].add(target)
    
    def _get_start_node(self) -> Optional[str]:
        """获取开始节点"""
        for node_id, node in self.nodes.items():
            if node["type"] == "start":
                return node_id
        return None
    
    def _get_end_nodes(self) -> List[str]:
        """获取结束节点"""
        return [
            node_id for node_id, node in self.nodes.items()
            if node["type"] == "end"
        ]
    
    def _get_executable_nodes(self) -> List[str]:
        """
        获取当前可执行的节点
        
        一个节点可执行的条件：
        1. 还没有被执行
        2. 所有依赖节点都已完成
        """
        executable = []
        
        for node_id in self.nodes:
            if node_id in self.completed_nodes:
                continue
            if node_id in self.failed_nodes:
                continue
            
            # 检查所有依赖是否完成
            deps = self.dependencies.get(node_id, set())
            if deps.issubset(self.completed_nodes):
                executable.append(node_id)
        
        return executable
    
    async def run(self) -> AsyncIterator[WorkflowEvent]:
        """
        执行工作流
        
        Yields:
            WorkflowEvent: 执行事件
        """
        from apps.workflow.crud import WorkflowRunDal
        from apps.workflow.models import WorkflowRunStatus
        
        self.start_time = datetime.now()
        run_dal = WorkflowRunDal(self.db)
        
        # 创建执行记录
        run_record = await run_dal.create_data({
            "uuid": self.run_id,
            "workflow_id": self.workflow_id,
            "workflow_version": self.workflow_version,
            "status": WorkflowRunStatus.RUNNING.value,
            "inputs": self.inputs,
            "trigger_type": "manual",
            "triggered_by": self.user_id,
            "started_at": self.start_time,
            "graph_snapshot": self.graph
        })
        
        # 发送开始事件
        start_event = WorkflowEvent(
            event=EventType.WORKFLOW_STARTED,
            data={
                "run_id": self.run_id,
                "workflow_id": self.workflow_id,
                "workflow_version": self.workflow_version,
                "inputs": self.inputs
            }
        )
        yield start_event
        
        try:
            # 获取开始节点
            start_node = self._get_start_node()
            if not start_node:
                raise ValueError("工作流缺少开始节点")
            
            # 执行循环
            while True:
                executable = self._get_executable_nodes()
                
                if not executable:
                    # 没有可执行的节点，检查是否全部完成
                    end_nodes = self._get_end_nodes()
                    all_ends_completed = all(
                        node_id in self.completed_nodes 
                        for node_id in end_nodes
                    )
                    
                    if all_ends_completed or not end_nodes:
                        break
                    
                    # 检查是否有失败或卡住
                    if self.failed_nodes:
                        break
                    
                    # 可能是图结构有问题
                    logger.warning("没有可执行的节点，但工作流未完成")
                    break
                
                # 执行所有可执行的节点（支持并行）
                tasks = [
                    self._execute_node(node_id)
                    for node_id in executable
                ]
                
                results = await asyncio.gather(*tasks, return_exceptions=True)
                
                # 处理结果并发送事件
                for node_id, result in zip(executable, results):
                    if isinstance(result, Exception):
                        # 节点执行出错
                        self.failed_nodes.add(node_id)
                        error_event = WorkflowEvent(
                            event=EventType.NODE_FINISHED,
                            data={
                                "node_id": node_id,
                                "status": "failed",
                                "error": str(result)
                            }
                        )
                        yield error_event
                    else:
                        # 发送节点完成事件
                        for event in result:
                            yield event
            
            # 收集输出
            outputs = {}
            for end_node in self._get_end_nodes():
                if end_node in self.node_results:
                    result = self.node_results[end_node]
                    outputs.update(result.outputs)
            
            self.end_time = datetime.now()
            elapsed = (self.end_time - self.start_time).total_seconds()
            
            # 更新执行记录
            final_status = (
                WorkflowRunStatus.SUCCEEDED.value 
                if not self.failed_nodes 
                else WorkflowRunStatus.FAILED.value
            )
            
            await run_dal.update_data(run_record.id, {
                "status": final_status,
                "outputs": outputs,
                "elapsed_time": elapsed,
                "total_tokens": self.total_tokens,
                "total_steps": self.total_steps,
                "finished_at": self.end_time,
                "error": (
                    f"节点执行失败: {', '.join(self.failed_nodes)}" 
                    if self.failed_nodes else None
                )
            })
            
            # 发送完成事件
            finish_event = WorkflowEvent(
                event=EventType.WORKFLOW_FINISHED,
                data={
                    "run_id": self.run_id,
                    "status": final_status,
                    "outputs": outputs,
                    "elapsed_time": elapsed,
                    "total_tokens": self.total_tokens,
                    "total_steps": self.total_steps
                }
            )
            yield finish_event
            
        except Exception as e:
            logger.error(f"工作流执行失败: {str(e)}")
            
            self.end_time = datetime.now()
            elapsed = (self.end_time - self.start_time).total_seconds()
            
            # 更新执行记录
            await run_dal.update_data(run_record.id, {
                "status": WorkflowRunStatus.FAILED.value,
                "error": str(e),
                "elapsed_time": elapsed,
                "finished_at": self.end_time
            })
            
            # 发送错误事件
            error_event = WorkflowEvent(
                event=EventType.ERROR,
                data={
                    "run_id": self.run_id,
                    "error": str(e)
                }
            )
            yield error_event
    
    async def _execute_node(self, node_id: str) -> List[WorkflowEvent]:
        """
        执行单个节点
        
        Args:
            node_id: 节点ID
            
        Returns:
            执行过程中产生的事件列表
        """
        events = []
        node = self.nodes[node_id]
        node_type = node["type"]
        node_data = node["data"]
        node_title = node_data.get("title", node_type)
        
        start_time = datetime.now()
        
        # 发送节点开始事件
        start_event = WorkflowEvent(
            event=EventType.NODE_STARTED,
            data={
                "node_id": node_id,
                "node_type": node_type,
                "title": node_title
            }
        )
        events.append(start_event)
        
        try:
            # 调试器：节点执行前检查
            if self.debugger:
                try:
                    should_continue = await self.debugger.before_node_execute(
                        node_id=node_id,
                        node_type=node_type,
                        variable_pool=self.variable_pool
                    )
                    if not should_continue:
                        # 用户停止了执行
                        raise StopDebugException("用户停止执行")
                except StopDebugException:
                    raise
            
            # 创建节点执行器
            executor = NodeExecutorFactory.create(
                node_type=node_type,
                node_id=node_id,
                node_config=node_data,
                variable_pool=self.variable_pool,
                event_emitter=self.event_emitter
            )
            
            # 执行节点
            result = await executor.execute()
            
            end_time = datetime.now()
            elapsed = (end_time - start_time).total_seconds()
            
            # 保存结果
            self.node_results[node_id] = result
            
            # 调试器：节点执行后处理
            if self.debugger:
                await self.debugger.after_node_execute(
                    node_id=node_id,
                    node_type=node_type,
                    success=result.success,
                    outputs=result.outputs,
                    variable_pool=self.variable_pool
                )
            
            if result.success:
                # 将输出保存到变量池
                self.variable_pool.set_node_outputs(node_id, result.outputs)
                self.completed_nodes.add(node_id)
                
                # 统计 tokens
                if result.metadata and "usage" in result.metadata:
                    self.total_tokens += result.metadata["usage"].get("total_tokens", 0)
                
                self.total_steps += 1
                
                # 发送节点完成事件
                finish_event = WorkflowEvent(
                    event=EventType.NODE_FINISHED,
                    data={
                        "node_id": node_id,
                        "node_type": node_type,
                        "title": node_title,
                        "status": "succeeded",
                        "outputs": result.outputs,
                        "elapsed_time": elapsed,
                        "metadata": result.metadata
                    }
                )
                events.append(finish_event)
            else:
                # 节点执行失败
                self.failed_nodes.add(node_id)
                
                finish_event = WorkflowEvent(
                    event=EventType.NODE_FINISHED,
                    data={
                        "node_id": node_id,
                        "node_type": node_type,
                        "title": node_title,
                        "status": "failed",
                        "error": result.error,
                        "elapsed_time": elapsed
                    }
                )
                events.append(finish_event)
            
            # 记录节点执行详情
            from apps.workflow.crud import WorkflowRunDal
            run_dal = WorkflowRunDal(self.db)
            
            await run_dal.create_node_run({
                "run_id": self._get_run_record_id(),
                "node_id": node_id,
                "node_type": node_type,
                "title": node_title,
                "index": self.total_steps,
                "status": "succeeded" if result.success else "failed",
                "inputs": {},  # TODO: 记录输入
                "outputs": result.outputs if result.success else None,
                "error": result.error,
                "elapsed_time": elapsed,
                "execution_metadata": result.metadata,
                "started_at": start_time,
                "finished_at": end_time
            })
            
        except Exception as e:
            logger.error(f"节点 {node_id} 执行异常: {str(e)}")
            self.failed_nodes.add(node_id)
            
            error_event = WorkflowEvent(
                event=EventType.NODE_FINISHED,
                data={
                    "node_id": node_id,
                    "node_type": node_type,
                    "title": node_title,
                    "status": "failed",
                    "error": str(e)
                }
            )
            events.append(error_event)
        
        return events
    
    def _get_run_record_id(self) -> int:
        """获取执行记录ID（需要从数据库查询）"""
        # 这里简化处理，实际应该在创建时保存
        return 0  # TODO: 实现
    
    async def stop(self):
        """停止工作流执行"""
        # TODO: 实现停止逻辑
        pass

