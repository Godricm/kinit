#!/usr/bin/python
# -*- coding: utf-8 -*-
# @version        : 1.0
# @Create Time    : 2026/01/18
# @File           : manager.py
# @IDE            : PyCharm
# @desc           : 工具管理器

import time
from typing import Dict, List, Any, Optional
from loguru import logger

from .base import BaseTool, ToolResult, ToolDefinition
from .registry import ToolRegistry, tool_registry


class ToolInvokeRecord:
    """工具调用记录"""
    
    def __init__(
        self,
        tool_name: str,
        parameters: Dict[str, Any],
        result: ToolResult,
        latency_ms: float,
        trace_id: str = None
    ):
        self.tool_name = tool_name
        self.parameters = parameters
        self.result = result
        self.latency_ms = latency_ms
        self.trace_id = trace_id
        self.timestamp = time.time()
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "tool_name": self.tool_name,
            "parameters": self.parameters,
            "success": self.result.success,
            "output": self.result.output,
            "error": self.result.error,
            "latency_ms": self.latency_ms,
            "trace_id": self.trace_id,
            "timestamp": self.timestamp
        }


class ToolManager:
    """
    工具管理器
    
    负责工具的加载、调用和管理
    
    使用示例:
    ```python
    manager = ToolManager()
    
    # 加载内置工具
    manager.load_builtin_tools()
    
    # 调用工具
    result = await manager.invoke("calculator", expression="2 + 2")
    
    # 获取所有工具定义
    definitions = manager.get_tool_definitions()
    ```
    """
    
    def __init__(self, registry: ToolRegistry = None):
        """
        初始化工具管理器
        
        Args:
            registry: 工具注册表，默认使用全局注册表
        """
        self.registry = registry or tool_registry
        self.invoke_history: List[ToolInvokeRecord] = []
        self._enabled_tools: Optional[List[str]] = None  # None 表示启用所有工具
    
    def load_builtin_tools(self) -> int:
        """
        加载内置工具
        
        Returns:
            加载的工具数量
        """
        count_before = self.registry.count()
        
        try:
            # 延迟导入内置工具模块
            from .builtin import load_all_builtin_tools
            load_all_builtin_tools(self.registry)
        except ImportError as e:
            logger.warning(f"加载内置工具失败: {e}")
        
        count_after = self.registry.count()
        loaded = count_after - count_before
        
        logger.info(f"加载内置工具完成，新增 {loaded} 个工具")
        return loaded
    
    def set_enabled_tools(self, tool_names: List[str]) -> None:
        """
        设置启用的工具列表
        
        Args:
            tool_names: 工具名称列表，传 None 表示启用所有
        """
        self._enabled_tools = tool_names
        logger.info(f"设置启用工具: {tool_names}")
    
    def get_enabled_tools(self) -> List[BaseTool]:
        """
        获取当前启用的工具列表
        
        Returns:
            启用的工具列表
        """
        all_tools = self.registry.get_all()
        
        if self._enabled_tools is None:
            return all_tools
        
        return [tool for tool in all_tools if tool.name in self._enabled_tools]
    
    def get_tool(self, tool_name: str) -> Optional[BaseTool]:
        """
        获取工具实例
        
        Args:
            tool_name: 工具名称
            
        Returns:
            工具实例
        """
        return self.registry.get(tool_name)
    
    def get_all_tools(self) -> List[BaseTool]:
        """
        获取所有已注册的工具
        
        Returns:
            工具列表
        """
        return self.registry.get_all()
    
    def get_tool_definitions(self, enabled_only: bool = True) -> List[ToolDefinition]:
        """
        获取工具定义列表
        
        Args:
            enabled_only: 是否只返回启用的工具
            
        Returns:
            工具定义列表
        """
        tools = self.get_enabled_tools() if enabled_only else self.registry.get_all()
        return [tool.to_definition() for tool in tools]
    
    def get_openai_functions(self, enabled_only: bool = True) -> List[Dict]:
        """
        获取 OpenAI Function 格式的工具定义
        
        Args:
            enabled_only: 是否只返回启用的工具
            
        Returns:
            OpenAI function 列表
        """
        tools = self.get_enabled_tools() if enabled_only else self.registry.get_all()
        return [tool.to_openai_function() for tool in tools]
    
    async def invoke(
        self,
        tool_name: str,
        trace_id: str = None,
        **parameters
    ) -> ToolResult:
        """
        调用工具
        
        Args:
            tool_name: 工具名称
            trace_id: 追踪 ID（用于日志关联）
            **parameters: 工具参数
            
        Returns:
            工具执行结果
        """
        # 检查工具是否存在
        tool = self.registry.get(tool_name)
        if not tool:
            error_msg = f"工具 '{tool_name}' 不存在"
            logger.warning(error_msg)
            return ToolResult.error_result(error_msg)
        
        # 检查工具是否启用
        if self._enabled_tools is not None and tool_name not in self._enabled_tools:
            error_msg = f"工具 '{tool_name}' 未启用"
            logger.warning(error_msg)
            return ToolResult.error_result(error_msg)
        
        # 执行工具并记录时间
        start_time = time.time()
        
        try:
            result = await tool.run(**parameters)
        except Exception as e:
            logger.error(f"工具 {tool_name} 执行异常: {str(e)}")
            result = ToolResult.error_result(str(e))
        
        latency_ms = (time.time() - start_time) * 1000
        
        # 记录调用历史
        record = ToolInvokeRecord(
            tool_name=tool_name,
            parameters=parameters,
            result=result,
            latency_ms=latency_ms,
            trace_id=trace_id
        )
        self.invoke_history.append(record)
        
        # 限制历史记录大小
        if len(self.invoke_history) > 1000:
            self.invoke_history = self.invoke_history[-500:]
        
        logger.info(
            f"工具调用完成: {tool_name}, "
            f"success={result.success}, "
            f"latency={latency_ms:.2f}ms"
        )
        
        return result
    
    async def invoke_parallel(
        self,
        calls: List[Dict[str, Any]],
        trace_id: str = None
    ) -> List[ToolResult]:
        """
        并行调用多个工具
        
        Args:
            calls: 调用列表，每个元素包含 {"tool_name": str, "parameters": dict}
            trace_id: 追踪 ID
            
        Returns:
            结果列表
        """
        import asyncio
        
        tasks = []
        for call in calls:
            tool_name = call.get("tool_name")
            parameters = call.get("parameters", {})
            task = self.invoke(tool_name, trace_id=trace_id, **parameters)
            tasks.append(task)
        
        results = await asyncio.gather(*tasks, return_exceptions=True)
        
        # 处理异常
        final_results = []
        for result in results:
            if isinstance(result, Exception):
                final_results.append(ToolResult.error_result(str(result)))
            else:
                final_results.append(result)
        
        return final_results
    
    def get_invoke_history(self, limit: int = 100) -> List[Dict[str, Any]]:
        """
        获取调用历史
        
        Args:
            limit: 返回的最大记录数
            
        Returns:
            调用记录列表
        """
        records = self.invoke_history[-limit:]
        return [record.to_dict() for record in records]
    
    def clear_history(self) -> None:
        """清空调用历史"""
        self.invoke_history.clear()
        logger.info("清空工具调用历史")
    
    def get_statistics(self) -> Dict[str, Any]:
        """
        获取工具调用统计
        
        Returns:
            统计信息
        """
        if not self.invoke_history:
            return {
                "total_calls": 0,
                "success_rate": 0,
                "avg_latency_ms": 0,
                "tools_called": {}
            }
        
        total = len(self.invoke_history)
        success = sum(1 for r in self.invoke_history if r.result.success)
        avg_latency = sum(r.latency_ms for r in self.invoke_history) / total
        
        # 按工具统计
        tools_called = {}
        for record in self.invoke_history:
            if record.tool_name not in tools_called:
                tools_called[record.tool_name] = {"calls": 0, "success": 0}
            tools_called[record.tool_name]["calls"] += 1
            if record.result.success:
                tools_called[record.tool_name]["success"] += 1
        
        return {
            "total_calls": total,
            "success_rate": success / total if total > 0 else 0,
            "avg_latency_ms": avg_latency,
            "tools_called": tools_called
        }


# 全局工具管理器实例
tool_manager = ToolManager()

