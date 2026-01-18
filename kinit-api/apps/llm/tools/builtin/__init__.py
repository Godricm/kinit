#!/usr/bin/python
# -*- coding: utf-8 -*-
# @version        : 1.0
# @Create Time    : 2026/01/18
# @File           : __init__.py
# @IDE            : PyCharm
# @desc           : 内置工具模块

from typing import TYPE_CHECKING
from loguru import logger

if TYPE_CHECKING:
    from ..registry import ToolRegistry

# 延迟导入工具类，避免循环引用
_BUILTIN_TOOLS = [
    "calculator_tool.CalculatorTool",
    "datetime_tool.DateTimeTool",
    "http_tool.HttpTool",
    "web_search_tool.WebSearchTool",
    "wikipedia_tool.WikipediaTool",
    "code_tool.CodeTool",
]


def load_all_builtin_tools(registry: "ToolRegistry") -> None:
    """
    加载所有内置工具到注册表
    
    Args:
        registry: 工具注册表
    """
    import importlib
    
    for tool_path in _BUILTIN_TOOLS:
        try:
            module_name, class_name = tool_path.rsplit(".", 1)
            full_module = f"apps.llm.tools.builtin.{module_name}"
            
            module = importlib.import_module(full_module)
            tool_class = getattr(module, class_name)
            
            registry.register(tool_class)
            logger.debug(f"加载内置工具: {class_name}")
            
        except Exception as e:
            logger.warning(f"加载内置工具 {tool_path} 失败: {e}")


# 导出工具类
from .calculator_tool import CalculatorTool
from .datetime_tool import DateTimeTool
from .http_tool import HttpTool
from .web_search_tool import WebSearchTool
from .wikipedia_tool import WikipediaTool
from .code_tool import CodeTool

__all__ = [
    "CalculatorTool",
    "DateTimeTool",
    "HttpTool",
    "WebSearchTool",
    "WikipediaTool",
    "CodeTool",
    "load_all_builtin_tools",
]

