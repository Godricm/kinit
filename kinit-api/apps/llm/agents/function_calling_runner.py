#!/usr/bin/python
# -*- coding: utf-8 -*-
# @version        : 1.0
# @Create Time    : 2026/01/18
# @File           : function_calling_runner.py
# @IDE            : PyCharm
# @desc           : Function Calling Agent Runner

import time
import json
from typing import Dict, Any, List, Optional, AsyncIterator
from loguru import logger

from .base_runner import (
    BaseAgentRunner, AgentType, AgentConfig, AgentState, AgentThought,
    StreamEvent, StepType
)


class FunctionCallingRunner(BaseAgentRunner):
    """
    Function Calling Agent Runner
    
    使用 OpenAI Function Calling 机制:
    1. 将工具定义转换为 OpenAI Function 格式
    2. LLM 返回要调用的函数及参数
    3. 执行函数并将结果返回给 LLM
    4. LLM 根据结果生成最终回答
    """
    
    @property
    def agent_type(self) -> AgentType:
        return AgentType.FUNCTION_CALLING
    
    async def run(
        self,
        query: str,
        conversation_id: str,
        message_id: str,
        conversation_history: List[Dict[str, str]] = None
    ) -> AsyncIterator[StreamEvent]:
        """执行 Function Calling 循环"""
        
        # 创建状态
        state = self.create_state(query, conversation_id, message_id)
        
        # 获取工具定义
        functions = self.tool_manager.get_openai_functions()
        
        # 初始化消息历史
        state.messages = [
            {"role": "system", "content": self._build_system_prompt()}
        ]
        
        # 添加对话历史
        if conversation_history:
            state.messages.extend(conversation_history)
        
        # 添加用户查询
        state.messages.append({"role": "user", "content": query})
        
        # Function Calling 循环
        while not self.should_stop(state):
            state.current_iteration += 1
            
            try:
                # 调用 LLM（带 function calling）
                start_time = time.time()
                response = await self._call_llm_with_functions(
                    state.messages,
                    functions
                )
                latency_ms = (time.time() - start_time) * 1000
                
                # 检查是否需要调用函数
                if response.get("function_call") or response.get("tool_calls"):
                    # 处理函数调用
                    tool_calls = response.get("tool_calls", [])
                    if response.get("function_call"):
                        # 旧版本格式
                        tool_calls = [{
                            "id": "call_" + str(state.current_iteration),
                            "function": response["function_call"]
                        }]
                    
                    # 处理每个函数调用
                    for tool_call in tool_calls:
                        func = tool_call.get("function", {})
                        tool_name = func.get("name", "")
                        tool_args_str = func.get("arguments", "{}")
                        
                        try:
                            tool_args = json.loads(tool_args_str)
                        except json.JSONDecodeError:
                            tool_args = {}
                        
                        # 创建思考记录
                        thought = self.create_thought(
                            state=state,
                            thought=f"调用工具: {tool_name}",
                            step_type=StepType.ACTION,
                            tool_name=tool_name,
                            tool_input=tool_args,
                            latency_ms=latency_ms
                        )
                        state.add_thought(thought)
                        yield StreamEvent.agent_thought(thought)
                        
                        # 发送工具调用开始事件
                        yield StreamEvent.tool_call_start(
                            tool_name=tool_name,
                            tool_input=tool_args,
                            message_id=message_id
                        )
                        
                        # 执行工具
                        observation = await self.invoke_tool(
                            tool_name=tool_name,
                            parameters=tool_args,
                            state=state
                        )
                        
                        # 发送工具调用结束事件
                        yield StreamEvent.tool_call_end(
                            tool_name=tool_name,
                            tool_output=observation,
                            message_id=message_id
                        )
                        
                        # 创建观察记录
                        obs_thought = self.create_thought(
                            state=state,
                            thought=observation,
                            step_type=StepType.OBSERVATION,
                            tool_name=tool_name,
                            observation=observation
                        )
                        state.add_thought(obs_thought)
                        
                        # 添加助手消息和工具结果到历史
                        state.messages.append({
                            "role": "assistant",
                            "content": None,
                            "tool_calls": [{
                                "id": tool_call.get("id", f"call_{state.current_iteration}"),
                                "type": "function",
                                "function": {
                                    "name": tool_name,
                                    "arguments": json.dumps(tool_args, ensure_ascii=False)
                                }
                            }]
                        })
                        state.messages.append({
                            "role": "tool",
                            "tool_call_id": tool_call.get("id", f"call_{state.current_iteration}"),
                            "content": observation
                        })
                
                else:
                    # 没有函数调用，生成最终回答
                    content = response.get("content", "")
                    
                    # 创建最终思考记录
                    thought = self.create_thought(
                        state=state,
                        thought="生成最终答案",
                        step_type=StepType.FINAL,
                        latency_ms=latency_ms
                    )
                    state.add_thought(thought)
                    
                    state.is_completed = True
                    state.final_answer = content
                    
                    yield StreamEvent.message_chunk(
                        content=content,
                        message_id=message_id,
                        is_final=True
                    )
                    break
                    
            except Exception as e:
                logger.error(f"Function Calling 迭代出错: {str(e)}")
                state.error = str(e)
                yield StreamEvent.error(str(e), message_id)
                break
        
        # 检查是否因为达到最大迭代次数而停止
        if not state.is_completed and not state.error:
            # 强制生成最终答案
            final_answer = await self._generate_final_answer(state)
            state.final_answer = final_answer
            state.is_completed = True
            
            yield StreamEvent.message_chunk(
                content=final_answer,
                message_id=message_id,
                is_final=True
            )
        
        # 发送完成事件
        yield StreamEvent.done(message_id, state)
    
    def _build_system_prompt(self) -> str:
        """构建系统提示"""
        return """你是一个有用的 AI 助手，可以使用各种工具来帮助回答问题。

当你需要执行特定操作或获取信息时，请使用提供的工具。
如果工具返回了有用的信息，请基于这些信息给出准确的回答。
如果不需要使用工具，直接回答用户的问题。

始终保持友好、准确、有帮助的态度。"""
    
    async def _call_llm_with_functions(
        self,
        messages: List[Dict[str, Any]],
        functions: List[Dict[str, Any]]
    ) -> Dict[str, Any]:
        """调用 LLM（带 function calling）"""
        response = await self.llm_client.chat_completion_with_functions(
            messages=messages,
            functions=functions,
            temperature=self.config.temperature,
            model=self.config.model
        )
        return response
    
    async def _generate_final_answer(self, state: AgentState) -> str:
        """生成最终答案"""
        summary_prompt = f"""根据以下工具调用结果，请给出最终答案：

问题：{state.query}

工具调用过程：
"""
        for thought in state.thoughts:
            if thought.step_type == StepType.ACTION:
                summary_prompt += f"- 调用 {thought.tool_name}: {thought.tool_input}\n"
            elif thought.step_type == StepType.OBSERVATION:
                summary_prompt += f"  结果: {thought.observation}\n"
        
        summary_prompt += "\n请给出最终答案："
        
        messages = [
            {"role": "system", "content": "你是一个有用的 AI 助手，请根据工具调用结果给出最终答案。"},
            {"role": "user", "content": summary_prompt}
        ]
        
        response = await self.llm_client.chat_completion(
            messages=messages,
            temperature=self.config.temperature,
            model=self.config.model
        )
        return response

