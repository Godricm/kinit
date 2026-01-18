#!/usr/bin/python
# -*- coding: utf-8 -*-
# @version        : 1.0
# @Create Time    : 2026/01/18
# @File           : tool_executor.py
# @IDE            : PyCharm
# @desc           : 工具节点执行器

from typing import Dict, Any
from loguru import logger
from ..node_executor import BaseNodeExecutor, NodeExecutionResult, NodeExecutorFactory


@NodeExecutorFactory.register("tool")
class ToolNodeExecutor(BaseNodeExecutor):
    """
    工具节点执行器
    
    调用已注册的工具
    """
    
    node_type = "tool"
    
    async def execute(self) -> NodeExecutionResult:
        """执行工具调用"""
        try:
            tool_name = self.node_config.get("tool_name")
            parameters = self.node_config.get("parameters", {})
            
            if not tool_name:
                return NodeExecutionResult(
                    success=False,
                    outputs={},
                    error="未指定工具名称"
                )
            
            # 解析参数变量
            resolved_params = self.resolve_inputs(parameters)
            
            # 使用工具管理器调用工具
            from apps.llm.tools import ToolManager
            
            tool_manager = ToolManager()
            result = await tool_manager.invoke_tool(
                tool_name=tool_name,
                parameters=resolved_params
            )
            
            if result.status == "error":
                return NodeExecutionResult(
                    success=False,
                    outputs={},
                    error=result.message
                )
            
            return NodeExecutionResult(
                success=True,
                outputs={
                    "result": result.message,
                    "data": result.data
                }
            )
            
        except Exception as e:
            logger.error(f"工具调用失败: {str(e)}")
            return NodeExecutionResult(
                success=False,
                outputs={},
                error=str(e)
            )

