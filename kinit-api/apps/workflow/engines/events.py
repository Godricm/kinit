#!/usr/bin/python
# -*- coding: utf-8 -*-
# @version        : 1.0
# @Create Time    : 2026/01/18
# @File           : events.py
# @IDE            : PyCharm
# @desc           : 工作流事件系统

import json
from typing import Dict, Any, AsyncIterator, Callable, Awaitable, List
from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from loguru import logger


class EventType(str, Enum):
    """事件类型"""
    # 工作流级别事件
    WORKFLOW_STARTED = "workflow_started"
    WORKFLOW_FINISHED = "workflow_finished"
    
    # 节点级别事件
    NODE_STARTED = "node_started"
    NODE_RUNNING = "node_running"
    NODE_FINISHED = "node_finished"
    
    # 流式输出
    TEXT_CHUNK = "text_chunk"
    
    # 循环事件
    ITERATION_STARTED = "iteration_started"
    ITERATION_FINISHED = "iteration_finished"
    
    # 并行事件
    PARALLEL_BRANCH_STARTED = "parallel_branch_started"
    PARALLEL_BRANCH_FINISHED = "parallel_branch_finished"
    
    # 错误事件
    ERROR = "error"


@dataclass
class WorkflowEvent:
    """工作流事件"""
    event: EventType
    data: Dict[str, Any]
    timestamp: datetime = field(default_factory=datetime.now)
    
    def to_sse(self) -> str:
        """转换为 SSE 格式"""
        payload = {
            "event": self.event.value if isinstance(self.event, EventType) else self.event,
            "data": self.data,
            "timestamp": self.timestamp.isoformat()
        }
        return f"data: {json.dumps(payload, ensure_ascii=False)}\n\n"
    
    def to_dict(self) -> Dict[str, Any]:
        """转换为字典"""
        return {
            "event": self.event.value if isinstance(self.event, EventType) else self.event,
            "data": self.data,
            "timestamp": self.timestamp.isoformat()
        }


class EventEmitter:
    """
    事件发射器
    
    用于在工作流执行过程中发送事件
    """
    
    def __init__(self, run_id: str):
        self.run_id = run_id
        self._listeners: List[Callable[[WorkflowEvent], Awaitable[None]]] = []
        self._events: List[WorkflowEvent] = []
    
    def add_listener(self, listener: Callable[[WorkflowEvent], Awaitable[None]]):
        """添加事件监听器"""
        self._listeners.append(listener)
    
    def remove_listener(self, listener: Callable[[WorkflowEvent], Awaitable[None]]):
        """移除事件监听器"""
        if listener in self._listeners:
            self._listeners.remove(listener)
    
    async def emit(self, event_type: EventType | str, data: Dict[str, Any]):
        """
        发送事件
        
        Args:
            event_type: 事件类型
            data: 事件数据
        """
        event = WorkflowEvent(
            event=event_type,
            data={
                "run_id": self.run_id,
                **data
            }
        )
        
        self._events.append(event)
        
        # 通知所有监听器
        for listener in self._listeners:
            try:
                await listener(event)
            except Exception as e:
                logger.error(f"事件监听器执行失败: {str(e)}")
    
    def get_events(self) -> List[WorkflowEvent]:
        """获取所有事件"""
        return self._events.copy()


class SSEEventGenerator:
    """
    SSE 事件生成器
    
    将工作流事件转换为 SSE 流
    """
    
    def __init__(self, event_emitter: EventEmitter):
        self.event_emitter = event_emitter
        self._queue: List[WorkflowEvent] = []
        self._finished = False
    
    async def _on_event(self, event: WorkflowEvent):
        """事件回调"""
        self._queue.append(event)
        
        # 检查是否结束
        if event.event in [EventType.WORKFLOW_FINISHED, EventType.ERROR]:
            self._finished = True
    
    async def generate(self) -> AsyncIterator[str]:
        """
        生成 SSE 事件流
        
        Yields:
            SSE 格式的事件字符串
        """
        self.event_emitter.add_listener(self._on_event)
        
        try:
            while not self._finished or self._queue:
                if self._queue:
                    event = self._queue.pop(0)
                    yield event.to_sse()
                else:
                    import asyncio
                    await asyncio.sleep(0.01)
        finally:
            self.event_emitter.remove_listener(self._on_event)

