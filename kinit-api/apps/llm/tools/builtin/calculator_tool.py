#!/usr/bin/python
# -*- coding: utf-8 -*-
# @version        : 1.0
# @Create Time    : 2026/01/18
# @File           : calculator_tool.py
# @IDE            : PyCharm
# @desc           : 计算器工具

import math
import re
from typing import List

from ..base import BaseTool, ToolParameter, ToolParameterType, ToolResult


class CalculatorTool(BaseTool):
    """
    计算器工具
    
    支持基本数学运算和常用数学函数
    使用安全的表达式求值，防止代码注入
    """
    
    @property
    def name(self) -> str:
        return "calculator"
    
    @property
    def label(self) -> str:
        return "计算器"
    
    @property
    def description(self) -> str:
        return """执行数学计算。支持以下功能：
- 基本运算：加(+)、减(-)、乘(*)、除(/)、取模(%)、幂(**)
- 数学函数：sqrt（平方根）、abs（绝对值）、sin、cos、tan、log、log10、exp
- 常量：pi（圆周率）、e（自然常数）
示例：'2 + 3 * 4'、'sqrt(16)'、'sin(pi/2)'、'2**10'"""
    
    @property
    def category(self) -> str:
        return "math"
    
    @property
    def parameters(self) -> List[ToolParameter]:
        return [
            ToolParameter(
                name="expression",
                type=ToolParameterType.STRING,
                description="数学表达式，如 '2 + 3 * 4' 或 'sqrt(16)'",
                required=True
            )
        ]
    
    # 允许的函数和常量
    SAFE_NAMES = {
        # 数学函数
        "abs": abs,
        "round": round,
        "min": min,
        "max": max,
        "sum": sum,
        "pow": pow,
        # math 模块函数
        "sqrt": math.sqrt,
        "sin": math.sin,
        "cos": math.cos,
        "tan": math.tan,
        "asin": math.asin,
        "acos": math.acos,
        "atan": math.atan,
        "sinh": math.sinh,
        "cosh": math.cosh,
        "tanh": math.tanh,
        "log": math.log,
        "log10": math.log10,
        "log2": math.log2,
        "exp": math.exp,
        "floor": math.floor,
        "ceil": math.ceil,
        "factorial": math.factorial,
        "gcd": math.gcd,
        "radians": math.radians,
        "degrees": math.degrees,
        # 常量
        "pi": math.pi,
        "e": math.e,
        "tau": math.tau,
        "inf": math.inf,
    }
    
    async def execute(self, expression: str) -> ToolResult:
        """执行数学计算"""
        try:
            # 预处理表达式
            expression = self._preprocess_expression(expression)
            
            # 验证表达式安全性
            if not self._is_safe_expression(expression):
                return ToolResult.error_result(
                    "不安全的表达式，只允许数学运算和函数"
                )
            
            # 安全求值
            result = eval(expression, {"__builtins__": {}}, self.SAFE_NAMES)
            
            # 格式化结果
            if isinstance(result, float):
                # 处理浮点数精度问题
                if result.is_integer():
                    result = int(result)
                else:
                    result = round(result, 10)
            
            return ToolResult.success_result(
                output=f"计算结果: {result}",
                data={"expression": expression, "result": result}
            )
            
        except ZeroDivisionError:
            return ToolResult.error_result("除数不能为零")
        except ValueError as e:
            return ToolResult.error_result(f"数学错误: {str(e)}")
        except SyntaxError:
            return ToolResult.error_result("表达式语法错误")
        except Exception as e:
            return ToolResult.error_result(f"计算错误: {str(e)}")
    
    def _preprocess_expression(self, expression: str) -> str:
        """预处理表达式"""
        # 移除多余空格
        expression = " ".join(expression.split())
        
        # 替换中文符号
        replacements = {
            "×": "*",
            "÷": "/",
            "（": "(",
            "）": ")",
            "^": "**",
        }
        for old, new in replacements.items():
            expression = expression.replace(old, new)
        
        return expression
    
    def _is_safe_expression(self, expression: str) -> bool:
        """检查表达式是否安全"""
        # 只允许数字、运算符、函数名和常量
        allowed_pattern = r'^[\d\s\+\-\*\/\%\.\(\)\,]+$'
        
        # 移除已知安全的函数名和常量后检查
        temp = expression
        for name in self.SAFE_NAMES.keys():
            temp = temp.replace(name, "")
        
        # 检查剩余部分是否只包含允许的字符
        if not re.match(allowed_pattern, temp):
            return False
        
        # 检查是否包含危险模式
        dangerous_patterns = [
            r"__",        # 双下划线
            r"import",    # import 语句
            r"exec",      # exec 函数
            r"eval",      # eval 函数
            r"open",      # open 函数
            r"os\.",      # os 模块
            r"sys\.",     # sys 模块
        ]
        
        for pattern in dangerous_patterns:
            if re.search(pattern, expression, re.IGNORECASE):
                return False
        
        return True

