#!/usr/bin/python
# -*- coding: utf-8 -*-
# @version        : 1.0
# @Create Time    : 2026/01/18
# @File           : base_runner.py
# @IDE            : PyCharm
# @desc           : Agent Runner 基类

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Dict, Any, List, Optional, AsyncIterator
from enum import Enum
import uuid

from pydantic import BaseModel, Field
from loguru import logger


class AgentType(str, Enum):
    """Agent 类型"""
    REACT = "react"
    FUNCTION_CALLING = "function_calling"
    PLAN_SOLVE = "plan_solve"
    REFLECTION = "reflection"


class StepType(str, Enum):
    """步骤类型"""
    THOUGHT = "thought"       # 思考
    ACTION = "action"         # 行动（工具调用）
    OBSERVATION = "observation"  # 观察（工具结果）
    PLAN = "plan"            # 规划
    REFLECT = "reflect"      # 反思
    FINAL = "final"          # 最终答案


@dataclass
class AgentConfig:
    """Agent 配置"""
    agent_type: AgentType = AgentType.REACT
    max_iterations: int = 10  # 最大迭代次数
    max_execution_time: int = 120  # 最大执行时间（秒）
    tools: List[str] = field(default_factory=list)  # 启用的工具列表
    enable_reflection: bool = False  # 是否启用反思
    temperature: float = 0.7
    model: str = None
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "agent_type": self.agent_type.value,
            "max_iterations": self.max_iterations,
            "max_execution_time": self.max_execution_time,
            "tools": self.tools,
            "enable_reflection": self.enable_reflection,
            "temperature": self.temperature,
            "model": self.model
        }


@dataclass
class AgentThought:
    """Agent 思考记录"""
    thought_id: str
    message_id: str
    conversation_id: str
    position: int  # 思考顺序
    thought: str  # 思考内容
    tool_name: Optional[str] = None
    tool_input: Optional[Dict[str, Any]] = None
    observation: Optional[str] = None
    step_type: StepType = StepType.THOUGHT
    iteration: int = 1
    latency_ms: float = 0
    tokens_used: int = 0
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "thought_id": self.thought_id,
            "message_id": self.message_id,
            "conversation_id": self.conversation_id,
            "position": self.position,
            "thought": self.thought,
            "tool_name": self.tool_name,
            "tool_input": self.tool_input,
            "observation": self.observation,
            "step_type": self.step_type.value,
            "iteration": self.iteration,
            "latency_ms": self.latency_ms,
            "tokens_used": self.tokens_used
        }


class AgentState:
    """Agent 运行状态"""
    
    def __init__(
        self,
        conversation_id: str,
        message_id: str,
        query: str
    ):
        self.conversation_id = conversation_id
        self.message_id = message_id
        self.query = query
        self.thoughts: List[AgentThought] = []
        self.messages: List[Dict[str, str]] = []  # LLM 消息历史
        self.current_iteration = 0
        self.is_completed = False
        self.final_answer: Optional[str] = None
        self.error: Optional[str] = None
        self.total_tokens = 0
        self.total_latency_ms = 0
    
    def add_thought(self, thought: AgentThought) -> None:
        """添加思考记录"""
        thought.position = len(self.thoughts)
        self.thoughts.append(thought)
        self.total_latency_ms += thought.latency_ms
        self.total_tokens += thought.tokens_used
    
    def get_last_thought(self) -> Optional[AgentThought]:
        """获取最后一条思考"""
        return self.thoughts[-1] if self.thoughts else None
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "conversation_id": self.conversation_id,
            "message_id": self.message_id,
            "query": self.query,
            "thoughts": [t.to_dict() for t in self.thoughts],
            "current_iteration": self.current_iteration,
            "is_completed": self.is_completed,
            "final_answer": self.final_answer,
            "error": self.error,
            "total_tokens": self.total_tokens,
            "total_latency_ms": self.total_latency_ms
        }


class StreamEvent(BaseModel):
    """流式事件"""
    event: str = Field(..., description="事件类型")
    data: Dict[str, Any] = Field(default_factory=dict, description="事件数据")
    
    @classmethod
    def agent_thought(
        cls,
        thought: AgentThought
    ) -> "StreamEvent":
        """创建 Agent 思考事件"""
        return cls(
            event="agent_thought",
            data=thought.to_dict()
        )
    
    @classmethod
    def tool_call_start(
        cls,
        tool_name: str,
        tool_input: Dict[str, Any],
        message_id: str
    ) -> "StreamEvent":
        """创建工具调用开始事件"""
        return cls(
            event="tool_call_start",
            data={
                "tool_name": tool_name,
                "tool_input": tool_input,
                "message_id": message_id
            }
        )
    
    @classmethod
    def tool_call_end(
        cls,
        tool_name: str,
        tool_output: str,
        message_id: str,
        success: bool = True
    ) -> "StreamEvent":
        """创建工具调用结束事件"""
        return cls(
            event="tool_call_end",
            data={
                "tool_name": tool_name,
                "tool_output": tool_output,
                "message_id": message_id,
                "success": success
            }
        )
    
    @classmethod
    def message_chunk(
        cls,
        content: str,
        message_id: str,
        is_final: bool = False
    ) -> "StreamEvent":
        """创建消息块事件"""
        return cls(
            event="message",
            data={
                "content": content,
                "message_id": message_id,
                "is_final": is_final
            }
        )
    
    @classmethod
    def error(cls, error: str, message_id: str) -> "StreamEvent":
        """创建错误事件"""
        return cls(
            event="error",
            data={
                "error": error,
                "message_id": message_id
            }
        )
    
    @classmethod
    def done(cls, message_id: str, state: AgentState) -> "StreamEvent":
        """创建完成事件"""
        return cls(
            event="done",
            data={
                "message_id": message_id,
                "total_iterations": state.current_iteration,
                "total_tokens": state.total_tokens,
                "total_latency_ms": state.total_latency_ms
            }
        )


class BaseAgentRunner(ABC):
    """
    Agent Runner 抽象基类
    
    所有 Agent 实现必须继承此类
    """
    
    def __init__(
        self,
        llm_client,
        tool_manager,
        config: AgentConfig = None
    ):
        """
        初始化 Agent Runner
        
        Args:
            llm_client: LLM 客户端
            tool_manager: 工具管理器
            config: Agent 配置
        """
        self.llm_client = llm_client
        self.tool_manager = tool_manager
        self.config = config or AgentConfig()
        
        # 设置启用的工具
        if self.config.tools:
            self.tool_manager.set_enabled_tools(self.config.tools)
    
    @property
    @abstractmethod
    def agent_type(self) -> AgentType:
        """Agent 类型"""
        pass
    
    @abstractmethod
    async def run(
        self,
        query: str,
        conversation_id: str,
        message_id: str,
        conversation_history: List[Dict[str, str]] = None
    ) -> AsyncIterator[StreamEvent]:
        """
        运行 Agent
        
        Args:
            query: 用户查询
            conversation_id: 会话 ID
            message_id: 消息 ID
            conversation_history: 对话历史
            
        Yields:
            StreamEvent: 流式事件
        """
        pass
    
    def create_state(
        self,
        query: str,
        conversation_id: str,
        message_id: str
    ) -> AgentState:
        """创建 Agent 状态"""
        return AgentState(
            conversation_id=conversation_id,
            message_id=message_id,
            query=query
        )
    
    def create_thought(
        self,
        state: AgentState,
        thought: str,
        step_type: StepType = StepType.THOUGHT,
        tool_name: str = None,
        tool_input: Dict[str, Any] = None,
        observation: str = None,
        latency_ms: float = 0,
        tokens_used: int = 0
    ) -> AgentThought:
        """创建思考记录"""
        return AgentThought(
            thought_id=str(uuid.uuid4()),
            message_id=state.message_id,
            conversation_id=state.conversation_id,
            position=len(state.thoughts),
            thought=thought,
            tool_name=tool_name,
            tool_input=tool_input,
            observation=observation,
            step_type=step_type,
            iteration=state.current_iteration,
            latency_ms=latency_ms,
            tokens_used=tokens_used
        )
    
    def should_stop(self, state: AgentState) -> bool:
        """检查是否应该停止"""
        if state.is_completed:
            return True
        if state.error:
            return True
        if state.current_iteration >= self.config.max_iterations:
            logger.warning(f"Agent 达到最大迭代次数: {self.config.max_iterations}")
            return True
        return False
    
    async def invoke_tool(
        self,
        tool_name: str,
        parameters: Dict[str, Any],
        state: AgentState
    ) -> str:
        """
        调用工具
        
        Args:
            tool_name: 工具名称
            parameters: 工具参数
            state: Agent 状态
            
        Returns:
            工具执行结果
        """
        result = await self.tool_manager.invoke(
            tool_name=tool_name,
            trace_id=state.message_id,
            **parameters
        )
        return result.output

