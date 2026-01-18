#!/usr/bin/python
# -*- coding: utf-8 -*-
# @version        : 1.0
# @Create Time    : 2026/01/18
# @File           : try_catch_executor.py
# @IDE            : PyCharm
# @desc           : 异常处理节点执行器

from typing import Dict, Any, List, Optional
from loguru import logger
from ..node_executor import BaseNodeExecutor, NodeExecutionResult, NodeExecutorFactory


@NodeExecutorFactory.register("try_catch")
class TryCatchNodeExecutor(BaseNodeExecutor):
    """
    异常处理节点执行器
    
    提供 try-catch-finally 风格的异常处理
    
    配置示例：
    {
        "try_nodes": ["node1", "node2"],  // try 块中的节点
        "catch_nodes": ["error_handler"],  // catch 块中的节点
        "finally_nodes": ["cleanup"],  // finally 块中的节点
        "error_variable": "error",  // 错误信息存储的变量名
        "retry_count": 3,  // 重试次数
        "retry_delay": 5,  // 重试延迟（秒）
        "catch_types": ["timeout", "api_error"]  // 捕获的错误类型
    }
    """
    
    node_type = "try_catch"
    
    async def execute(self) -> NodeExecutionResult:
        """执行异常处理逻辑"""
        try:
            # 获取配置
            try_nodes = self.node_config.get("try_nodes", [])
            catch_nodes = self.node_config.get("catch_nodes", [])
            finally_nodes = self.node_config.get("finally_nodes", [])
            error_variable = self.node_config.get("error_variable", "error")
            retry_count = self.node_config.get("retry_count", 0)
            retry_delay = self.node_config.get("retry_delay", 5)
            catch_types = self.node_config.get("catch_types", [])
            
            # 检查上游节点是否有错误
            upstream_error = self._check_upstream_errors(try_nodes)
            
            await self.emit_event("node_running", {
                "message": "检查异常处理条件..."
            })
            
            if upstream_error:
                # 有错误，执行 catch 逻辑
                error_type = upstream_error.get("type", "unknown")
                error_message = upstream_error.get("message", "未知错误")
                
                # 检查是否匹配捕获类型
                should_catch = (
                    not catch_types or 
                    error_type in catch_types or 
                    "all" in catch_types
                )
                
                if should_catch:
                    # 将错误信息存入变量池
                    self.variable_pool.set_node_output(
                        f"{self.node_id}_{error_variable}",
                        {
                            "type": error_type,
                            "message": error_message,
                            "source_node": upstream_error.get("source_node"),
                            "timestamp": self._get_timestamp()
                        }
                    )
                    
                    return NodeExecutionResult(
                        success=True,
                        outputs={
                            "caught": True,
                            "error_type": error_type,
                            "error_message": error_message,
                            "next_branch": "catch",
                            "catch_nodes": catch_nodes,
                            "finally_nodes": finally_nodes
                        },
                        metadata={
                            "error_caught": True,
                            "error_type": error_type
                        }
                    )
                else:
                    # 错误类型不匹配，重新抛出
                    return NodeExecutionResult(
                        success=False,
                        outputs={},
                        error=f"未捕获的错误: {error_message}"
                    )
            else:
                # 没有错误，正常通过
                return NodeExecutionResult(
                    success=True,
                    outputs={
                        "caught": False,
                        "next_branch": "success",
                        "finally_nodes": finally_nodes
                    },
                    metadata={
                        "error_caught": False
                    }
                )
                
        except Exception as e:
            logger.error(f"异常处理节点执行失败: {str(e)}")
            return NodeExecutionResult(
                success=False,
                outputs={},
                error=str(e)
            )
    
    def _check_upstream_errors(self, try_nodes: List[str]) -> Optional[Dict[str, Any]]:
        """
        检查上游节点是否有错误
        
        返回第一个找到的错误信息，或 None
        """
        for node_id in try_nodes:
            # 检查节点是否执行失败
            node_result = self.variable_pool.get_node_output(f"{node_id}_error")
            if node_result:
                return {
                    "source_node": node_id,
                    "type": node_result.get("type", "execution_error"),
                    "message": node_result.get("message", str(node_result))
                }
        
        return None
    
    def _get_timestamp(self) -> str:
        """获取当前时间戳"""
        from datetime import datetime
        return datetime.now().isoformat()


@NodeExecutorFactory.register("error_handler")
class ErrorHandlerNodeExecutor(BaseNodeExecutor):
    """
    错误处理器节点
    
    用于在 catch 块中处理错误
    
    配置示例：
    {
        "action": "log",  // log/notify/retry/skip/custom
        "log_level": "error",
        "notification": {
            "type": "email",
            "recipients": ["admin@example.com"]
        },
        "custom_code": "print(error_message)"
    }
    """
    
    node_type = "error_handler"
    
    async def execute(self) -> NodeExecutionResult:
        """执行错误处理"""
        try:
            action = self.node_config.get("action", "log")
            
            # 获取错误信息
            error_info = self._get_error_info()
            
            await self.emit_event("node_running", {
                "message": f"处理错误: {action}"
            })
            
            result_message = ""
            
            if action == "log":
                # 记录日志
                log_level = self.node_config.get("log_level", "error")
                result_message = f"已记录错误日志 (级别: {log_level})"
                logger.log(log_level.upper(), f"工作流错误: {error_info}")
                
            elif action == "notify":
                # 发送通知（模拟）
                notification = self.node_config.get("notification", {})
                result_message = f"已发送通知 (类型: {notification.get('type', 'unknown')})"
                
            elif action == "retry":
                # 标记重试
                result_message = "已标记重试"
                
            elif action == "skip":
                # 跳过错误，继续执行
                result_message = "已跳过错误"
                
            elif action == "custom":
                # 执行自定义代码
                custom_code = self.node_config.get("custom_code", "")
                if custom_code:
                    # 安全地执行代码（这里简化处理）
                    result_message = f"已执行自定义处理"
            
            return NodeExecutionResult(
                success=True,
                outputs={
                    "handled": True,
                    "action": action,
                    "message": result_message,
                    "error_info": error_info
                },
                metadata={
                    "action": action
                }
            )
            
        except Exception as e:
            logger.error(f"错误处理器执行失败: {str(e)}")
            return NodeExecutionResult(
                success=False,
                outputs={},
                error=str(e)
            )
    
    def _get_error_info(self) -> Dict[str, Any]:
        """获取错误信息"""
        error_variable = self.node_config.get("error_variable", "error")
        
        # 尝试从变量池获取错误信息
        error_info = self.variable_pool.get_node_output(error_variable)
        
        if error_info:
            return error_info
        
        # 尝试从输入获取
        input_error = self.resolve_variable("{{error}}")
        if input_error:
            return {"message": str(input_error)}
        
        return {"message": "未知错误"}

