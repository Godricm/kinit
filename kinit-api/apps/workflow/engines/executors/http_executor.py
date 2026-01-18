#!/usr/bin/python
# -*- coding: utf-8 -*-
# @version        : 1.0
# @Create Time    : 2026/01/18
# @File           : http_executor.py
# @IDE            : PyCharm
# @desc           : HTTP节点执行器

from typing import Dict, Any
import httpx
from loguru import logger
from ..node_executor import BaseNodeExecutor, NodeExecutionResult, NodeExecutorFactory


@NodeExecutorFactory.register("http")
class HttpNodeExecutor(BaseNodeExecutor):
    """
    HTTP节点执行器
    
    发送 HTTP 请求
    """
    
    node_type = "http"
    
    async def execute(self) -> NodeExecutionResult:
        """执行HTTP请求"""
        try:
            method = self.node_config.get("method", "GET").upper()
            url = self.resolve_variable(self.node_config.get("url", ""))
            headers = self.node_config.get("headers", {})
            body = self.node_config.get("body")
            timeout = self.node_config.get("timeout", 30)
            
            if not url:
                return NodeExecutionResult(
                    success=False,
                    outputs={},
                    error="URL不能为空"
                )
            
            # 解析headers中的变量
            resolved_headers = {}
            for key, value in headers.items():
                resolved_headers[key] = self.resolve_variable(value)
            
            # 解析body中的变量
            resolved_body = None
            if body:
                if isinstance(body, dict):
                    resolved_body = self.resolve_inputs(body)
                else:
                    resolved_body = self.resolve_variable(body)
            
            # 发送请求
            async with httpx.AsyncClient(timeout=timeout) as client:
                if method == "GET":
                    response = await client.get(url, headers=resolved_headers)
                elif method == "POST":
                    response = await client.post(
                        url, 
                        headers=resolved_headers, 
                        json=resolved_body
                    )
                elif method == "PUT":
                    response = await client.put(
                        url, 
                        headers=resolved_headers, 
                        json=resolved_body
                    )
                elif method == "DELETE":
                    response = await client.delete(url, headers=resolved_headers)
                elif method == "PATCH":
                    response = await client.patch(
                        url, 
                        headers=resolved_headers, 
                        json=resolved_body
                    )
                else:
                    return NodeExecutionResult(
                        success=False,
                        outputs={},
                        error=f"不支持的HTTP方法: {method}"
                    )
            
            # 解析响应
            try:
                response_body = response.json()
            except:
                response_body = response.text
            
            outputs = {
                "status_code": response.status_code,
                "body": response_body,
                "headers": dict(response.headers)
            }
            
            # 判断是否成功
            success = 200 <= response.status_code < 300
            
            return NodeExecutionResult(
                success=success,
                outputs=outputs,
                error=None if success else f"HTTP请求失败: {response.status_code}"
            )
            
        except httpx.TimeoutException:
            return NodeExecutionResult(
                success=False,
                outputs={},
                error="HTTP请求超时"
            )
        except Exception as e:
            logger.error(f"HTTP请求失败: {str(e)}")
            return NodeExecutionResult(
                success=False,
                outputs={},
                error=str(e)
            )

