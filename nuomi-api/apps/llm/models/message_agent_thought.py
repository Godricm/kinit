#!/usr/bin/python
# -*- coding: utf-8 -*-
# @version        : 1.0
# @Create Time    : 2026/01/11
# @File           : message_agent_thought.py
# @IDE            : PyCharm
# @desc           : Agent 思考链模型

from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy import String, Integer, ForeignKey, Index, Text, JSON, Float
from db.db_base import BaseModel


class MessageAgentThought(BaseModel):
    """
    Agent 思考链表
    用于记录 Agent 的思考过程、工具调用和观察结果
    """
    __tablename__ = "message_agent_thoughts"
    __table_args__ = (
        Index('idx_agent_thought_message_id', 'message_id'),
        Index('idx_agent_thought_message_chain_id', 'message_id', 'message_chain_id'),
        Index('idx_agent_thought_created', 'create_datetime'),
        {'comment': 'Agent 思考链表'}
    )

    # ==================== 核心字段 ====================
    message_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("messages.uuid", ondelete='CASCADE'),
        nullable=False,
        comment='消息 UUID'
    )
    
    message_chain_id: Mapped[str | None] = mapped_column(
        String(36),
        comment='消息链 ID（用于关联多个思考步骤）'
    )
    
    position: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        comment='位置（思考链中的序号）'
    )
    
    # Agent 思考内容
    thought: Mapped[str | None] = mapped_column(
        Text,
        comment='Agent 的思考内容'
    )
    
    # 工具调用
    tool: Mapped[str | None] = mapped_column(
        String(255),
        comment='调用的工具名称'
    )
    tool_input: Mapped[dict | None] = mapped_column(
        JSON,
        comment='工具输入参数（JSON格式）'
    )
    
    # 观察结果
    observation: Mapped[str | None] = mapped_column(
        Text,
        comment='观察结果（工具返回的结果）'
    )
    
    # Token 统计
    tool_invoke_tokens: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        server_default='0',
        comment='工具调用消耗的 tokens'
    )
    
    # 性能指标
    tool_invoke_latency: Mapped[float] = mapped_column(
        Float,
        nullable=False,
        server_default='0',
        comment='工具调用延迟（毫秒）'
    )
    
    # 提示词
    prompt: Mapped[str | None] = mapped_column(
        Text,
        comment='完整的提示词（包含思考、工具、观察）'
    )
    prompt_tokens: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        server_default='0',
        comment='提示词 tokens 数量'
    )
    
    # 完成信息
    completion: Mapped[str | None] = mapped_column(
        Text,
        comment='LLM 的完整响应'
    )
    completion_tokens: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        server_default='0',
        comment='完成 tokens 数量'
    )
    
    # 文件列表
    files: Mapped[list | None] = mapped_column(
        JSON,
        comment='思考链涉及的文件列表（JSON格式）'
    )
    
    # ==================== 关系 ====================
    message: Mapped["Message"] = relationship(
        back_populates="agent_thoughts"
    )
    
    def __repr__(self) -> str:
        return f"<MessageAgentThought(id={self.id}, message_id={self.message_id}, position={self.position})>"
    
    def __str__(self) -> str:
        preview = self.thought[:50] + "..." if self.thought and len(self.thought) > 50 else (self.thought or "")
        return f"AgentThought[{self.position}]: {preview}"

