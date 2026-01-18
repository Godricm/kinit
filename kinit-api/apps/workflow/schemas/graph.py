#!/usr/bin/python
# -*- coding: utf-8 -*-
# @version        : 1.0
# @Create Time    : 2026/01/18
# @File           : graph.py
# @IDE            : PyCharm
# @desc           : 工作流图结构 Schemas

from pydantic import BaseModel, Field
from typing import Optional, Dict, Any, List
from enum import Enum


class NodeType(str, Enum):
    """节点类型"""
    START = "start"                         # 开始节点
    END = "end"                             # 结束节点
    LLM = "llm"                             # LLM调用
    CODE = "code"                           # 代码执行
    TOOL = "tool"                           # 工具调用
    HTTP = "http"                           # HTTP请求
    IF_ELSE = "if_else"                     # 条件分支
    LOOP = "loop"                           # 循环
    PARALLEL = "parallel"                   # 并行
    TEMPLATE = "template"                   # 模板转换
    KNOWLEDGE_RETRIEVAL = "knowledge_retrieval"  # 知识库检索
    VARIABLE_ASSIGNER = "variable_assigner"      # 变量赋值
    QUESTION_CLASSIFIER = "question_classifier"  # 问题分类
    SUB_WORKFLOW = "sub_workflow"           # 子工作流


class Position(BaseModel):
    """节点位置"""
    x: float = Field(..., description="X坐标")
    y: float = Field(..., description="Y坐标")


class NodeVariable(BaseModel):
    """节点变量定义"""
    name: str = Field(..., description="变量名")
    type: str = Field("string", description="类型: string/number/boolean/array/object")
    required: bool = Field(False, description="是否必需")
    default: Optional[Any] = Field(None, description="默认值")
    description: Optional[str] = Field(None, description="描述")


class NodeSchema(BaseModel):
    """节点定义"""
    id: str = Field(..., description="节点ID")
    type: NodeType = Field(..., description="节点类型")
    position: Position = Field(..., description="节点位置")
    data: Dict[str, Any] = Field(default_factory=dict, description="节点配置数据")


class EdgeSchema(BaseModel):
    """边定义"""
    id: str = Field(..., description="边ID")
    source: str = Field(..., description="源节点ID")
    target: str = Field(..., description="目标节点ID")
    sourceHandle: Optional[str] = Field(None, description="源节点输出句柄")
    targetHandle: Optional[str] = Field(None, description="目标节点输入句柄")


class Viewport(BaseModel):
    """画布视口"""
    x: float = Field(0, description="X偏移")
    y: float = Field(0, description="Y偏移")
    zoom: float = Field(1, description="缩放比例")


class GraphSchema(BaseModel):
    """图结构定义"""
    nodes: List[NodeSchema] = Field(default_factory=list, description="节点列表")
    edges: List[EdgeSchema] = Field(default_factory=list, description="边列表")
    viewport: Optional[Viewport] = Field(None, description="视口")


# ========== 节点配置 Schemas ==========

class StartNodeData(BaseModel):
    """开始节点配置"""
    title: str = Field("开始", description="节点标题")
    variables: List[NodeVariable] = Field(default_factory=list, description="输入变量定义")


class EndNodeData(BaseModel):
    """结束节点配置"""
    title: str = Field("结束", description="节点标题")
    outputs: List[Dict[str, Any]] = Field(default_factory=list, description="输出变量映射")


class LLMNodeData(BaseModel):
    """LLM节点配置"""
    title: str = Field("LLM", description="节点标题")
    model: Dict[str, Any] = Field(..., description="模型配置")
    prompt_template: Dict[str, Any] = Field(..., description="提示词模板")
    memory: Optional[Dict[str, Any]] = Field(None, description="记忆配置")
    context: Optional[Dict[str, Any]] = Field(None, description="上下文配置")


class CodeNodeData(BaseModel):
    """代码节点配置"""
    title: str = Field("代码", description="节点标题")
    language: str = Field("python", description="编程语言")
    code: str = Field(..., description="代码内容")
    variables: List[str] = Field(default_factory=list, description="输入变量")
    outputs: List[str] = Field(default_factory=list, description="输出变量")


class ToolNodeData(BaseModel):
    """工具节点配置"""
    title: str = Field("工具", description="节点标题")
    tool_id: int = Field(..., description="工具ID")
    tool_name: str = Field(..., description="工具名称")
    parameters: Dict[str, Any] = Field(default_factory=dict, description="参数映射")


class HttpNodeData(BaseModel):
    """HTTP节点配置"""
    title: str = Field("HTTP请求", description="节点标题")
    method: str = Field("GET", description="HTTP方法")
    url: str = Field(..., description="请求URL")
    headers: Optional[Dict[str, str]] = Field(None, description="请求头")
    body: Optional[Dict[str, Any]] = Field(None, description="请求体")
    timeout: int = Field(30, description="超时时间(秒)")


class IfElseNodeData(BaseModel):
    """条件节点配置"""
    title: str = Field("条件", description="节点标题")
    conditions: List[Dict[str, Any]] = Field(..., description="条件列表")
    cases: List[Dict[str, Any]] = Field(..., description="分支列表")


class LoopNodeData(BaseModel):
    """循环节点配置"""
    title: str = Field("循环", description="节点标题")
    loop_type: str = Field("foreach", description="循环类型: foreach/while/times")
    iterator_variable: Optional[str] = Field(None, description="迭代变量")
    max_iterations: int = Field(100, description="最大迭代次数")
    parallel_mode: bool = Field(False, description="并行模式")


class KnowledgeRetrievalNodeData(BaseModel):
    """知识库检索节点配置"""
    title: str = Field("知识库检索", description="节点标题")
    dataset_ids: List[int] = Field(..., description="知识库ID列表")
    query_variable: str = Field(..., description="查询变量")
    top_k: int = Field(4, description="检索数量")
    score_threshold: float = Field(0.7, description="相似度阈值")

