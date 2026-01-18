#!/usr/bin/python
# -*- coding: utf-8 -*-
# @version        : 1.0
# @Create Time    : 2026/01/18
# @File           : start_executor.py
# @IDE            : PyCharm
# @desc           : 开始节点执行器

from typing import Dict, Any
from ..node_executor import BaseNodeExecutor, NodeExecutionResult, NodeExecutorFactory


@NodeExecutorFactory.register("start")
class StartNodeExecutor(BaseNodeExecutor):
    """
    开始节点执行器
    
    负责接收工作流输入并验证
    """
    
    node_type = "start"
    
    async def execute(self) -> NodeExecutionResult:
        """执行开始节点"""
        try:
            # 获取定义的变量
            variables = self.node_config.get("variables", [])
            
            # 从变量池获取工作流输入
            workflow_inputs = self.variable_pool.get_workflow_inputs()
            
            outputs = {}
            missing_required = []
            
            for var in variables:
                var_name = var.get("name")
                var_required = var.get("required", False)
                var_default = var.get("default")
                
                if var_name in workflow_inputs:
                    outputs[var_name] = workflow_inputs[var_name]
                elif var_default is not None:
                    outputs[var_name] = var_default
                elif var_required:
                    missing_required.append(var_name)
                else:
                    outputs[var_name] = None
            
            if missing_required:
                return NodeExecutionResult(
                    success=False,
                    outputs={},
                    error=f"缺少必需参数: {', '.join(missing_required)}"
                )
            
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

