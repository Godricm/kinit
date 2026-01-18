#!/usr/bin/python
# -*- coding: utf-8 -*-
# @version        : 1.0
# @Create Time    : 2026/01/18
# @File           : if_else_executor.py
# @IDE            : PyCharm
# @desc           : 条件节点执行器

from typing import Dict, Any, List
from loguru import logger
from ..node_executor import BaseNodeExecutor, NodeExecutionResult, NodeExecutorFactory


@NodeExecutorFactory.register("if_else")
class IfElseNodeExecutor(BaseNodeExecutor):
    """
    条件节点执行器
    
    根据条件选择执行分支
    """
    
    node_type = "if_else"
    
    async def execute(self) -> NodeExecutionResult:
        """执行条件判断"""
        try:
            conditions = self.node_config.get("conditions", [])
            cases = self.node_config.get("cases", [])
            
            selected_case = None
            
            # 评估每个条件
            for case in cases:
                if case.get("is_default"):
                    # 默认分支，作为备选
                    if selected_case is None:
                        selected_case = case["id"]
                    continue
                
                condition_id = case.get("condition_id")
                condition = next(
                    (c for c in conditions if c.get("id") == condition_id), 
                    None
                )
                
                if condition and self._evaluate_condition(condition):
                    selected_case = case["id"]
                    break
            
            if selected_case is None:
                # 没有匹配的条件，找默认分支
                default_case = next(
                    (c for c in cases if c.get("is_default")), 
                    None
                )
                selected_case = default_case["id"] if default_case else "false"
            
            return NodeExecutionResult(
                success=True,
                outputs={
                    "selected_branch": selected_case
                }
            )
            
        except Exception as e:
            logger.error(f"条件判断失败: {str(e)}")
            return NodeExecutionResult(
                success=False,
                outputs={},
                error=str(e)
            )
    
    def _evaluate_condition(self, condition: Dict[str, Any]) -> bool:
        """评估单个条件"""
        try:
            logical_operator = condition.get("logical_operator", "and")
            sub_conditions = condition.get("conditions", [])
            
            results = []
            
            for sub in sub_conditions:
                variable = sub.get("variable", "")
                comparison = sub.get("comparison", "equals")
                value = sub.get("value")
                
                # 解析变量
                actual_value = self.resolve_variable(variable)
                expected_value = self.resolve_variable(value) if isinstance(value, str) else value
                
                result = self._compare(actual_value, comparison, expected_value)
                results.append(result)
            
            if logical_operator == "and":
                return all(results)
            elif logical_operator == "or":
                return any(results)
            else:
                return results[0] if results else False
                
        except Exception as e:
            logger.error(f"条件评估失败: {str(e)}")
            return False
    
    def _compare(self, actual: Any, comparison: str, expected: Any) -> bool:
        """比较值"""
        try:
            if comparison == "equals":
                return actual == expected
            elif comparison == "not_equals":
                return actual != expected
            elif comparison == "contains":
                return expected in str(actual)
            elif comparison == "not_contains":
                return expected not in str(actual)
            elif comparison == "starts_with":
                return str(actual).startswith(str(expected))
            elif comparison == "ends_with":
                return str(actual).endswith(str(expected))
            elif comparison == "greater_than":
                return float(actual) > float(expected)
            elif comparison == "less_than":
                return float(actual) < float(expected)
            elif comparison == "greater_or_equal":
                return float(actual) >= float(expected)
            elif comparison == "less_or_equal":
                return float(actual) <= float(expected)
            elif comparison == "is_empty":
                return not actual or actual == "" or actual == []
            elif comparison == "is_not_empty":
                return bool(actual) and actual != "" and actual != []
            elif comparison == "is_null":
                return actual is None
            elif comparison == "is_not_null":
                return actual is not None
            else:
                return False
        except:
            return False

