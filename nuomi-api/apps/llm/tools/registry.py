#!/usr/bin/python
# -*- coding: utf-8 -*-
# @version        : 1.0
# @Create Time    : 2026/01/18
# @File           : registry.py
# @IDE            : PyCharm
# @desc           : 工具注册表

from typing import Dict, List, Type, Optional
from loguru import logger

from .base import BaseTool, ToolDefinition


class ToolRegistry:
    """
    工具注册表
    
    管理所有可用工具的注册和查找
    使用单例模式确保全局唯一
    """
    
    _instance: Optional["ToolRegistry"] = None
    _tools: Dict[str, BaseTool] = {}
    _tool_classes: Dict[str, Type[BaseTool]] = {}
    
    def __new__(cls) -> "ToolRegistry":
        """单例模式"""
        if cls._instance is None:
            cls._instance = super().__new__(cls)
            cls._instance._tools = {}
            cls._instance._tool_classes = {}
        return cls._instance
    
    @classmethod
    def get_instance(cls) -> "ToolRegistry":
        """获取注册表实例"""
        return cls()
    
    def register(self, tool_class: Type[BaseTool]) -> Type[BaseTool]:
        """
        注册工具类
        
        可作为装饰器使用:
        ```python
        @registry.register
        class MyTool(BaseTool):
            ...
        ```
        
        Args:
            tool_class: 工具类
            
        Returns:
            原工具类（用于装饰器链）
        """
        tool = tool_class()
        tool_name = tool.name
        
        if tool_name in self._tool_classes:
            logger.warning(f"工具 {tool_name} 已注册，将被覆盖")
        
        self._tool_classes[tool_name] = tool_class
        self._tools[tool_name] = tool
        
        logger.info(f"注册工具: {tool_name} ({tool.label})")
        
        return tool_class
    
    def register_instance(self, tool: BaseTool) -> None:
        """
        注册工具实例
        
        Args:
            tool: 工具实例
        """
        tool_name = tool.name
        
        if tool_name in self._tools:
            logger.warning(f"工具 {tool_name} 已注册，将被覆盖")
        
        self._tools[tool_name] = tool
        self._tool_classes[tool_name] = type(tool)
        
        logger.info(f"注册工具实例: {tool_name} ({tool.label})")
    
    def unregister(self, tool_name: str) -> bool:
        """
        取消注册工具
        
        Args:
            tool_name: 工具名称
            
        Returns:
            是否成功取消注册
        """
        if tool_name in self._tools:
            del self._tools[tool_name]
            del self._tool_classes[tool_name]
            logger.info(f"取消注册工具: {tool_name}")
            return True
        return False
    
    def get(self, tool_name: str) -> Optional[BaseTool]:
        """
        获取工具实例
        
        Args:
            tool_name: 工具名称
            
        Returns:
            工具实例，不存在返回 None
        """
        return self._tools.get(tool_name)
    
    def get_class(self, tool_name: str) -> Optional[Type[BaseTool]]:
        """
        获取工具类
        
        Args:
            tool_name: 工具名称
            
        Returns:
            工具类，不存在返回 None
        """
        return self._tool_classes.get(tool_name)
    
    def get_all(self) -> List[BaseTool]:
        """
        获取所有已注册的工具实例
        
        Returns:
            工具实例列表
        """
        return list(self._tools.values())
    
    def get_all_names(self) -> List[str]:
        """
        获取所有已注册的工具名称
        
        Returns:
            工具名称列表
        """
        return list(self._tools.keys())
    
    def get_by_category(self, category: str) -> List[BaseTool]:
        """
        按分类获取工具
        
        Args:
            category: 工具分类
            
        Returns:
            该分类下的工具列表
        """
        return [tool for tool in self._tools.values() if tool.category == category]
    
    def get_definitions(self) -> List[ToolDefinition]:
        """
        获取所有工具定义
        
        Returns:
            工具定义列表
        """
        return [tool.to_definition() for tool in self._tools.values()]
    
    def get_openai_functions(self) -> List[Dict]:
        """
        获取所有工具的 OpenAI Function 格式定义
        
        Returns:
            OpenAI function 列表
        """
        return [tool.to_openai_function() for tool in self._tools.values()]
    
    def exists(self, tool_name: str) -> bool:
        """
        检查工具是否已注册
        
        Args:
            tool_name: 工具名称
            
        Returns:
            是否存在
        """
        return tool_name in self._tools
    
    def count(self) -> int:
        """
        获取已注册工具数量
        
        Returns:
            工具数量
        """
        return len(self._tools)
    
    def clear(self) -> None:
        """清空所有注册的工具"""
        self._tools.clear()
        self._tool_classes.clear()
        logger.info("清空工具注册表")
    
    def __contains__(self, tool_name: str) -> bool:
        return tool_name in self._tools
    
    def __len__(self) -> int:
        return len(self._tools)
    
    def __iter__(self):
        return iter(self._tools.values())


# 全局注册表实例
tool_registry = ToolRegistry.get_instance()


def register_tool(tool_class: Type[BaseTool]) -> Type[BaseTool]:
    """
    工具注册装饰器
    
    使用示例:
    ```python
    @register_tool
    class MyTool(BaseTool):
        ...
    ```
    """
    return tool_registry.register(tool_class)

