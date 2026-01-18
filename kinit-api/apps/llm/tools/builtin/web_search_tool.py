#!/usr/bin/python
# -*- coding: utf-8 -*-
# @version        : 1.0
# @Create Time    : 2026/01/18
# @File           : web_search_tool.py
# @IDE            : PyCharm
# @desc           : 网络搜索工具

import os
from typing import List, Dict, Any, Optional
import httpx
from loguru import logger

from ..base import BaseTool, ToolParameter, ToolParameterType, ToolResult


class WebSearchTool(BaseTool):
    """
    网络搜索工具
    
    使用搜索引擎API搜索互联网内容
    支持多种搜索引擎：Tavily、Google、Bing等
    """
    
    @property
    def name(self) -> str:
        return "web_search"
    
    @property
    def label(self) -> str:
        return "网络搜索"
    
    @property
    def description(self) -> str:
        return """搜索互联网获取最新信息。当需要获取实时信息、新闻、最新数据时使用此工具。
示例查询：'2024年诺贝尔奖获得者'、'今天的天气'、'最新的科技新闻'"""
    
    @property
    def category(self) -> str:
        return "search"
    
    @property
    def parameters(self) -> List[ToolParameter]:
        return [
            ToolParameter(
                name="query",
                type=ToolParameterType.STRING,
                description="搜索关键词",
                required=True
            ),
            ToolParameter(
                name="max_results",
                type=ToolParameterType.INTEGER,
                description="返回的最大结果数量",
                required=False,
                default=5
            ),
            ToolParameter(
                name="search_engine",
                type=ToolParameterType.STRING,
                description="搜索引擎",
                required=False,
                default="tavily",
                enum=["tavily", "duckduckgo"]
            ),
        ]
    
    async def execute(
        self,
        query: str,
        max_results: int = 5,
        search_engine: str = "tavily",
        **kwargs
    ) -> ToolResult:
        """执行网络搜索"""
        try:
            if search_engine == "tavily":
                return await self._search_tavily(query, max_results)
            elif search_engine == "duckduckgo":
                return await self._search_duckduckgo(query, max_results)
            else:
                return ToolResult.error_result(f"不支持的搜索引擎: {search_engine}")
                
        except Exception as e:
            logger.error(f"搜索失败: {str(e)}")
            return ToolResult.error_result(f"搜索失败: {str(e)}")
    
    async def _search_tavily(self, query: str, max_results: int) -> ToolResult:
        """使用 Tavily API 搜索"""
        api_key = os.getenv("TAVILY_API_KEY")
        
        if not api_key:
            return ToolResult.error_result(
                "Tavily API Key 未配置。请设置环境变量 TAVILY_API_KEY"
            )
        
        try:
            async with httpx.AsyncClient(timeout=30) as client:
                response = await client.post(
                    "https://api.tavily.com/search",
                    json={
                        "api_key": api_key,
                        "query": query,
                        "max_results": max_results,
                        "include_answer": True,
                        "include_raw_content": False,
                        "search_depth": "basic"
                    }
                )
                response.raise_for_status()
                data = response.json()
            
            # 解析结果
            results = []
            output_lines = [f"搜索: {query}\n"]
            
            # 如果有直接答案
            if data.get("answer"):
                output_lines.append(f"答案: {data['answer']}\n")
            
            # 搜索结果
            for i, result in enumerate(data.get("results", [])[:max_results], 1):
                title = result.get("title", "无标题")
                url = result.get("url", "")
                content = result.get("content", "")[:300]
                
                results.append({
                    "title": title,
                    "url": url,
                    "content": content
                })
                
                output_lines.append(f"\n{i}. {title}")
                output_lines.append(f"   链接: {url}")
                output_lines.append(f"   摘要: {content}...")
            
            return ToolResult.success_result(
                output="\n".join(output_lines),
                data={
                    "query": query,
                    "answer": data.get("answer"),
                    "results": results
                }
            )
            
        except httpx.HTTPStatusError as e:
            return ToolResult.error_result(f"Tavily API 错误: {e.response.status_code}")
        except Exception as e:
            return ToolResult.error_result(f"Tavily 搜索失败: {str(e)}")
    
    async def _search_duckduckgo(self, query: str, max_results: int) -> ToolResult:
        """使用 DuckDuckGo 搜索（无需 API Key）"""
        try:
            # 使用 DuckDuckGo Instant Answer API
            async with httpx.AsyncClient(timeout=30) as client:
                response = await client.get(
                    "https://api.duckduckgo.com/",
                    params={
                        "q": query,
                        "format": "json",
                        "no_redirect": 1,
                        "no_html": 1,
                        "skip_disambig": 1
                    }
                )
                response.raise_for_status()
                data = response.json()
            
            results = []
            output_lines = [f"搜索: {query}\n"]
            
            # 解析直接答案
            if data.get("Answer"):
                output_lines.append(f"答案: {data['Answer']}\n")
            
            if data.get("AbstractText"):
                output_lines.append(f"摘要: {data['AbstractText']}\n")
                results.append({
                    "title": data.get("Heading", "摘要"),
                    "url": data.get("AbstractURL", ""),
                    "content": data["AbstractText"]
                })
            
            # 相关主题
            for i, topic in enumerate(data.get("RelatedTopics", [])[:max_results], 1):
                if isinstance(topic, dict) and topic.get("Text"):
                    text = topic.get("Text", "")[:300]
                    url = topic.get("FirstURL", "")
                    
                    results.append({
                        "title": f"相关主题 {i}",
                        "url": url,
                        "content": text
                    })
                    
                    output_lines.append(f"\n{i}. {text}...")
                    if url:
                        output_lines.append(f"   链接: {url}")
            
            if not results:
                output_lines.append("未找到相关结果。建议尝试其他关键词。")
            
            return ToolResult.success_result(
                output="\n".join(output_lines),
                data={
                    "query": query,
                    "results": results
                }
            )
            
        except Exception as e:
            return ToolResult.error_result(f"DuckDuckGo 搜索失败: {str(e)}")

