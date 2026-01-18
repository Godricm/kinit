#!/usr/bin/python
# -*- coding: utf-8 -*-
# @version        : 1.0
# @Create Time    : 2026/01/18
# @File           : reflection_runner.py
# @IDE            : PyCharm
# @desc           : Reflection Agent Runner

import time
import json
from typing import Dict, Any, List, Optional, AsyncIterator
from dataclasses import dataclass
from loguru import logger

from .base_runner import (
    BaseAgentRunner, AgentType, AgentConfig, AgentState, AgentThought,
    StreamEvent, StepType
)


@dataclass
class Reflection:
    """反思结果"""
    needs_improvement: bool
    critique: str
    score: float  # 0-10
    suggestions: List[str]
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "needs_improvement": self.needs_improvement,
            "critique": self.critique,
            "score": self.score,
            "suggestions": self.suggestions
        }


class ReflectionAgentRunner(BaseAgentRunner):
    """
    Reflection Agent Runner
    
    三阶段执行:
    1. Initial Response（初始回答）
    2. Reflection（反思）：评估回答质量，找出问题
    3. Refinement（改进）：基于反思改进回答
    """
    
    @property
    def agent_type(self) -> AgentType:
        return AgentType.REFLECTION
    
    async def run(
        self,
        query: str,
        conversation_id: str,
        message_id: str,
        conversation_history: List[Dict[str, str]] = None
    ) -> AsyncIterator[StreamEvent]:
        """执行 Reflection"""
        
        # 创建状态
        state = self.create_state(query, conversation_id, message_id)
        
        try:
            # Phase 1: 生成初始回答
            state.current_iteration += 1
            start_time = time.time()
            
            initial_response = await self._generate_initial_response(
                query, conversation_history
            )
            latency_ms = (time.time() - start_time) * 1000
            
            # 创建初始回答思考
            init_thought = self.create_thought(
                state=state,
                thought="生成初始回答",
                step_type=StepType.THOUGHT,
                latency_ms=latency_ms
            )
            state.add_thought(init_thought)
            yield StreamEvent.agent_thought(init_thought)
            
            # 发送初始回答（非最终）
            yield StreamEvent(
                event="initial_response",
                data={
                    "content": initial_response,
                    "message_id": message_id
                }
            )
            
            # Phase 2: 反思
            state.current_iteration += 1
            start_time = time.time()
            
            reflection = await self._reflect(query, initial_response)
            latency_ms = (time.time() - start_time) * 1000
            
            # 创建反思思考
            reflect_thought = self.create_thought(
                state=state,
                thought=f"反思评估: 评分 {reflection.score}/10 - {reflection.critique}",
                step_type=StepType.REFLECT,
                latency_ms=latency_ms
            )
            state.add_thought(reflect_thought)
            yield StreamEvent.agent_thought(reflect_thought)
            
            # 发送反思结果
            yield StreamEvent(
                event="reflection",
                data=reflection.to_dict()
            )
            
            # Phase 3: 改进（如果需要）
            if reflection.needs_improvement and reflection.score < 8:
                state.current_iteration += 1
                start_time = time.time()
                
                refined_response = await self._refine(
                    query, initial_response, reflection
                )
                latency_ms = (time.time() - start_time) * 1000
                
                # 创建改进思考
                refine_thought = self.create_thought(
                    state=state,
                    thought="基于反思改进回答",
                    step_type=StepType.THOUGHT,
                    latency_ms=latency_ms
                )
                state.add_thought(refine_thought)
                yield StreamEvent.agent_thought(refine_thought)
                
                state.final_answer = refined_response
            else:
                # 不需要改进
                state.final_answer = initial_response
            
            state.is_completed = True
            
            # 发送最终答案
            yield StreamEvent.message_chunk(
                content=state.final_answer,
                message_id=message_id,
                is_final=True
            )
            
        except Exception as e:
            logger.error(f"Reflection 执行出错: {str(e)}")
            state.error = str(e)
            yield StreamEvent.error(str(e), message_id)
        
        # 发送完成事件
        yield StreamEvent.done(message_id, state)
    
    async def _generate_initial_response(
        self,
        query: str,
        conversation_history: List[Dict[str, str]] = None
    ) -> str:
        """生成初始回答"""
        messages = [
            {"role": "system", "content": "你是一个有用的 AI 助手，请详细回答用户的问题。"}
        ]
        
        if conversation_history:
            messages.extend(conversation_history)
        
        messages.append({"role": "user", "content": query})
        
        response = await self.llm_client.chat_completion(
            messages=messages,
            temperature=self.config.temperature,
            model=self.config.model
        )
        
        return response
    
    async def _reflect(self, query: str, response: str) -> Reflection:
        """反思回答质量"""
        prompt = f"""请评估以下回答的质量：

问题：{query}

回答：{response}

请从以下维度评估（每个维度 0-10 分）：
1. 准确性：是否正确回答了问题
2. 完整性：是否覆盖了所有要点
3. 清晰性：表达是否清晰易懂
4. 逻辑性：推理是否有逻辑问题
5. 相关性：是否紧扣问题

输出 JSON 格式：
{{
  "needs_improvement": true/false,
  "critique": "评价和改进建议",
  "score": 0-10的综合评分,
  "suggestions": ["改进建议1", "改进建议2"]
}}
"""
        
        messages = [
            {"role": "system", "content": "你是一个严格的质量评估专家，擅长发现问题并提出改进建议。"},
            {"role": "user", "content": prompt}
        ]
        
        response_text = await self.llm_client.chat_completion(
            messages=messages,
            temperature=0.3,
            model=self.config.model
        )
        
        # 解析 JSON
        try:
            import re
            json_match = re.search(r'\{[\s\S]*\}', response_text)
            if json_match:
                data = json.loads(json_match.group())
            else:
                data = json.loads(response_text)
            
            return Reflection(
                needs_improvement=data.get("needs_improvement", True),
                critique=data.get("critique", ""),
                score=float(data.get("score", 7)),
                suggestions=data.get("suggestions", [])
            )
            
        except (json.JSONDecodeError, ValueError) as e:
            logger.warning(f"反思解析失败: {e}")
            return Reflection(
                needs_improvement=False,
                critique="无法解析反思结果",
                score=7.0,
                suggestions=[]
            )
    
    async def _refine(
        self,
        query: str,
        initial_response: str,
        reflection: Reflection
    ) -> str:
        """基于反思改进回答"""
        suggestions_text = "\n".join([f"- {s}" for s in reflection.suggestions])
        
        prompt = f"""请基于以下反思改进你的回答：

原始问题：{query}

原始回答：{initial_response}

反思评价：{reflection.critique}

改进建议：
{suggestions_text}

请给出改进后的回答："""
        
        messages = [
            {"role": "system", "content": "你是一个有用的 AI 助手，请根据反思和建议改进你的回答。"},
            {"role": "user", "content": prompt}
        ]
        
        response = await self.llm_client.chat_completion(
            messages=messages,
            temperature=self.config.temperature,
            model=self.config.model
        )
        
        return response

