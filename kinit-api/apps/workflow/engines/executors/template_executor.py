#!/usr/bin/python
# -*- coding: utf-8 -*-
# @version        : 1.0
# @Create Time    : 2026/01/18
# @File           : template_executor.py
# @IDE            : PyCharm
# @desc           : 模板转换节点执行器

from typing import Dict, Any
from loguru import logger
from ..node_executor import BaseNodeExecutor, NodeExecutionResult, NodeExecutorFactory


@NodeExecutorFactory.register("template")
class TemplateNodeExecutor(BaseNodeExecutor):
    """
    模板转换节点执行器
    
    使用模板渲染文本
    """
    
    node_type = "template"
    
    async def execute(self) -> NodeExecutionResult:
        """执行模板渲染"""
        try:
            template = self.node_config.get("template", "")
            
            if not template:
                return NodeExecutionResult(
                    success=False,
                    outputs={},
                    error="模板内容为空"
                )
            
            # 使用变量池解析模板
            result = self.variable_pool.resolve_template(template)
            
            return NodeExecutionResult(
                success=True,
                outputs={
                    "output": result,
                    "text": result
                }
            )
            
        except Exception as e:
            logger.error(f"模板渲染失败: {str(e)}")
            return NodeExecutionResult(
                success=False,
                outputs={},
                error=str(e)
            )

