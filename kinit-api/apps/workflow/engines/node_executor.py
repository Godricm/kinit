#!/usr/bin/python
# -*- coding: utf-8 -*-
# @version        : 1.0
# @Create Time    : 2026/01/18
# @File           : node_executor.py
# @IDE            : PyCharm
# @desc           : 节点执行器

from abc import ABC, abstractmethod
from typing import Dict, Any, Optional, List, TYPE_CHECKING
from dataclasses import dataclass
from loguru import logger

if TYPE_CHECKING:
    from .variable_pool import VariablePool
    from .events import EventEmitter


@dataclass
class NodeExecutionResult:
    """节点执行结果"""
    success: bool
    outputs: Dict[str, Any]
    error: Optional[str] = None
    metadata: Optional[Dict[str, Any]] = None


class BaseNodeExecutor(ABC):
    """
    节点执行器基类
    
    所有节点类型都需要继承此类并实现 execute 方法
    """
    
    node_type: str = "base"
    
    def __init__(
        self,
        node_id: str,
        node_config: Dict[str, Any],
        variable_pool: "VariablePool",
        event_emitter: "EventEmitter" = None
    ):
        self.node_id = node_id
        self.node_config = node_config
        self.variable_pool = variable_pool
        self.event_emitter = event_emitter
        self.title = node_config.get("title", self.node_type)
    
    @abstractmethod
    async def execute(self) -> NodeExecutionResult:
        """
        执行节点
        
        Returns:
            NodeExecutionResult: 执行结果
        """
        pass
    
    def resolve_variable(self, value: Any) -> Any:
        """
        解析变量引用
        
        支持 {{node_id.output_name}} 格式的变量引用
        """
        if isinstance(value, str) and "{{" in value and "}}" in value:
            return self.variable_pool.resolve_template(value)
        return value
    
    def resolve_inputs(self, inputs: Dict[str, Any]) -> Dict[str, Any]:
        """解析所有输入变量"""
        resolved = {}
        for key, value in inputs.items():
            resolved[key] = self.resolve_variable(value)
        return resolved
    
    async def emit_event(self, event_type: str, data: Dict[str, Any]):
        """发送事件"""
        if self.event_emitter:
            await self.event_emitter.emit(event_type, {
                "node_id": self.node_id,
                "node_type": self.node_type,
                "title": self.title,
                **data
            })


class NodeExecutorFactory:
    """节点执行器工厂"""
    
    _executors: Dict[str, type] = {}
    
    @classmethod
    def register(cls, node_type: str):
        """装饰器：注册节点执行器"""
        def decorator(executor_class: type):
            cls._executors[node_type] = executor_class
            return executor_class
        return decorator
    
    @classmethod
    def create(
        cls,
        node_type: str,
        node_id: str,
        node_config: Dict[str, Any],
        variable_pool: "VariablePool",
        event_emitter: "EventEmitter" = None
    ) -> BaseNodeExecutor:
        """创建节点执行器"""
        executor_class = cls._executors.get(node_type)
        if not executor_class:
            raise ValueError(f"未知的节点类型: {node_type}")
        
        return executor_class(
            node_id=node_id,
            node_config=node_config,
            variable_pool=variable_pool,
            event_emitter=event_emitter
        )
    
    @classmethod
    def get_supported_types(cls) -> List[str]:
        """获取支持的节点类型"""
        return list(cls._executors.keys())

