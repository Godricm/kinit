#!/usr/bin/python
# -*- coding: utf-8 -*-
# @version        : 1.0
# @Create Time    : 2025/01/07
# @File           : provider_test.py
# @IDE            : PyCharm
# @desc           : 提供商连接测试服务

import httpx
from typing import Any
from core.exception import CustomException
from utils import status
from ..schemas.provider import ProviderConfig


class ProviderConnectionTester:
    """提供商连接测试器"""
    
    @staticmethod
    async def test_openai(config: ProviderConfig) -> dict:
        """
        测试 OpenAI 连接
        
        :param config: 提供商配置
        :return: 测试结果
        """
        # Ollama本地部署不需要API Key，其他提供商需要
        # 如果有API Key就进行验证，没有也允许（用于Ollama等本地服务）
        
        base_url = config.base_url or "https://api.openai.com/v1"
        
        try:
            async with httpx.AsyncClient(timeout=10.0) as client:
                # 构建headers，Ollama本地部署不需要Authorization
                headers = {"Content-Type": "application/json"}
                if config.api_key:
                    headers["Authorization"] = f"Bearer {config.api_key}"
                
                # 测试列出模型接口
                response = await client.get(
                    f"{base_url}/models",
                    headers=headers
                )
                
                if response.status_code == 200:
                    return {
                        "success": True,
                        "message": "连接成功",
                        "data": response.json()
                    }
                elif response.status_code == 401:
                    raise CustomException("API Key 无效或已过期", code=status.HTTP_ERROR)
                elif response.status_code == 403:
                    raise CustomException("API Key 无权限访问", code=status.HTTP_ERROR)
                else:
                    error_msg = response.json().get("error", {}).get("message", "连接失败")
                    raise CustomException(f"连接失败: {error_msg}", code=status.HTTP_ERROR)
        
        except httpx.TimeoutException:
            raise CustomException("连接超时，请检查网络或 Base URL", code=status.HTTP_ERROR)
        except httpx.ConnectError:
            raise CustomException("无法连接到服务器，请检查 Base URL", code=status.HTTP_ERROR)
        except Exception as e:
            if isinstance(e, CustomException):
                raise
            raise CustomException(f"连接测试失败: {str(e)}", code=status.HTTP_ERROR)
    
    @staticmethod
    async def test_anthropic(config: ProviderConfig) -> dict:
        """
        测试 Anthropic 连接
        
        :param config: 提供商配置
        :return: 测试结果
        """
        if not config.api_key:
            raise CustomException("API Key 不能为空", code=status.HTTP_ERROR)
        
        base_url = config.base_url or "https://api.anthropic.com/v1"
        
        try:
            async with httpx.AsyncClient(timeout=10.0) as client:
                # 测试列出消息接口
                response = await client.get(
                    f"{base_url}/messages",
                    headers={
                        "x-api-key": config.api_key,
                        "anthropic-version": "2023-06-01",
                        "Content-Type": "application/json"
                    }
                )
                
                # Anthropic API 可能返回 404 对于某些端点，我们使用一个更简单的测试
                # 尝试创建一个简单的请求来验证密钥
                test_response = await client.post(
                    f"{base_url}/messages",
                    headers={
                        "x-api-key": config.api_key,
                        "anthropic-version": "2023-06-01",
                        "Content-Type": "application/json"
                    },
                    json={
                        "model": "claude-3-haiku-20240307",
                        "max_tokens": 10,
                        "messages": [{"role": "user", "content": "Hi"}]
                    }
                )
                
                if test_response.status_code == 200:
                    return {
                        "success": True,
                        "message": "连接成功",
                        "data": test_response.json()
                    }
                elif test_response.status_code == 401:
                    raise CustomException("API Key 无效或已过期", code=status.HTTP_ERROR)
                elif test_response.status_code == 403:
                    raise CustomException("API Key 无权限访问", code=status.HTTP_ERROR)
                else:
                    error_msg = "连接失败"
                    try:
                        error_data = test_response.json()
                        error_msg = error_data.get("error", {}).get("message", error_msg)
                    except:
                        pass
                    raise CustomException(f"连接失败: {error_msg}", code=status.HTTP_ERROR)
        
        except httpx.TimeoutException:
            raise CustomException("连接超时，请检查网络或 Base URL", code=status.HTTP_ERROR)
        except httpx.ConnectError:
            raise CustomException("无法连接到服务器，请检查 Base URL", code=status.HTTP_ERROR)
        except Exception as e:
            if isinstance(e, CustomException):
                raise
            raise CustomException(f"连接测试失败: {str(e)}", code=status.HTTP_ERROR)
    
    @staticmethod
    async def test_provider(provider_type: str, config: ProviderConfig) -> dict:
        """
        测试提供商连接
        
        :param provider_type: 提供商类型
        :param config: 提供商配置
        :return: 测试结果
        """
        # 标准化provider_type：去除空格并转为小写
        provider_type = provider_type.strip().lower() if provider_type else ""
        
        # OpenAI兼容的提供商（使用OpenAI的测试方法）
        openai_compatible_providers = {
            "openai", "qwen", "glm", "moonshot", "yi", "deepseek", "mistral", "ollama"
        }
        
        if provider_type in openai_compatible_providers:
            return await ProviderConnectionTester.test_openai(config)
        elif provider_type == "anthropic":
            return await ProviderConnectionTester.test_anthropic(config)
        elif provider_type == "custom":
            # 自定义提供商暂时返回成功
            return {
                "success": True,
                "message": "自定义提供商连接测试暂不支持",
                "data": None
            }
        else:
            raise CustomException(f"不支持的提供商类型: {provider_type}", code=status.HTTP_ERROR)

    @staticmethod
    async def fetch_openai_models(config: ProviderConfig) -> dict:
        """获取 OpenAI 模型列表"""
        base_url = config.base_url or "https://api.openai.com/v1"

        try:
            async with httpx.AsyncClient(timeout=10.0) as client:
                # 构建headers，Ollama本地部署不需要Authorization
                headers = {"Content-Type": "application/json"}
                if config.api_key:
                    headers["Authorization"] = f"Bearer {config.api_key}"
                
                response = await client.get(
                    f"{base_url}/models",
                    headers=headers
                )

                if response.status_code == 200:
                    return response.json()
                elif response.status_code == 401:
                    raise CustomException("API Key 无效或已过期", code=status.HTTP_ERROR)
                elif response.status_code == 403:
                    raise CustomException("API Key 无权限访问", code=status.HTTP_ERROR)
                else:
                    error_msg = response.json().get("error", {}).get("message", "获取模型列表失败")
                    raise CustomException(f"获取模型列表失败: {error_msg}", code=status.HTTP_ERROR)

        except httpx.TimeoutException:
            raise CustomException("连接超时，请检查网络或 Base URL", code=status.HTTP_ERROR)
        except httpx.ConnectError:
            raise CustomException("无法连接到服务器，请检查 Base URL", code=status.HTTP_ERROR)
        except Exception as e:
            if isinstance(e, CustomException):
                raise
            raise CustomException(f"获取模型列表失败: {str(e)}", code=status.HTTP_ERROR)

    @staticmethod
    async def fetch_anthropic_models(config: ProviderConfig) -> dict:
        """获取 Anthropic 模型列表（Anthropic 没有公开的模型列表 API，返回预定义列表）"""
        # Anthropic 没有公开的模型列表 API
        # 返回预定义的模型列表
        return {
            "data": [
                {"id": "claude-3-5-sonnet-20241022", "name": "Claude 3.5 Sonnet"},
                {"id": "claude-3-opus-20240229", "name": "Claude 3 Opus"},
                {"id": "claude-3-sonnet-20240229", "name": "Claude 3 Sonnet"},
                {"id": "claude-3-haiku-20240307", "name": "Claude 3 Haiku"},
            ]
        }

    @staticmethod
    async def fetch_ollama_models(config: ProviderConfig) -> dict:
        """获取 Ollama 模型列表（使用Ollama原生API）"""
        base_url = config.base_url or "http://localhost:11434"
        # 移除末尾的/v1（如果有）
        if base_url.endswith("/v1"):
            base_url = base_url[:-3]
        
        try:
            async with httpx.AsyncClient(timeout=10.0) as client:
                # 使用Ollama原生API: /api/tags
                response = await client.get(f"{base_url}/api/tags")
                
                if response.status_code == 200:
                    ollama_data = response.json()
                    # 转换为标准格式
                    models = []
                    for model in ollama_data.get("models", []):
                        models.append({
                            "id": model.get("name") or model.get("model"),
                            "object": "model",
                            "created": 0,
                            "owned_by": "ollama"
                        })
                    return {"data": models}
                else:
                    raise CustomException(f"获取Ollama模型列表失败: HTTP {response.status_code}", code=status.HTTP_ERROR)
        
        except httpx.TimeoutException:
            raise CustomException("连接Ollama超时，请检查Ollama服务是否运行", code=status.HTTP_ERROR)
        except httpx.ConnectError:
            raise CustomException("无法连接到Ollama服务，请检查Base URL或确保Ollama正在运行", code=status.HTTP_ERROR)
        except Exception as e:
            if isinstance(e, CustomException):
                raise
            raise CustomException(f"获取Ollama模型列表失败: {str(e)}", code=status.HTTP_ERROR)

    @staticmethod
    async def fetch_provider_models(provider_type: str, config: ProviderConfig) -> dict:
        """获取提供商模型列表"""
        # 标准化provider_type：去除空格并转为小写
        provider_type = provider_type.strip().lower() if provider_type else ""
        
        # Ollama使用原生API
        if provider_type == "ollama":
            return await ProviderConnectionTester.fetch_ollama_models(config)
        
        # OpenAI兼容的提供商（使用OpenAI的方法获取模型列表）
        openai_compatible_providers = {
            "openai", "qwen", "glm", "moonshot", "yi", "deepseek", "mistral"
        }
        
        if provider_type in openai_compatible_providers:
            return await ProviderConnectionTester.fetch_openai_models(config)
        elif provider_type == "anthropic":
            return await ProviderConnectionTester.fetch_anthropic_models(config)
        elif provider_type == "custom":
            # 自定义提供商返回空列表
            return {"data": []}
        else:
            return {"data": []}








