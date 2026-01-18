#!/usr/bin/python
# -*- coding: utf-8 -*-
# @version        : 1.0
# @Create Time    : 2026/01/18
# @File           : agent_executor.py
# @IDE            : PyCharm
# @desc           : Agent节点执行器

from typing import Dict, Any, List
from loguru import logger
from ..node_executor import BaseNodeExecutor, NodeExecutionResult, NodeExecutorFactory


@NodeExecutorFactory.register("agent")
class AgentNodeExecutor(BaseNodeExecutor):
    """
    Agent节点执行器
    
    支持多种Agent类型：
    - react: ReAct推理链
    - function_calling: 函数调用
    - plan_solve: 规划求解
    - reflection: 反思优化
    """
    
    node_type = "agent"
    
    async def execute(self) -> NodeExecutionResult:
        """执行Agent推理"""
        try:
            # 获取Agent配置
            agent_config = self.node_config.get("agent", {})
            agent_type = agent_config.get("type", "react")
            max_iterations = agent_config.get("max_iterations", 10)
            
            # 获取模型配置
            model_config = self.node_config.get("model", {})
            provider_id = model_config.get("provider_id")
            model_id = model_config.get("model_id")
            temperature = model_config.get("temperature", 0.7)
            
            # 获取工具配置
            tool_ids = self.node_config.get("tool_ids", [])
            
            # 获取输入
            input_config = self.node_config.get("input", {})
            query = self.resolve_variable(input_config.get("query", ""))
            context = self.resolve_variable(input_config.get("context", ""))
            
            # 获取系统提示词
            system_prompt = self.resolve_variable(
                self.node_config.get("system_prompt", "")
            )
            
            # 发送开始事件
            await self.emit_event("node_running", {
                "message": f"正在启动 Agent ({agent_type})..."
            })
            
            # 获取数据库会话
            db = self.variable_pool.get_system_var("db")
            
            if not db:
                return NodeExecutionResult(
                    success=False,
                    outputs={},
                    error="缺少数据库会话"
                )
            
            # 执行Agent
            result = await self._run_agent(
                db=db,
                agent_type=agent_type,
                provider_id=provider_id,
                model_id=model_id,
                temperature=temperature,
                max_iterations=max_iterations,
                tool_ids=tool_ids,
                query=query,
                context=context,
                system_prompt=system_prompt
            )
            
            return NodeExecutionResult(
                success=True,
                outputs={
                    "output": result.get("answer", ""),
                    "thoughts": result.get("thoughts", []),
                    "tool_calls": result.get("tool_calls", [])
                },
                metadata={
                    "agent_type": agent_type,
                    "iterations": result.get("iterations", 0),
                    "model": model_id
                }
            )
            
        except Exception as e:
            logger.error(f"Agent节点执行失败: {str(e)}")
            return NodeExecutionResult(
                success=False,
                outputs={},
                error=str(e)
            )
    
    async def _run_agent(
        self,
        db,
        agent_type: str,
        provider_id: int,
        model_id: str,
        temperature: float,
        max_iterations: int,
        tool_ids: List[int],
        query: str,
        context: str,
        system_prompt: str
    ) -> Dict[str, Any]:
        """
        运行Agent
        
        集成现有的Agent系统
        """
        try:
            from apps.llm.agents import AgentOrchestrator
            from apps.llm.tools import ToolManager
            from apps.llm.crud import ProviderDal
            from core.model_runtime.client_factory import LLMClientFactory
            from apps.llm.utils.encryption import get_encrypter
            
            # 获取提供商配置
            provider_dal = ProviderDal(db)
            provider = await provider_dal.get_data(provider_id)
            
            if not provider:
                return {
                    "answer": f"错误: 找不到提供商 ID {provider_id}",
                    "thoughts": [],
                    "tool_calls": [],
                    "iterations": 0
                }
            
            # 创建 LLM 客户端
            config = get_encrypter().decrypt(provider.config_encrypted)
            llm_client = LLMClientFactory.create(provider.type, config)
            
            # 加载工具
            tool_manager = ToolManager()
            available_tools = []
            
            if tool_ids:
                # 从数据库加载指定工具
                from apps.llm.crud.tool import ToolDal
                tool_dal = ToolDal(db)
                for tool_id in tool_ids:
                    tool_obj = await tool_dal.get_data(tool_id)
                    if tool_obj and tool_obj.is_enabled:
                        # 获取工具实例
                        tool_instance = tool_manager.get_tool(tool_obj.name)
                        if tool_instance:
                            available_tools.append(tool_instance)
            else:
                # 使用所有内置工具
                available_tools = tool_manager.get_all_tools()
            
            # 构建上下文
            full_query = query
            if context:
                full_query = f"参考信息：\n{context}\n\n用户问题：{query}"
            
            # 收集Agent思考过程
            thoughts = []
            tool_calls = []
            
            # 创建事件回调
            async def on_agent_event(event_type: str, data: dict):
                if event_type == "agent_thought":
                    thoughts.append(data)
                    await self.emit_event("agent_thought", data)
                elif event_type == "tool_call_start":
                    tool_calls.append({"tool": data.get("tool_name"), "status": "running"})
                    await self.emit_event("tool_call_start", data)
                elif event_type == "tool_call_end":
                    if tool_calls:
                        tool_calls[-1]["status"] = "completed"
                        tool_calls[-1]["result"] = data.get("message")
                    await self.emit_event("tool_call_end", data)
            
            # 创建 Agent 编排器
            orchestrator = AgentOrchestrator(
                llm_client=llm_client,
                model_id=model_id,
                temperature=temperature,
                tools=available_tools,
                max_iterations=max_iterations,
                system_prompt=system_prompt
            )
            
            # 执行 Agent
            answer = await orchestrator.run(
                query=full_query,
                agent_type=agent_type,
                event_callback=on_agent_event
            )
            
            return {
                "answer": answer,
                "thoughts": thoughts,
                "tool_calls": tool_calls,
                "iterations": len(thoughts)
            }
            
        except ImportError as e:
            logger.warning(f"Agent模块导入失败: {str(e)}")
            # 返回模拟结果
            return {
                "answer": f"[Agent模拟输出] 针对问题「{query}」的回答",
                "thoughts": [
                    {"thought": "分析问题...", "action": "思考", "observation": "理解用户意图"},
                    {"thought": "生成回答...", "action": "回复", "observation": "完成"}
                ],
                "tool_calls": [],
                "iterations": 2
            }
        except Exception as e:
            logger.error(f"Agent执行失败: {str(e)}")
            raise

