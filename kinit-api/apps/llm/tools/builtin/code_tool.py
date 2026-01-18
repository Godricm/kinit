#!/usr/bin/python
# -*- coding: utf-8 -*-
# @version        : 1.0
# @Create Time    : 2026/01/18
# @File           : code_tool.py
# @IDE            : PyCharm
# @desc           : 代码执行工具

import sys
import io
import traceback
from typing import List, Dict, Any
from contextlib import redirect_stdout, redirect_stderr

from ..base import BaseTool, ToolParameter, ToolParameterType, ToolResult


class CodeTool(BaseTool):
    """
    代码执行工具
    
    在安全沙箱中执行Python代码
    注意：生产环境应使用更严格的沙箱方案
    """
    
    @property
    def name(self) -> str:
        return "code_executor"
    
    @property
    def label(self) -> str:
        return "代码执行"
    
    @property
    def description(self) -> str:
        return """执行Python代码并返回结果。支持以下功能：
- 执行Python表达式或语句
- 支持基本的数据处理和计算
- 支持字符串操作、列表操作等
注意：出于安全考虑，部分功能受限（如文件操作、网络请求）"""
    
    @property
    def category(self) -> str:
        return "code"
    
    @property
    def parameters(self) -> List[ToolParameter]:
        return [
            ToolParameter(
                name="code",
                type=ToolParameterType.STRING,
                description="要执行的Python代码",
                required=True
            ),
            ToolParameter(
                name="timeout",
                type=ToolParameterType.INTEGER,
                description="执行超时时间（秒）",
                required=False,
                default=10
            ),
        ]
    
    # 允许的内置函数
    SAFE_BUILTINS = {
        # 类型转换
        "int": int,
        "float": float,
        "str": str,
        "bool": bool,
        "list": list,
        "dict": dict,
        "tuple": tuple,
        "set": set,
        "frozenset": frozenset,
        # 数学运算
        "abs": abs,
        "round": round,
        "min": min,
        "max": max,
        "sum": sum,
        "pow": pow,
        "divmod": divmod,
        # 序列操作
        "len": len,
        "range": range,
        "enumerate": enumerate,
        "zip": zip,
        "map": map,
        "filter": filter,
        "sorted": sorted,
        "reversed": reversed,
        # 字符串操作
        "ord": ord,
        "chr": chr,
        "repr": repr,
        "format": format,
        # 其他
        "isinstance": isinstance,
        "type": type,
        "print": print,
        "any": any,
        "all": all,
        "iter": iter,
        "next": next,
        "callable": callable,
        "hasattr": hasattr,
        "getattr": getattr,
        # 常量
        "True": True,
        "False": False,
        "None": None,
    }
    
    # 禁止的关键词
    FORBIDDEN_KEYWORDS = [
        "import", "exec", "eval", "compile",
        "open", "file", "__",
        "os", "sys", "subprocess",
        "socket", "urllib", "requests",
        "pickle", "marshal",
        "globals", "locals", "vars",
        "getattr", "setattr", "delattr",
        "breakpoint", "exit", "quit",
    ]
    
    async def execute(
        self,
        code: str,
        timeout: int = 10,
        **kwargs
    ) -> ToolResult:
        """执行Python代码"""
        try:
            # 安全检查
            security_check = self._check_code_safety(code)
            if security_check:
                return ToolResult.error_result(f"代码安全检查失败: {security_check}")
            
            # 准备执行环境
            safe_globals = {"__builtins__": self.SAFE_BUILTINS}
            safe_locals = {}
            
            # 导入安全的标准库模块
            import math
            import json
            import re
            import random
            import datetime
            import collections
            import itertools
            import functools
            
            safe_globals.update({
                "math": math,
                "json": json,
                "re": re,
                "random": random,
                "datetime": datetime,
                "collections": collections,
                "itertools": itertools,
                "functools": functools,
            })
            
            # 捕获输出
            stdout_capture = io.StringIO()
            stderr_capture = io.StringIO()
            
            result_value = None
            
            with redirect_stdout(stdout_capture), redirect_stderr(stderr_capture):
                try:
                    # 尝试作为表达式执行
                    result_value = eval(code, safe_globals, safe_locals)
                except SyntaxError:
                    # 作为语句执行
                    exec(code, safe_globals, safe_locals)
                    result_value = safe_locals.get("result", None)
            
            # 获取输出
            stdout_output = stdout_capture.getvalue()
            stderr_output = stderr_capture.getvalue()
            
            # 构建输出
            output_parts = []
            
            if stdout_output:
                output_parts.append(f"输出:\n{stdout_output}")
            
            if result_value is not None:
                output_parts.append(f"返回值: {repr(result_value)}")
            
            if stderr_output:
                output_parts.append(f"警告:\n{stderr_output}")
            
            if not output_parts:
                output_parts.append("代码执行成功（无输出）")
            
            return ToolResult.success_result(
                output="\n".join(output_parts),
                data={
                    "code": code,
                    "result": result_value if self._is_serializable(result_value) else str(result_value),
                    "stdout": stdout_output,
                    "stderr": stderr_output
                }
            )
            
        except SyntaxError as e:
            return ToolResult.error_result(f"语法错误: {str(e)}")
        except NameError as e:
            return ToolResult.error_result(f"名称错误: {str(e)}")
        except TypeError as e:
            return ToolResult.error_result(f"类型错误: {str(e)}")
        except ValueError as e:
            return ToolResult.error_result(f"值错误: {str(e)}")
        except Exception as e:
            return ToolResult.error_result(f"执行错误: {str(e)}")
    
    def _check_code_safety(self, code: str) -> str:
        """检查代码安全性，返回错误信息或None"""
        code_lower = code.lower()
        
        for keyword in self.FORBIDDEN_KEYWORDS:
            if keyword.lower() in code_lower:
                # 更精确的检查
                import re
                pattern = r'\b' + re.escape(keyword) + r'\b'
                if re.search(pattern, code, re.IGNORECASE):
                    return f"禁止使用关键词: {keyword}"
        
        # 检查双下划线
        if "__" in code:
            return "禁止使用双下划线（__）"
        
        # 检查代码长度
        if len(code) > 10000:
            return "代码过长（最大10000字符）"
        
        return None
    
    def _is_serializable(self, value: Any) -> bool:
        """检查值是否可JSON序列化"""
        import json
        try:
            json.dumps(value)
            return True
        except (TypeError, ValueError):
            return False

