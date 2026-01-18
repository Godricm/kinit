#!/usr/bin/python
# -*- coding: utf-8 -*-
# @version        : 1.0
# @Create Time    : 2026/01/18
# @File           : code_executor.py
# @IDE            : PyCharm
# @desc           : 代码节点执行器

from typing import Dict, Any
from loguru import logger
from ..node_executor import BaseNodeExecutor, NodeExecutionResult, NodeExecutorFactory


@NodeExecutorFactory.register("code")
class CodeNodeExecutor(BaseNodeExecutor):
    """
    代码节点执行器
    
    执行 Python 代码
    """
    
    node_type = "code"
    
    async def execute(self) -> NodeExecutionResult:
        """执行代码"""
        try:
            code = self.node_config.get("code", "")
            input_vars = self.node_config.get("variables", [])
            output_vars = self.node_config.get("outputs", [])
            
            if not code:
                return NodeExecutionResult(
                    success=False,
                    outputs={},
                    error="代码内容为空"
                )
            
            # 准备执行环境
            local_vars = {}
            
            # 注入输入变量
            for var_name in input_vars:
                value = self.variable_pool.get(f"{self.node_id}.{var_name}")
                if value is None:
                    # 尝试从其他节点获取
                    value = self.resolve_variable(f"{{{{{var_name}}}}}")
                local_vars[var_name] = value
            
            # 提供一些安全的内置函数
            safe_builtins = {
                "len": len,
                "str": str,
                "int": int,
                "float": float,
                "bool": bool,
                "list": list,
                "dict": dict,
                "tuple": tuple,
                "set": set,
                "range": range,
                "enumerate": enumerate,
                "zip": zip,
                "map": map,
                "filter": filter,
                "sorted": sorted,
                "sum": sum,
                "min": min,
                "max": max,
                "abs": abs,
                "round": round,
                "print": print,
                "isinstance": isinstance,
                "type": type,
            }
            
            global_vars = {"__builtins__": safe_builtins}
            
            # 执行代码
            exec(code, global_vars, local_vars)
            
            # 收集输出
            outputs = {}
            for var_name in output_vars:
                if var_name in local_vars:
                    outputs[var_name] = local_vars[var_name]
            
            # 如果没有指定输出变量，尝试获取 result
            if not outputs and "result" in local_vars:
                outputs["result"] = local_vars["result"]
            
            return NodeExecutionResult(
                success=True,
                outputs=outputs
            )
            
        except Exception as e:
            logger.error(f"代码执行失败: {str(e)}")
            return NodeExecutionResult(
                success=False,
                outputs={},
                error=str(e)
            )

