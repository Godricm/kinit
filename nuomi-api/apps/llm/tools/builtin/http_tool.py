#!/usr/bin/python
# -*- coding: utf-8 -*-
# @version        : 1.0
# @Create Time    : 2026/01/18
# @File           : http_tool.py
# @IDE            : PyCharm
# @desc           : HTTP请求工具

import json
from typing import List, Dict, Any, Optional
import httpx

from ..base import BaseTool, ToolParameter, ToolParameterType, ToolResult


class HttpTool(BaseTool):
    """
    HTTP请求工具
    
    发送HTTP请求到指定URL，支持GET、POST等方法
    """
    
    @property
    def name(self) -> str:
        return "http_request"
    
    @property
    def label(self) -> str:
        return "HTTP请求"
    
    @property
    def description(self) -> str:
        return """发送HTTP请求到指定URL。支持以下功能：
- 支持 GET、POST、PUT、DELETE、PATCH 方法
- 可以发送 JSON 数据或表单数据
- 可以设置自定义请求头
- 返回响应状态码和内容"""
    
    @property
    def category(self) -> str:
        return "utility"
    
    @property
    def parameters(self) -> List[ToolParameter]:
        return [
            ToolParameter(
                name="url",
                type=ToolParameterType.STRING,
                description="请求的URL地址",
                required=True
            ),
            ToolParameter(
                name="method",
                type=ToolParameterType.STRING,
                description="HTTP方法",
                required=False,
                default="GET",
                enum=["GET", "POST", "PUT", "DELETE", "PATCH"]
            ),
            ToolParameter(
                name="headers",
                type=ToolParameterType.OBJECT,
                description="请求头，如 {'Authorization': 'Bearer xxx'}",
                required=False
            ),
            ToolParameter(
                name="json_data",
                type=ToolParameterType.OBJECT,
                description="JSON请求体（用于POST/PUT/PATCH）",
                required=False
            ),
            ToolParameter(
                name="form_data",
                type=ToolParameterType.OBJECT,
                description="表单数据（用于POST）",
                required=False
            ),
            ToolParameter(
                name="params",
                type=ToolParameterType.OBJECT,
                description="URL查询参数",
                required=False
            ),
            ToolParameter(
                name="timeout",
                type=ToolParameterType.INTEGER,
                description="超时时间（秒）",
                required=False,
                default=30
            ),
        ]
    
    # 默认超时时间
    DEFAULT_TIMEOUT = 30
    
    # 最大响应大小（10MB）
    MAX_RESPONSE_SIZE = 10 * 1024 * 1024
    
    async def execute(
        self,
        url: str,
        method: str = "GET",
        headers: Dict[str, str] = None,
        json_data: Dict[str, Any] = None,
        form_data: Dict[str, Any] = None,
        params: Dict[str, Any] = None,
        timeout: int = None,
        **kwargs
    ) -> ToolResult:
        """执行HTTP请求"""
        try:
            # 验证URL
            if not url.startswith(("http://", "https://")):
                return ToolResult.error_result("URL必须以 http:// 或 https:// 开头")
            
            # 设置超时
            timeout_val = timeout or self.DEFAULT_TIMEOUT
            
            # 默认请求头
            default_headers = {
                "User-Agent": "KinitAI-HttpTool/1.0",
                "Accept": "application/json, text/plain, */*"
            }
            if headers:
                default_headers.update(headers)
            
            # 发送请求
            async with httpx.AsyncClient(timeout=timeout_val) as client:
                response = await client.request(
                    method=method.upper(),
                    url=url,
                    headers=default_headers,
                    json=json_data,
                    data=form_data,
                    params=params
                )
            
            # 检查响应大小
            content_length = response.headers.get("content-length")
            if content_length and int(content_length) > self.MAX_RESPONSE_SIZE:
                return ToolResult.error_result(
                    f"响应内容过大: {int(content_length) / 1024 / 1024:.2f}MB"
                )
            
            # 解析响应
            status_code = response.status_code
            content_type = response.headers.get("content-type", "")
            
            # 尝试解析JSON
            try:
                if "application/json" in content_type:
                    response_data = response.json()
                    response_text = json.dumps(response_data, ensure_ascii=False, indent=2)
                else:
                    response_text = response.text[:5000]  # 限制文本长度
                    response_data = None
            except Exception:
                response_text = response.text[:5000]
                response_data = None
            
            # 构建输出
            output = f"HTTP {method} {url}\n"
            output += f"状态码: {status_code}\n"
            output += f"响应内容:\n{response_text}"
            
            return ToolResult.success_result(
                output=output,
                data={
                    "status_code": status_code,
                    "headers": dict(response.headers),
                    "content_type": content_type,
                    "response": response_data if response_data else response_text
                }
            )
            
        except httpx.TimeoutException:
            return ToolResult.error_result(f"请求超时（{timeout_val}秒）")
        except httpx.ConnectError:
            return ToolResult.error_result("连接失败，请检查URL是否正确")
        except httpx.HTTPStatusError as e:
            return ToolResult.error_result(f"HTTP错误: {e.response.status_code}")
        except Exception as e:
            return ToolResult.error_result(f"请求失败: {str(e)}")

