#!/usr/bin/python
# -*- coding: utf-8 -*-
# @version        : 1.0
# @Create Time    : 2025/01/08
# @File           : conversation.py
# @IDE            : PyCharm
# @desc           : 对话 Schema

from pydantic import BaseModel, ConfigDict, Field
from core.data_types import DatetimeStr
from typing import List, Optional, Dict


class ConversationBase(BaseModel):
    """对话基础模型"""
    title: str = Field(default="", description="对话标题")


class ConversationIn(ConversationBase):
    """创建对话（v2.0 升级版）"""
    app_id: int = Field(..., description="应用 ID")
    mode: str = Field(default="chat", description="对话模式：chat/agent/workflow/completion")
    from_source: str = Field(default="api", description="来源：api/console/web")
    from_end_user_id: Optional[str] = Field(None, description="终端用户标识")
    from_account_id: Optional[int] = Field(None, description="账户 ID")
    model_provider: Optional[str] = Field(None, description="模型提供商")
    model_id: Optional[str] = Field(None, description="模型 ID")
    override_model_configs: Optional[Dict] = Field(None, description="运行时覆盖配置")
    system_instruction: Optional[str] = Field(None, description="系统指令")
    inputs: Optional[Dict] = Field(default_factory=dict, description="用户输入参数")


class ConversationUpdate(BaseModel):
    """更新对话"""
    title: Optional[str] = None
    summary: Optional[str] = Field(None, description="AI 生成的对话摘要")
    is_pinned: Optional[int] = Field(None, description="是否置顶")
    is_deleted: Optional[int] = Field(None, description="是否已删除")


class ConversationSimpleOut(ConversationBase):
    """对话简单输出"""
    model_config = ConfigDict(from_attributes=True, protected_namespaces=())
    
    id: int
    uuid: str = Field(..., description="UUID 标识符")
    app_id: int = Field(..., description="应用 ID")
    user_id: int
    mode: str
    from_source: str
    status: str
    last_message_id: Optional[int]
    dialogue_count: int = Field(default=0, description="对话轮数")
    is_pinned: int = Field(default=0, description="是否置顶")
    create_datetime: DatetimeStr
    update_datetime: DatetimeStr


class ConversationOut(ConversationSimpleOut):
    """对话完整输出"""
    from_end_user_id: Optional[str] = None
    from_account_id: Optional[int] = None
    model_provider: Optional[str] = None
    model_id: Optional[str] = None
    summary: Optional[str] = None
    system_instruction: Optional[str] = None
    inputs: Optional[Dict] = None
    read_at: Optional[DatetimeStr] = None


class MessageBase(BaseModel):
    """消息基础模型"""
    conversation_id: int
    role: str = Field(..., description="角色：user/assistant/system/tool")
    content: str = Field(..., description="消息内容")
    meta_info: Optional[dict] = Field(None, description="元数据")


class MessageIn(MessageBase):
    """创建消息（v2.0 升级版）"""
    conversation_uuid: Optional[str] = Field(None, description="对话 UUID")
    workflow_run_id: Optional[str] = Field(None, description="工作流运行 ID")
    from_source: str = Field(default="api", description="来源：api/console/web")
    from_end_user_id: Optional[str] = Field(None, description="终端用户标识")
    from_account_id: Optional[int] = Field(None, description="账户 ID")
    model_provider: Optional[str] = Field(None, description="模型提供商")
    model_id: Optional[str] = Field(None, description="模型 ID")
    override_model_configs: Optional[Dict] = Field(None, description="运行时覆盖配置")
    agent_based: int = Field(default=0, description="是否基于 Agent")
    parent_message_id: Optional[str] = Field(None, description="父消息 ID")


class MessageOut(MessageBase):
    """消息输出（v2.0 升级版）"""
    model_config = ConfigDict(from_attributes=True, protected_namespaces=())
    
    id: int
    uuid: str = Field(..., description="UUID 标识符")
    conversation_uuid: str
    from_source: str
    status: str = Field(default="normal", description="状态：normal/stopped/error")
    error: Optional[str] = None
    
    # Token 和费用
    message_tokens: float = Field(default=0, description="输入 tokens")
    answer_tokens: float = Field(default=0, description="输出 tokens")
    message_price: float = Field(default=0, description="输入费用")
    answer_price: float = Field(default=0, description="输出费用")
    total_price: float = Field(default=0, description="总费用")
    currency: str = Field(default="USD", description="货币单位")
    
    # 性能指标
    provider_response_latency: float = Field(default=0, description="响应延迟（毫秒）")
    
    # 反馈
    feedback_rating: Optional[str] = None
    feedback_content: Optional[str] = None
    
    # Agent 相关
    agent_based: int = Field(default=0, description="是否基于 Agent")
    parent_message_id: Optional[str] = None
    
    # 兼容性
    token_count: Optional[int] = None
    model: Optional[str] = None
    
    create_datetime: DatetimeStr
    update_datetime: DatetimeStr


class MessageAgentThoughtOut(BaseModel):
    """Agent 思考输出"""
    model_config = ConfigDict(from_attributes=True, protected_namespaces=())
    
    id: int
    message_id: str
    position: int
    thought: Optional[str] = None
    tool: Optional[str] = None
    tool_input: Optional[Dict] = None
    observation: Optional[str] = None
    tool_invoke_latency: float = Field(default=0, description="工具调用延迟")
    prompt_tokens: int = Field(default=0, description="提示词 tokens")
    completion_tokens: int = Field(default=0, description="完成 tokens")
    files: Optional[List] = None
    create_datetime: DatetimeStr


class MessageFileOut(BaseModel):
    """消息文件输出"""
    model_config = ConfigDict(from_attributes=True, protected_namespaces=())
    
    id: int
    message_id: str
    conversation_id: str
    file_type: str
    file_name: str
    file_url: str
    file_size: int
    mime_type: Optional[str] = None
    created_by_role: str
    create_datetime: DatetimeStr


class MessageAnnotationOut(BaseModel):
    """消息注释输出"""
    model_config = ConfigDict(from_attributes=True, protected_namespaces=())
    
    id: int
    conversation_id: str
    message_id: str
    question: Optional[str] = None
    content: str
    hit_count: int = Field(default=0, description="命中次数")
    account_id: int
    create_datetime: DatetimeStr
    update_datetime: DatetimeStr


class MessageFeedbackIn(BaseModel):
    """消息反馈输入"""
    rating: str = Field(..., description="评级：like/dislike")
    content: Optional[str] = Field(None, description="反馈内容")


class MessageAnnotationIn(BaseModel):
    """消息注释输入"""
    question: Optional[str] = Field(None, description="原始问题")
    content: str = Field(..., description="注释内容（改进后的回答）")


