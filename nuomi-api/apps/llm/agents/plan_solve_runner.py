#!/usr/bin/python
# -*- coding: utf-8 -*-
# @version        : 1.0
# @Create Time    : 2026/01/18
# @File           : plan_solve_runner.py
# @IDE            : PyCharm
# @desc           : Plan-and-Solve Agent Runner

import time
import json
from typing import Dict, Any, List, Optional, AsyncIterator
from dataclasses import dataclass, field
from loguru import logger

from .base_runner import (
    BaseAgentRunner, AgentType, AgentConfig, AgentState, AgentThought,
    StreamEvent, StepType
)


@dataclass
class ExecutionStep:
    """执行步骤"""
    step_number: int
    description: str
    tool_name: Optional[str] = None
    parameters: Dict[str, Any] = field(default_factory=dict)
    expected_output: str = ""
    result: Optional[str] = None
    success: bool = False


@dataclass
class ExecutionPlan:
    """执行计划"""
    goal: str
    steps: List[ExecutionStep] = field(default_factory=list)
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "goal": self.goal,
            "steps": [
                {
                    "step_number": s.step_number,
                    "description": s.description,
                    "tool_name": s.tool_name,
                    "parameters": s.parameters,
                    "expected_output": s.expected_output,
                    "result": s.result,
                    "success": s.success
                }
                for s in self.steps
            ]
        }


class PlanSolveAgentRunner(BaseAgentRunner):
    """
    Plan-and-Solve Agent Runner
    
    两阶段执行:
    1. Planning（规划）：制定完整的执行计划
    2. Solving（执行）：按计划逐步执行
    """
    
    @property
    def agent_type(self) -> AgentType:
        return AgentType.PLAN_SOLVE
    
    async def run(
        self,
        query: str,
        conversation_id: str,
        message_id: str,
        conversation_history: List[Dict[str, str]] = None
    ) -> AsyncIterator[StreamEvent]:
        """执行 Plan-and-Solve"""
        
        # 创建状态
        state = self.create_state(query, conversation_id, message_id)
        
        try:
            # Phase 1: Planning（规划）
            state.current_iteration += 1
            start_time = time.time()
            
            plan = await self._create_plan(query, conversation_history)
            latency_ms = (time.time() - start_time) * 1000
            
            # 创建规划思考记录
            plan_thought = self.create_thought(
                state=state,
                thought=f"制定执行计划：{len(plan.steps)} 个步骤",
                step_type=StepType.PLAN,
                latency_ms=latency_ms
            )
            state.add_thought(plan_thought)
            yield StreamEvent.agent_thought(plan_thought)
            
            # 发送计划详情
            yield StreamEvent(
                event="plan_created",
                data=plan.to_dict()
            )
            
            # Phase 2: Solving（执行）
            for step in plan.steps:
                state.current_iteration += 1
                
                if self.should_stop(state):
                    break
                
                # 创建步骤思考
                step_thought = self.create_thought(
                    state=state,
                    thought=f"执行步骤 {step.step_number}: {step.description}",
                    step_type=StepType.ACTION,
                    tool_name=step.tool_name,
                    tool_input=step.parameters
                )
                state.add_thought(step_thought)
                yield StreamEvent.agent_thought(step_thought)
                
                # 执行步骤
                if step.tool_name:
                    # 调用工具
                    yield StreamEvent.tool_call_start(
                        tool_name=step.tool_name,
                        tool_input=step.parameters,
                        message_id=message_id
                    )
                    
                    result = await self.invoke_tool(
                        tool_name=step.tool_name,
                        parameters=step.parameters,
                        state=state
                    )
                    
                    step.result = result
                    step.success = True
                    
                    yield StreamEvent.tool_call_end(
                        tool_name=step.tool_name,
                        tool_output=result,
                        message_id=message_id
                    )
                    
                    # 创建观察记录
                    obs_thought = self.create_thought(
                        state=state,
                        thought=result,
                        step_type=StepType.OBSERVATION,
                        tool_name=step.tool_name,
                        observation=result
                    )
                    state.add_thought(obs_thought)
                else:
                    # 无需工具，直接标记完成
                    step.success = True
                    step.result = "步骤完成"
            
            # Phase 3: 综合答案
            state.current_iteration += 1
            start_time = time.time()
            
            final_answer = await self._synthesize_answer(query, plan)
            latency_ms = (time.time() - start_time) * 1000
            
            # 创建最终思考
            final_thought = self.create_thought(
                state=state,
                thought="综合所有步骤结果，生成最终答案",
                step_type=StepType.FINAL,
                latency_ms=latency_ms
            )
            state.add_thought(final_thought)
            
            state.is_completed = True
            state.final_answer = final_answer
            
            yield StreamEvent.message_chunk(
                content=final_answer,
                message_id=message_id,
                is_final=True
            )
            
        except Exception as e:
            logger.error(f"Plan-Solve 执行出错: {str(e)}")
            state.error = str(e)
            yield StreamEvent.error(str(e), message_id)
        
        # 发送完成事件
        yield StreamEvent.done(message_id, state)
    
    async def _create_plan(
        self,
        query: str,
        conversation_history: List[Dict[str, str]] = None
    ) -> ExecutionPlan:
        """创建执行计划"""
        tool_definitions = self.tool_manager.get_tool_definitions()
        
        tools_text = "\n".join([
            f"- {tool.name}: {tool.description}"
            for tool in tool_definitions
        ])
        
        prompt = f"""请为以下任务制定详细的执行计划：

任务：{query}

可用工具：
{tools_text}

请输出 JSON 格式的计划：
{{
  "goal": "任务目标描述",
  "steps": [
    {{
      "step_number": 1,
      "description": "步骤描述",
      "tool_name": "工具名称（如果需要工具则填写，否则留空）",
      "parameters": {{"param": "value"}},
      "expected_output": "预期输出"
    }}
  ]
}}

注意：
1. 步骤要具体、可执行
2. 工具名称必须是上面列出的工具之一
3. 参数必须符合工具要求
4. 步骤数量控制在 3-5 个
"""
        
        messages = [
            {"role": "system", "content": "你是一个任务规划专家，擅长制定详细的执行计划。"},
            {"role": "user", "content": prompt}
        ]
        
        if conversation_history:
            # 插入对话历史到 user 消息之前
            messages = messages[:1] + conversation_history + messages[1:]
        
        response = await self.llm_client.chat_completion(
            messages=messages,
            temperature=0.5,
            model=self.config.model
        )
        
        # 解析 JSON
        try:
            # 尝试提取 JSON
            import re
            json_match = re.search(r'\{[\s\S]*\}', response)
            if json_match:
                plan_data = json.loads(json_match.group())
            else:
                plan_data = json.loads(response)
            
            plan = ExecutionPlan(goal=plan_data.get("goal", query))
            
            for step_data in plan_data.get("steps", []):
                step = ExecutionStep(
                    step_number=step_data.get("step_number", len(plan.steps) + 1),
                    description=step_data.get("description", ""),
                    tool_name=step_data.get("tool_name"),
                    parameters=step_data.get("parameters", {}),
                    expected_output=step_data.get("expected_output", "")
                )
                plan.steps.append(step)
            
            return plan
            
        except json.JSONDecodeError as e:
            logger.warning(f"计划解析失败: {e}, 使用默认计划")
            # 创建默认计划
            return ExecutionPlan(
                goal=query,
                steps=[
                    ExecutionStep(
                        step_number=1,
                        description="直接回答用户问题",
                        tool_name=None,
                        parameters={},
                        expected_output="直接答案"
                    )
                ]
            )
    
    async def _synthesize_answer(
        self,
        query: str,
        plan: ExecutionPlan
    ) -> str:
        """综合步骤结果生成最终答案"""
        results_text = "\n".join([
            f"步骤 {step.step_number} ({step.description}): {step.result or '无结果'}"
            for step in plan.steps
        ])
        
        prompt = f"""根据以下任务执行结果，请综合给出最终答案：

原始问题：{query}

执行计划目标：{plan.goal}

各步骤执行结果：
{results_text}

请基于以上结果，给出完整、准确的最终答案："""
        
        messages = [
            {"role": "system", "content": "你是一个有用的 AI 助手，请根据执行结果给出最终答案。"},
            {"role": "user", "content": prompt}
        ]
        
        response = await self.llm_client.chat_completion(
            messages=messages,
            temperature=self.config.temperature,
            model=self.config.model
        )
        
        return response

