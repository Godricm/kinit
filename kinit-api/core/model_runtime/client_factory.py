#!/usr/bin/python
# -*- coding: utf-8 -*-
# @version        : 1.0
# @Create Time    : 2026/01/12
# @File           : client_factory.py
# @IDE            : PyCharm
# @desc           : LLM 客户端工厂

from typing import Dict, Any, Optional
from core.model_runtime.client import LLMClient
from core.model_runtime.openai_client import OpenAIClient
from core.model_runtime.anthropic_client import AnthropicClient

# LangChain 集成（可选，作为全局开关）
USE_LANGCHAIN = False  # 设置为 True 启用 LangChain
try:
    if USE_LANGCHAIN:
        from core.model_runtime_langchain import LangChainAdapter
except ImportError:
    USE_LANGCHAIN = False


class ProviderType:
    """提供商类型常量"""
    # 国际提供商
    OPENAI = "openai"
    ANTHROPIC = "anthropic"
    
    # 国产提供商（兼容OpenAI格式）
    QWEN = "qwen"              # 阿里云通义千问
    GLM = "glm"                # 智谱AI GLM
    MOONSHOT = "moonshot"      # 月之暗面 Kimi
    YI = "yi"                  # 零一万物 Yi
    DEEPSEEK = "deepseek"      # 深度求索 DeepSeek
    
    # 国际提供商（兼容OpenAI格式）
    MISTRAL = "mistral"        # Mistral AI
    
    # 本地部署方案（兼容OpenAI格式）
    OLLAMA = "ollama"          # Ollama本地部署
    
    # 自定义
    CUSTOM = "custom"


class LLMClientFactory:
    """LLM 客户端工厂类"""
    
    # 兼容OpenAI格式的提供商列表
    OPENAI_COMPATIBLE_PROVIDERS = {
        ProviderType.OPENAI,
        ProviderType.QWEN,
        ProviderType.GLM,
        ProviderType.MOONSHOT,
        ProviderType.YI,
        ProviderType.DEEPSEEK,
        ProviderType.MISTRAL,
        ProviderType.OLLAMA,
    }
    
    # 各提供商的默认Base URL配置
    DEFAULT_BASE_URLS = {
        ProviderType.OPENAI: "https://api.openai.com/v1",
        ProviderType.ANTHROPIC: "https://api.anthropic.com",
        
        # 国产LLM API地址
        ProviderType.QWEN: "https://dashscope.aliyuncs.com/compatible-mode/v1",
        ProviderType.GLM: "https://open.bigmodel.cn/api/paas/v4",
        ProviderType.MOONSHOT: "https://api.moonshot.cn/v1",
        ProviderType.YI: "https://api.lingyiwanwu.com/v1",
        ProviderType.DEEPSEEK: "https://api.deepseek.com/v1",
        
        # 国际LLM API地址
        ProviderType.MISTRAL: "https://api.mistral.ai/v1",
        
        # 本地部署默认地址
        ProviderType.OLLAMA: "http://localhost:11434/v1",
    }
    
    # 各提供商的显示名称（中英文）
    PROVIDER_NAMES = {
        ProviderType.OPENAI: "OpenAI (GPT系列)",
        ProviderType.ANTHROPIC: "Anthropic (Claude系列)",
        ProviderType.QWEN: "阿里云通义千问 (Qwen)",
        ProviderType.GLM: "智谱AI (ChatGLM)",
        ProviderType.MOONSHOT: "月之暗面 (Kimi)",
        ProviderType.YI: "零一万物 (Yi)",
        ProviderType.DEEPSEEK: "深度求索 (DeepSeek)",
        ProviderType.MISTRAL: "Mistral AI",
        ProviderType.OLLAMA: "Ollama (本地部署)",
        ProviderType.CUSTOM: "自定义提供商",
    }
    
    # 各提供商的特点描述
    PROVIDER_DESCRIPTIONS = {
        ProviderType.OPENAI: "行业标杆，能力最全面，支持GPT-4/GPT-3.5等模型",
        ProviderType.ANTHROPIC: "安全性业界领先，支持Claude-3.5-Sonnet等模型，长文本处理能力强",
        ProviderType.QWEN: "阿里巴巴达摩院开发，中文能力极强，支持多模态，性价比高",
        ProviderType.GLM: "清华大学KEG实验室和智谱AI联合开发，中英文双语能力优秀",
        ProviderType.MOONSHOT: "超长上下文（200K tokens），长文档分析、长对话记忆能力突出",
        ProviderType.YI: "李开复创立的零一万物公司开发，多语言支持，性能优异",
        ProviderType.DEEPSEEK: "2024年12月最新发布，性能对标GPT-4，数学、编码、中文任务表现优异",
        ProviderType.MISTRAL: "法国明星AI公司，开源与商业模型并存，性价比高",
        ProviderType.OLLAMA: "一键部署本地LLM，支持LLaMA/Mistral/Qwen等多种开源模型",
        ProviderType.CUSTOM: "自定义提供商配置",
    }
    
    @classmethod
    def create_client(
        cls,
        provider_type: str,
        api_key: str,
        base_url: Optional[str] = None,
        **kwargs
    ) -> LLMClient:
        """
        创建 LLM 客户端
        
        :param provider_type: 提供商类型
        :param api_key: API Key
        :param base_url: Base URL（可选，使用默认值）
        :param kwargs: 其他配置参数
        :return: LLM 客户端实例
        :raises ValueError: 不支持的提供商类型
        """
        # 标准化provider_type：去除空格并转为小写
        provider_type = provider_type.strip().lower() if provider_type else ""
        
        # 如果未提供base_url，使用默认值
        if base_url is None:
            base_url = cls.DEFAULT_BASE_URLS.get(provider_type)
        
        # ===== LangChain 集成点（全局开关） =====
        if USE_LANGCHAIN:
            # 使用 LangChain 适配器（兼容原有接口）
            return LangChainAdapter(
                provider_type=provider_type,
                api_key=api_key,
                base_url=base_url,
                **kwargs
            )
        # ===== 原有逻辑（保持不变） =====
        
        # 兼容OpenAI格式的提供商
        if provider_type in cls.OPENAI_COMPATIBLE_PROVIDERS:
            return OpenAIClient(
                api_key=api_key,
                base_url=base_url,
                organization_id=kwargs.get("organization_id")
            )
        
        # Anthropic（自定义格式）
        elif provider_type == ProviderType.ANTHROPIC:
            return AnthropicClient(
                api_key=api_key,
                base_url=base_url
            )
        
        # 不支持的提供商类型
        else:
            raise ValueError(f"不支持的提供商类型: {provider_type}")
    
    @classmethod
    def get_provider_config_template(cls, provider_type: str) -> Dict[str, Any]:
        """
        获取提供商配置模板
        
        :param provider_type: 提供商类型
        :return: 配置模板字典
        """
        base_template = {
            "api_key": "",
            "base_url": cls.DEFAULT_BASE_URLS.get(provider_type, ""),
        }
        
        # OpenAI特殊配置
        if provider_type == ProviderType.OPENAI:
            base_template["organization_id"] = ""
        
        return base_template
    
    @classmethod
    def get_all_providers(cls) -> Dict[str, Dict[str, Any]]:
        """
        获取所有支持的提供商信息
        
        :return: 提供商信息字典
        """
        providers = {}
        for provider_type in [
            ProviderType.OPENAI,
            ProviderType.ANTHROPIC,
            ProviderType.QWEN,
            ProviderType.GLM,
            ProviderType.MOONSHOT,
            ProviderType.YI,
            ProviderType.DEEPSEEK,
            ProviderType.MISTRAL,
            ProviderType.OLLAMA,
        ]:
            providers[provider_type] = {
                "name": cls.PROVIDER_NAMES.get(provider_type, provider_type),
                "description": cls.PROVIDER_DESCRIPTIONS.get(provider_type, ""),
                "base_url": cls.DEFAULT_BASE_URLS.get(provider_type, ""),
                "openai_compatible": provider_type in cls.OPENAI_COMPATIBLE_PROVIDERS,
            }
        return providers

