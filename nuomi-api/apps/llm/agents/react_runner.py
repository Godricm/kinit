#!/usr/bin/python
# -*- coding: utf-8 -*-
# @version        : 1.0
# @Create Time    : 2026/01/18
# @File           : react_runner.py
# @IDE            : PyCharm
# @desc           : ReAct Agent Runner

import re
import time
import json
from typing import Dict, Any, List, Optional, AsyncIterator
from loguru import logger

from .base_runner import (
    BaseAgentRunner, AgentType, AgentConfig, AgentState, AgentThought,
    StreamEvent, StepType
)


class ReActAgentRunner(BaseAgentRunner):
    """
    ReAct Agent Runner
    
    实现 ReAct (Reason + Act) 范式:
    1. Thought（思考）：分析当前情况，决定下一步
    2. Action（行动）：选择工具并调用
    3. Observation（观察）：获取工具执行结果
    4. 重复 1-3，直到得出最终答案
    """
    
    @property
    def agent_type(self) -> AgentType:
        return AgentType.REACT
    
    async def run(
        self,
        query: str,
        conversation_id: str,
        message_id: str,
        conversation_history: List[Dict[str, str]] = None
    ) -> AsyncIterator[StreamEvent]:
        """执行 ReAct 循环"""
        
        # 创建状态
        state = self.create_state(query, conversation_id, message_id)
        
        # 构建系统提示
        system_prompt = self._build_react_prompt()
        
        # 初始化消息历史
        state.messages = [
            {"role": "system", "content": system_prompt}
        ]
        
        # 添加对话历史
        if conversation_history:
            state.messages.extend(conversation_history)
        
        # 添加用户查询
        state.messages.append({"role": "user", "content": query})
        
        # ReAct 循环
        while not self.should_stop(state):
            state.current_iteration += 1
            
            try:
                # 调用 LLM 生成思考和行动
                start_time = time.time()
                response = await self._call_llm(state.messages)
                latency_ms = (time.time() - start_time) * 1000
                
                # 解析响应
                parsed = self._parse_react_response(response)
                
                # 创建思考记录
                thought = self.create_thought(
                    state=state,
                    thought=parsed["thought"],
                    step_type=StepType.THOUGHT,
                    tool_name=parsed.get("action"),
                    tool_input=parsed.get("action_input"),
                    latency_ms=latency_ms
                )
                state.add_thought(thought)
                
                # 发送思考事件
                yield StreamEvent.agent_thought(thought)
                
                # 检查是否是最终答案
                if parsed["action"] == "Final Answer":
                    state.is_completed = True
                    state.final_answer = parsed["action_input"]
                    
                    # 发送最终答案
                    yield StreamEvent.message_chunk(
                        content=state.final_answer,
                        message_id=message_id,
                        is_final=True
                    )
                    break
                
                # 调用工具
                yield StreamEvent.tool_call_start(
                    tool_name=parsed["action"],
                    tool_input=parsed.get("action_input", {}),
                    message_id=message_id
                )
                
                # 解析工具输入
                tool_input = parsed.get("action_input", {})
                if isinstance(tool_input, str):
                    try:
                        tool_input = json.loads(tool_input)
                    except json.JSONDecodeError:
                        tool_input = {"input": tool_input}
                
                observation = await self.invoke_tool(
                    tool_name=parsed["action"],
                    parameters=tool_input,
                    state=state
                )
                
                # 发送工具调用结束事件
                yield StreamEvent.tool_call_end(
                    tool_name=parsed["action"],
                    tool_output=observation,
                    message_id=message_id
                )
                
                # 创建观察记录
                obs_thought = self.create_thought(
                    state=state,
                    thought=observation,
                    step_type=StepType.OBSERVATION,
                    tool_name=parsed["action"],
                    observation=observation
                )
                state.add_thought(obs_thought)
                
                # 更新消息历史
                state.messages.append({
                    "role": "assistant",
                    "content": self._format_thought_message(parsed)
                })
                state.messages.append({
                    "role": "user",
                    "content": f"Observation: {observation}"
                })
                
            except Exception as e:
                logger.error(f"ReAct 迭代出错: {str(e)}")
                state.error = str(e)
                yield StreamEvent.error(str(e), message_id)
                break
        
        # 检查是否因为达到最大迭代次数而停止
        if not state.is_completed and not state.error:
            if state.current_iteration >= self.config.max_iterations:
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
    
    def _build_react_prompt(self) -> str:
        """构建 ReAct 系统提示"""
        tool_definitions = self.tool_manager.get_tool_definitions()
        
        tools_text = "\n".join([
            f"- {tool.name}: {tool.description}"
            for tool in tool_definitions
        ])
        
        tool_names = ", ".join([tool.name for tool in tool_definitions])
        
        return f"""你是一个有用的 AI 助手，可以使用工具来回答问题。

可用工具：
{tools_text}

请使用以下格式回答：

Thought: 思考当前情况，决定下一步做什么
Action: 选择一个工具，必须是 [{tool_names}, Final Answer] 之一
Action Input: 工具的输入参数（JSON 格式）

Observation: [工具执行结果会自动填充在这里]

... (可以重复 Thought/Action/Action Input/Observation 多次)

Thought: 我现在知道最终答案了
Action: Final Answer
Action Input: 最终答案

重要规则：
1. 每次只能选择一个工具
2. 工具输入必须是有效的 JSON 格式
3. 当你有足够信息回答问题时，使用 "Final Answer" 作为 Action
4. 始终保持 Thought -> Action -> Action Input 的格式

开始！
"""
    
    def _parse_react_response(self, response: str) -> Dict[str, Any]:
        """解析 ReAct 格式的响应"""
        result = {
            "thought": "",
            "action": "Final Answer",
            "action_input": ""
        }
        
        # 提取 Thought
        thought_match = re.search(
            r"Thought:\s*(.*?)(?=\nAction:|\Z)",
            response,
            re.DOTALL | re.IGNORECASE
        )
        if thought_match:
            result["thought"] = thought_match.group(1).strip()
        
        # 提取 Action
        action_match = re.search(
            r"Action:\s*(.*?)(?=\nAction Input:|\Z)",
            response,
            re.IGNORECASE
        )
        if action_match:
            result["action"] = action_match.group(1).strip()
        
        # 提取 Action Input
        input_match = re.search(
            r"Action Input:\s*(.*?)(?=\nObservation:|\nThought:|\Z)",
            response,
            re.DOTALL | re.IGNORECASE
        )
        if input_match:
            action_input = input_match.group(1).strip()
            
            # 尝试解析为 JSON
            try:
                result["action_input"] = json.loads(action_input)
            except json.JSONDecodeError:
                result["action_input"] = action_input
        
        return result
    
    def _format_thought_message(self, parsed: Dict[str, Any]) -> str:
        """格式化思考消息"""
        action_input = parsed.get("action_input", "")
        if isinstance(action_input, dict):
            action_input = json.dumps(action_input, ensure_ascii=False)
        
        return (
            f"Thought: {parsed['thought']}\n"
            f"Action: {parsed['action']}\n"
            f"Action Input: {action_input}"
        )
    
    async def _call_llm(self, messages: List[Dict[str, str]]) -> str:
        """调用 LLM"""
        response = await self.llm_client.chat_completion(
            messages=messages,
            temperature=self.config.temperature,
            model=self.config.model
        )
        return response
    
    async def _generate_final_answer(self, state: AgentState) -> str:
        """生成最终答案（当达到最大迭代次数时）"""
        # 构建总结提示
        summary_prompt = f"""根据以下思考过程，请总结并给出最终答案：

问题：{state.query}

思考过程：
"""
        for thought in state.thoughts:
            summary_prompt += f"- {thought.step_type.value}: {thought.thought}\n"
            if thought.observation:
                summary_prompt += f"  观察: {thought.observation}\n"
        
        summary_prompt += "\n请给出最终答案："
        
        messages = [
            {"role": "system", "content": "你是一个有用的 AI 助手，请根据思考过程给出最终答案。"},
            {"role": "user", "content": summary_prompt}
        ]
        
        return await self._call_llm(messages)

