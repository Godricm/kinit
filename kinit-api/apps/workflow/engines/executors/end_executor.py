#!/usr/bin/python
# -*- coding: utf-8 -*-
# @version        : 1.0
# @Create Time    : 2026/01/18
# @File           : end_executor.py
# @IDE            : PyCharm
# @desc           : 结束节点执行器

from typing import Dict, Any
from ..node_executor import BaseNodeExecutor, NodeExecutionResult, NodeExecutorFactory


@NodeExecutorFactory.register("end")
class EndNodeExecutor(BaseNodeExecutor):
    """
    结束节点执行器
    
    负责收集工作流输出
    """
    
    node_type = "end"
    
    async def execute(self) -> NodeExecutionResult:
        """执行结束节点"""
        try:
            # 获取输出配置
            output_configs = self.node_config.get("outputs", [])
            
            outputs = {}
            
            for config in output_configs:
                name = config.get("name")
                value_template = config.get("value", "")
                
                # 解析变量引用
                value = self.resolve_variable(value_template)
                outputs[name] = value
            
            return NodeExecutionResult(
                success=True,
                outputs=outputs
            )
            
        except Exception as e:
            return NodeExecutionResult(
                success=False,
                outputs={},
                error=str(e)
            )

