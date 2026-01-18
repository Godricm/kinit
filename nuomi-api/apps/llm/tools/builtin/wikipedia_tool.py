#!/usr/bin/python
# -*- coding: utf-8 -*-
# @version        : 1.0
# @Create Time    : 2026/01/18
# @File           : wikipedia_tool.py
# @IDE            : PyCharm
# @desc           : Wikipedia工具

from typing import List, Dict, Any
import httpx
from loguru import logger

from ..base import BaseTool, ToolParameter, ToolParameterType, ToolResult


class WikipediaTool(BaseTool):
    """
    Wikipedia工具
    
    查询Wikipedia获取知识信息
    """
    
    @property
    def name(self) -> str:
        return "wikipedia"
    
    @property
    def label(self) -> str:
        return "维基百科"
    
    @property
    def description(self) -> str:
        return """查询维基百科获取知识信息。适用于查询人物、地点、事件、概念等百科知识。
支持中文和英文查询。
示例：'爱因斯坦'、'量子力学'、'北京'"""
    
    @property
    def category(self) -> str:
        return "search"
    
    @property
    def parameters(self) -> List[ToolParameter]:
        return [
            ToolParameter(
                name="query",
                type=ToolParameterType.STRING,
                description="要查询的关键词",
                required=True
            ),
            ToolParameter(
                name="language",
                type=ToolParameterType.STRING,
                description="语言代码",
                required=False,
                default="zh",
                enum=["zh", "en", "ja", "ko", "fr", "de"]
            ),
            ToolParameter(
                name="sentences",
                type=ToolParameterType.INTEGER,
                description="返回的句子数量",
                required=False,
                default=5
            ),
        ]
    
    async def execute(
        self,
        query: str,
        language: str = "zh",
        sentences: int = 5,
        **kwargs
    ) -> ToolResult:
        """查询Wikipedia"""
        try:
            # Wikipedia API URL
            api_url = f"https://{language}.wikipedia.org/api/rest_v1/page/summary/{query}"
            
            async with httpx.AsyncClient(timeout=30) as client:
                # 首先尝试直接获取页面摘要
                response = await client.get(
                    api_url,
                    headers={"Accept": "application/json"},
                    follow_redirects=True
                )
                
                if response.status_code == 404:
                    # 页面不存在，尝试搜索
                    return await self._search_wikipedia(client, query, language, sentences)
                
                response.raise_for_status()
                data = response.json()
            
            # 解析结果
            title = data.get("title", query)
            extract = data.get("extract", "")
            description = data.get("description", "")
            page_url = data.get("content_urls", {}).get("desktop", {}).get("page", "")
            thumbnail = data.get("thumbnail", {}).get("source", "")
            
            # 限制内容长度
            if len(extract) > 1000:
                # 按句子截取
                sentences_list = extract.split("。")
                extract = "。".join(sentences_list[:sentences]) + "。"
            
            output = f"# {title}\n\n"
            if description:
                output += f"*{description}*\n\n"
            output += extract
            if page_url:
                output += f"\n\n更多信息: {page_url}"
            
            return ToolResult.success_result(
                output=output,
                data={
                    "title": title,
                    "description": description,
                    "extract": extract,
                    "url": page_url,
                    "thumbnail": thumbnail,
                    "language": language
                }
            )
            
        except httpx.HTTPStatusError as e:
            if e.response.status_code == 404:
                return ToolResult.error_result(f"未找到 '{query}' 的Wikipedia页面")
            return ToolResult.error_result(f"Wikipedia API 错误: {e.response.status_code}")
        except Exception as e:
            logger.error(f"Wikipedia 查询失败: {str(e)}")
            return ToolResult.error_result(f"查询失败: {str(e)}")
    
    async def _search_wikipedia(
        self,
        client: httpx.AsyncClient,
        query: str,
        language: str,
        sentences: int
    ) -> ToolResult:
        """搜索Wikipedia"""
        try:
            # 使用 Wikipedia 搜索 API
            search_url = f"https://{language}.wikipedia.org/w/api.php"
            
            response = await client.get(
                search_url,
                params={
                    "action": "query",
                    "list": "search",
                    "srsearch": query,
                    "format": "json",
                    "srlimit": 5
                }
            )
            response.raise_for_status()
            data = response.json()
            
            search_results = data.get("query", {}).get("search", [])
            
            if not search_results:
                return ToolResult.error_result(f"未找到与 '{query}' 相关的Wikipedia页面")
            
            # 获取第一个结果的详细信息
            first_result = search_results[0]
            title = first_result.get("title", "")
            
            # 递归调用获取页面摘要
            return await self.execute(title, language, sentences)
            
        except Exception as e:
            return ToolResult.error_result(f"Wikipedia 搜索失败: {str(e)}")

