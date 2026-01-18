#!/usr/bin/python
# -*- coding: utf-8 -*-
# @version        : 1.0
# @Create Time    : 2026/01/18
# @File           : base.py
# @IDE            : PyCharm
# @desc           : 工具基类和接口定义

from abc import ABC, abstractmethod
from typing import Dict, Any, List, Optional, Union
from pydantic import BaseModel, Field
from enum import Enum
from loguru import logger


class ToolParameterType(str, Enum):
    """工具参数类型"""
    STRING = "string"
    NUMBER = "number"
    INTEGER = "integer"
    BOOLEAN = "boolean"
    ARRAY = "array"
    OBJECT = "object"


class ToolParameter(BaseModel):
    """
    工具参数定义
    
    用于描述工具的输入参数，供 LLM 理解和调用
    """
    name: str = Field(..., description="参数名称")
    type: ToolParameterType = Field(..., description="参数类型")
    description: str = Field(..., description="参数描述（供LLM理解）")
    required: bool = Field(default=False, description="是否必填")
    default: Any = Field(default=None, description="默认值")
    enum: Optional[List[Any]] = Field(default=None, description="可选值列表")
    
    def to_json_schema(self) -> Dict[str, Any]:
        """转换为 JSON Schema 格式"""
        schema = {
            "type": self.type.value,
            "description": self.description
        }
        if self.default is not None:
            schema["default"] = self.default
        if self.enum:
            schema["enum"] = self.enum
        return schema


class ToolDefinition(BaseModel):
    """
    工具定义
    
    完整描述一个工具的信息，用于注册和 LLM 调用
    """
    name: str = Field(..., description="工具名称（英文标识符）")
    label: str = Field(..., description="工具显示名称")
    description: str = Field(..., description="工具描述（供LLM理解）")
    category: str = Field(default="general", description="工具分类")
    parameters: List[ToolParameter] = Field(default_factory=list, description="参数列表")
    
    def to_json_schema(self) -> Dict[str, Any]:
        """转换为 JSON Schema 格式（用于 OpenAI Function Calling）"""
        properties = {}
        required = []
        
        for param in self.parameters:
            properties[param.name] = param.to_json_schema()
            if param.required:
                required.append(param.name)
        
        return {
            "type": "object",
            "properties": properties,
            "required": required
        }
    
    def to_openai_function(self) -> Dict[str, Any]:
        """转换为 OpenAI Function 格式"""
        return {
            "type": "function",
            "function": {
                "name": self.name,
                "description": self.description,
                "parameters": self.to_json_schema()
            }
        }


class ToolResult(BaseModel):
    """
    工具执行结果
    """
    success: bool = Field(..., description="是否执行成功")
    output: str = Field(..., description="输出内容（供LLM理解）")
    data: Optional[Dict[str, Any]] = Field(default=None, description="结构化数据")
    error: Optional[str] = Field(default=None, description="错误信息")
    
    @classmethod
    def success_result(cls, output: str, data: Dict[str, Any] = None) -> "ToolResult":
        """创建成功结果"""
        return cls(success=True, output=output, data=data)
    
    @classmethod
    def error_result(cls, error: str) -> "ToolResult":
        """创建错误结果"""
        return cls(success=False, output=f"工具执行失败: {error}", error=error)


class BaseTool(ABC):
    """
    工具基类
    
    所有工具必须继承此类并实现抽象方法
    
    使用示例:
    ```python
    class CalculatorTool(BaseTool):
        @property
        def name(self) -> str:
            return "calculator"
        
        @property
        def label(self) -> str:
            return "计算器"
        
        @property
        def description(self) -> str:
            return "执行数学计算"
        
        @property
        def parameters(self) -> List[ToolParameter]:
            return [
                ToolParameter(
                    name="expression",
                    type=ToolParameterType.STRING,
                    description="数学表达式",
                    required=True
                )
            ]
        
        async def execute(self, **kwargs) -> ToolResult:
            expression = kwargs.get("expression")
            result = eval(expression)  # 注意：实际应使用安全的计算方式
            return ToolResult.success_result(f"计算结果: {result}")
    ```
    """
    
    @property
    @abstractmethod
    def name(self) -> str:
        """
        工具名称（英文标识符）
        
        用于工具调用时的唯一标识，应使用小写字母和下划线
        """
        pass
    
    @property
    @abstractmethod
    def label(self) -> str:
        """
        工具显示名称
        
        用于界面展示的友好名称
        """
        pass
    
    @property
    @abstractmethod
    def description(self) -> str:
        """
        工具描述
        
        详细描述工具的功能，供 LLM 理解何时应该使用此工具
        """
        pass
    
    @property
    def category(self) -> str:
        """
        工具分类
        
        默认为 general，子类可覆盖
        可选值: general, search, code, math, data, utility
        """
        return "general"
    
    @property
    @abstractmethod
    def parameters(self) -> List[ToolParameter]:
        """
        工具参数列表
        
        定义工具需要的输入参数
        """
        pass
    
    @abstractmethod
    async def execute(self, **kwargs) -> ToolResult:
        """
        执行工具
        
        Args:
            **kwargs: 工具参数
            
        Returns:
            ToolResult: 执行结果
        """
        pass
    
    def validate_parameters(self, **kwargs) -> Optional[str]:
        """
        验证参数
        
        Args:
            **kwargs: 待验证的参数
            
        Returns:
            错误信息，如果验证通过返回 None
        """
        for param in self.parameters:
            if param.required and param.name not in kwargs:
                return f"缺少必填参数: {param.name}"
            
            if param.name in kwargs:
                value = kwargs[param.name]
                # 类型检查（简单实现）
                if param.type == ToolParameterType.STRING and not isinstance(value, str):
                    return f"参数 {param.name} 应为字符串类型"
                elif param.type == ToolParameterType.INTEGER and not isinstance(value, int):
                    return f"参数 {param.name} 应为整数类型"
                elif param.type == ToolParameterType.NUMBER and not isinstance(value, (int, float)):
                    return f"参数 {param.name} 应为数字类型"
                elif param.type == ToolParameterType.BOOLEAN and not isinstance(value, bool):
                    return f"参数 {param.name} 应为布尔类型"
                
                # 枚举值检查
                if param.enum and value not in param.enum:
                    return f"参数 {param.name} 的值必须是 {param.enum} 之一"
        
        return None
    
    async def run(self, **kwargs) -> ToolResult:
        """
        运行工具（包含验证）
        
        Args:
            **kwargs: 工具参数
            
        Returns:
            ToolResult: 执行结果
        """
        # 参数验证
        error = self.validate_parameters(**kwargs)
        if error:
            logger.warning(f"工具 {self.name} 参数验证失败: {error}")
            return ToolResult.error_result(error)
        
        # 执行工具
        try:
            logger.info(f"执行工具: {self.name}, 参数: {kwargs}")
            result = await self.execute(**kwargs)
            logger.info(f"工具 {self.name} 执行完成: success={result.success}")
            return result
        except Exception as e:
            logger.error(f"工具 {self.name} 执行异常: {str(e)}")
            return ToolResult.error_result(str(e))
    
    def to_definition(self) -> ToolDefinition:
        """转换为工具定义"""
        return ToolDefinition(
            name=self.name,
            label=self.label,
            description=self.description,
            category=self.category,
            parameters=self.parameters
        )
    
    def to_openai_function(self) -> Dict[str, Any]:
        """转换为 OpenAI Function 格式"""
        return self.to_definition().to_openai_function()
    
    def __repr__(self) -> str:
        return f"<{self.__class__.__name__}(name={self.name})>"
    
    def __str__(self) -> str:
        return f"{self.label} ({self.name})"

