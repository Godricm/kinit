#!/usr/bin/python
# -*- coding: utf-8 -*-
# @version        : 1.0
# @Create Time    : 2026/01/18
# @File           : loop_executor.py
# @IDE            : PyCharm
# @desc           : 循环节点执行器

from typing import Dict, Any, List
from loguru import logger
from ..node_executor import BaseNodeExecutor, NodeExecutionResult, NodeExecutorFactory


@NodeExecutorFactory.register("loop")
class LoopNodeExecutor(BaseNodeExecutor):
    """
    循环节点执行器
    
    迭代执行子节点
    注意：循环节点本身只负责设置迭代变量，实际的子节点执行由图引擎处理
    """
    
    node_type = "loop"
    
    async def execute(self) -> NodeExecutionResult:
        """
        初始化循环
        
        实际的迭代由图引擎控制
        """
        try:
            loop_type = self.node_config.get("loop_type", "foreach")
            iterator_variable = self.node_config.get("iterator_variable")
            max_iterations = self.node_config.get("max_iterations", 100)
            
            if loop_type == "foreach":
                # 获取要迭代的列表
                items = self.resolve_variable(f"{{{{{iterator_variable}}}}}")
                
                if not isinstance(items, (list, tuple)):
                    return NodeExecutionResult(
                        success=False,
                        outputs={},
                        error=f"迭代变量必须是列表: {iterator_variable}"
                    )
                
                # 限制迭代次数
                items = items[:max_iterations]
                
                return NodeExecutionResult(
                    success=True,
                    outputs={
                        "items": items,
                        "total_count": len(items),
                        "current_index": 0
                    },
                    metadata={
                        "loop_type": loop_type,
                        "iterator_variable": iterator_variable
                    }
                )
                
            elif loop_type == "times":
                times = self.node_config.get("times", 1)
                times = min(times, max_iterations)
                
                return NodeExecutionResult(
                    success=True,
                    outputs={
                        "items": list(range(times)),
                        "total_count": times,
                        "current_index": 0
                    },
                    metadata={
                        "loop_type": loop_type,
                        "times": times
                    }
                )
                
            elif loop_type == "while":
                # while循环由图引擎在每次迭代时检查条件
                return NodeExecutionResult(
                    success=True,
                    outputs={
                        "items": [],
                        "total_count": 0,
                        "current_index": 0
                    },
                    metadata={
                        "loop_type": loop_type,
                        "condition": self.node_config.get("condition")
                    }
                )
            
            else:
                return NodeExecutionResult(
                    success=False,
                    outputs={},
                    error=f"不支持的循环类型: {loop_type}"
                )
            
        except Exception as e:
            logger.error(f"循环初始化失败: {str(e)}")
            return NodeExecutionResult(
                success=False,
                outputs={},
                error=str(e)
            )

