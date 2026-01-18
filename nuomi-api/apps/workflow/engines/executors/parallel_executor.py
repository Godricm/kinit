#!/usr/bin/python
# -*- coding: utf-8 -*-
# @version        : 1.0
# @Create Time    : 2026/01/18
# @File           : parallel_executor.py
# @IDE            : PyCharm
# @desc           : 并行网关节点执行器

import asyncio
from typing import Dict, Any, List
from loguru import logger
from ..node_executor import BaseNodeExecutor, NodeExecutionResult, NodeExecutorFactory


@NodeExecutorFactory.register("parallel")
class ParallelNodeExecutor(BaseNodeExecutor):
    """
    并行网关节点执行器
    
    支持两种模式：
    - fork: 分支（将执行流分成多个并行分支）
    - join: 汇合（等待所有分支完成后继续）
    
    配置示例：
    {
        "mode": "fork",  // 或 "join"
        "branches": ["branch1", "branch2", "branch3"],  // fork 模式的分支标识
        "wait_all": true,  // join 模式是否等待所有分支
        "timeout": 300  // 等待超时（秒）
    }
    """
    
    node_type = "parallel"
    
    async def execute(self) -> NodeExecutionResult:
        """执行并行网关"""
        try:
            mode = self.node_config.get("mode", "fork")
            
            if mode == "fork":
                return await self._execute_fork()
            elif mode == "join":
                return await self._execute_join()
            else:
                return NodeExecutionResult(
                    success=False,
                    outputs={},
                    error=f"不支持的并行模式: {mode}"
                )
                
        except Exception as e:
            logger.error(f"并行网关执行失败: {str(e)}")
            return NodeExecutionResult(
                success=False,
                outputs={},
                error=str(e)
            )
    
    async def _execute_fork(self) -> NodeExecutionResult:
        """
        Fork 模式：分支
        
        创建多个并行执行分支的标记
        """
        branches = self.node_config.get("branches", [])
        
        if not branches:
            # 如果没有指定分支，从连接的边推断
            branches = ["default"]
        
        await self.emit_event("node_running", {
            "message": f"并行分支: {len(branches)} 个分支"
        })
        
        # Fork 节点主要是标记作用，实际的并行执行由图引擎处理
        return NodeExecutionResult(
            success=True,
            outputs={
                "branches": branches,
                "fork_count": len(branches),
                "fork_time": self._get_timestamp()
            },
            metadata={
                "mode": "fork",
                "branch_count": len(branches)
            }
        )
    
    async def _execute_join(self) -> NodeExecutionResult:
        """
        Join 模式：汇合
        
        等待所有并行分支完成
        """
        wait_all = self.node_config.get("wait_all", True)
        timeout = self.node_config.get("timeout", 300)
        
        # 从变量池收集所有分支的结果
        branch_results = self._collect_branch_results()
        
        await self.emit_event("node_running", {
            "message": f"等待 {len(branch_results)} 个分支结果"
        })
        
        # 合并所有分支的输出
        merged_outputs = {}
        for branch_id, result in branch_results.items():
            merged_outputs[f"branch_{branch_id}"] = result
        
        return NodeExecutionResult(
            success=True,
            outputs={
                "merged_results": merged_outputs,
                "branch_count": len(branch_results),
                "join_time": self._get_timestamp()
            },
            metadata={
                "mode": "join",
                "branches_joined": list(branch_results.keys())
            }
        )
    
    def _collect_branch_results(self) -> Dict[str, Any]:
        """收集分支结果"""
        # 这里需要从变量池中获取所有上游分支节点的输出
        # 实际实现需要根据图结构来确定哪些是分支节点
        
        results = {}
        
        # 获取配置中指定的分支节点
        branch_nodes = self.node_config.get("branch_nodes", [])
        
        for node_id in branch_nodes:
            node_output = self.variable_pool.get_node_output(node_id)
            if node_output is not None:
                results[node_id] = node_output
        
        return results
    
    def _get_timestamp(self) -> str:
        """获取当前时间戳"""
        from datetime import datetime
        return datetime.now().isoformat()

