#!/usr/bin/python
# -*- coding: utf-8 -*-
# @version        : 1.0
# @Create Time    : 2026/01/18
# @File           : orchestrator.py
# @IDE            : PyCharm
# @desc           : Agent 编排器

from typing import Dict, Any, List, Optional, AsyncIterator
from loguru import logger

from .base_runner import (
    BaseAgentRunner, AgentType, AgentConfig, StreamEvent
)
from .react_runner import ReActAgentRunner
from .function_calling_runner import FunctionCallingRunner
from .plan_solve_runner import PlanSolveAgentRunner
from .reflection_runner import ReflectionAgentRunner
from ..tools.manager import ToolManager


class AgentOrchestrator:
    """
    Agent 编排器
    
    负责：
    1. 根据配置选择合适的 Agent Runner
    2. 管理 Agent 生命周期
    3. 统一处理 Agent 执行结果
    """
    
    # 注册的 Agent Runner 类
    RUNNERS = {
        AgentType.REACT: ReActAgentRunner,
        AgentType.FUNCTION_CALLING: FunctionCallingRunner,
        AgentType.PLAN_SOLVE: PlanSolveAgentRunner,
        AgentType.REFLECTION: ReflectionAgentRunner,
    }
    
    def __init__(
        self,
        llm_client,
        tool_manager: ToolManager = None
    ):
        """
        初始化编排器
        
        Args:
            llm_client: LLM 客户端
            tool_manager: 工具管理器，如果不传则创建新的
        """
        self.llm_client = llm_client
        self.tool_manager = tool_manager or ToolManager()
        
        # 确保加载内置工具
        self.tool_manager.load_builtin_tools()
    
    def get_runner(
        self,
        config: AgentConfig = None
    ) -> BaseAgentRunner:
        """
        获取 Agent Runner
        
        Args:
            config: Agent 配置
            
        Returns:
            对应的 Agent Runner 实例
        """
        config = config or AgentConfig()
        
        runner_class = self.RUNNERS.get(config.agent_type)
        if not runner_class:
            logger.warning(f"未知的 Agent 类型: {config.agent_type}，使用默认 ReAct")
            runner_class = ReActAgentRunner
        
        return runner_class(
            llm_client=self.llm_client,
            tool_manager=self.tool_manager,
            config=config
        )
    
    async def run(
        self,
        query: str,
        conversation_id: str,
        message_id: str,
        conversation_history: List[Dict[str, str]] = None,
        config: AgentConfig = None
    ) -> AsyncIterator[StreamEvent]:
        """
        运行 Agent
        
        Args:
            query: 用户查询
            conversation_id: 会话 ID
            message_id: 消息 ID
            conversation_history: 对话历史
            config: Agent 配置
            
        Yields:
            StreamEvent: 流式事件
        """
        runner = self.get_runner(config)
        
        logger.info(
            f"启动 Agent: type={runner.agent_type.value}, "
            f"conversation_id={conversation_id}, "
            f"query={query[:50]}..."
        )
        
        async for event in runner.run(
            query=query,
            conversation_id=conversation_id,
            message_id=message_id,
            conversation_history=conversation_history
        ):
            yield event
    
    async def run_simple(
        self,
        query: str,
        conversation_id: str = None,
        message_id: str = None,
        agent_type: AgentType = AgentType.REACT,
        tools: List[str] = None,
        max_iterations: int = 10
    ) -> Dict[str, Any]:
        """
        简单运行 Agent（非流式，返回最终结果）
        
        Args:
            query: 用户查询
            conversation_id: 会话 ID
            message_id: 消息 ID
            agent_type: Agent 类型
            tools: 启用的工具列表
            max_iterations: 最大迭代次数
            
        Returns:
            执行结果
        """
        import uuid
        
        conversation_id = conversation_id or str(uuid.uuid4())
        message_id = message_id or str(uuid.uuid4())
        
        config = AgentConfig(
            agent_type=agent_type,
            tools=tools or [],
            max_iterations=max_iterations
        )
        
        thoughts = []
        final_answer = None
        error = None
        
        async for event in self.run(
            query=query,
            conversation_id=conversation_id,
            message_id=message_id,
            config=config
        ):
            if event.event == "agent_thought":
                thoughts.append(event.data)
            elif event.event == "message":
                if event.data.get("is_final"):
                    final_answer = event.data.get("content")
            elif event.event == "error":
                error = event.data.get("error")
            elif event.event == "done":
                pass
        
        return {
            "success": error is None,
            "answer": final_answer,
            "thoughts": thoughts,
            "error": error,
            "conversation_id": conversation_id,
            "message_id": message_id
        }
    
    @classmethod
    def get_available_agent_types(cls) -> List[Dict[str, str]]:
        """获取可用的 Agent 类型"""
        return [
            {
                "value": AgentType.REACT.value,
                "label": "ReAct",
                "description": "推理+行动交替循环，适用于需要多步推理的通用任务"
            },
            {
                "value": AgentType.FUNCTION_CALLING.value,
                "label": "Function Calling",
                "description": "使用 OpenAI 函数调用机制，适用于结构化工具调用"
            },
            {
                "value": AgentType.PLAN_SOLVE.value,
                "label": "Plan and Solve",
                "description": "先规划后执行，适用于需要整体规划的复杂任务"
            },
            {
                "value": AgentType.REFLECTION.value,
                "label": "Reflection",
                "description": "自我反思和改进，适用于需要高质量输出的任务"
            }
        ]


# 便捷函数
async def run_agent(
    query: str,
    llm_client,
    agent_type: AgentType = AgentType.REACT,
    tools: List[str] = None,
    **kwargs
) -> Dict[str, Any]:
    """
    便捷函数：运行 Agent
    
    Args:
        query: 用户查询
        llm_client: LLM 客户端
        agent_type: Agent 类型
        tools: 启用的工具
        **kwargs: 其他参数
        
    Returns:
        执行结果
    """
    orchestrator = AgentOrchestrator(llm_client)
    return await orchestrator.run_simple(
        query=query,
        agent_type=agent_type,
        tools=tools,
        **kwargs
    )

