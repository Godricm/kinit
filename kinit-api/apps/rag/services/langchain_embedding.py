#!/usr/bin/python
# -*- coding: utf-8 -*-
# @version        : 1.0
# @Create Time    : 2026/01/14
# @File           : langchain_embedding.py
# @IDE            : PyCharm
# @desc           : 可配置的Embedding服务（基于LangChain）

from typing import Dict, Any, Optional, List
from enum import Enum

# Lazy imports - 延迟导入LangChain依赖
try:
    from langchain_openai import OpenAIEmbeddings
    from langchain_huggingface import HuggingFaceEmbeddings
    from langchain_community.embeddings import (
        CohereEmbeddings,
        DashScopeEmbeddings,  # 阿里通义
        QianfanEmbeddingsEndpoint,  # 百度文心
    )
    from langchain_core.embeddings import Embeddings
    LANGCHAIN_AVAILABLE = True
except ImportError:
    LANGCHAIN_AVAILABLE = False
    # 定义占位符类型
    OpenAIEmbeddings = None
    HuggingFaceEmbeddings = None
    CohereEmbeddings = None
    DashScopeEmbeddings = None
    QianfanEmbeddingsEndpoint = None
    Embeddings = Any


class EmbeddingProvider(str, Enum):
    """Embedding提供商枚举"""
    OPENAI = "openai"
    HUGGINGFACE = "huggingface"
    COHERE = "cohere"
    DASHSCOPE = "dashscope"  # 阿里通义
    QIANFAN = "qianfan"  # 百度文心
    ZHIPUAI = "zhipuai"  # 智谱AI


class EmbeddingConfig:
    """Embedding配置类"""
    
    # 预设配置推荐
    PRESETS = {
        "high_quality": {
            "provider": EmbeddingProvider.OPENAI,
            "model": "text-embedding-3-large",
            "dimension": 3072,
            "description": "最高质量，适合精度要求高的场景",
            "cost": "高"
        },
        "balanced": {
            "provider": EmbeddingProvider.OPENAI,
            "model": "text-embedding-3-small",
            "dimension": 1536,
            "description": "性价比最佳，推荐大多数场景",
            "cost": "中"
        },
        "cost_effective": {
            "provider": EmbeddingProvider.HUGGINGFACE,
            "model": "BAAI/bge-m3",
            "dimension": 1024,
            "description": "本地部署，无API费用",
            "cost": "无"
        },
        "chinese_optimized": {
            "provider": EmbeddingProvider.DASHSCOPE,
            "model": "text-embedding-v2",
            "dimension": 1536,
            "description": "中文优化，国内访问快",
            "cost": "低"
        }
    }
    
    @classmethod
    def get_default_config(cls, provider: EmbeddingProvider) -> Dict[str, Any]:
        """获取提供商的默认配置"""
        defaults = {
            EmbeddingProvider.OPENAI: {
                "model": "text-embedding-3-small",
                "dimension": 1536,
                "batch_size": 100,
                "timeout": 30,
                "max_retries": 3,
                "normalize": True
            },
            EmbeddingProvider.HUGGINGFACE: {
                "model": "BAAI/bge-m3",
                "dimension": 1024,
                "use_gpu": False,
                "normalize": True,
                "batch_size": 32
            },
            EmbeddingProvider.COHERE: {
                "model": "embed-multilingual-v3.0",
                "dimension": 1024,
                "batch_size": 96
            },
            EmbeddingProvider.DASHSCOPE: {
                "model": "text-embedding-v2",
                "dimension": 1536,
                "batch_size": 25
            },
            EmbeddingProvider.QIANFAN: {
                "model": "embedding-v1",
                "dimension": 384,
                "batch_size": 16
            }
        }
        return defaults.get(provider, {})


class ConfigurableEmbeddingFactory:
    """
    可配置的Embedding工厂
    支持多种提供商和模型的灵活配置
    """
    
    @classmethod
    def create_embeddings(
        cls,
        provider: str,
        model: str,
        api_key: Optional[str] = None,
        api_base: Optional[str] = None,
        dimension: Optional[int] = None,
        normalize: bool = True,
        use_gpu: bool = False,
        batch_size: Optional[int] = None,
        timeout: int = 30,
        max_retries: int = 3,
        **kwargs
    ) -> Embeddings:
        """
        根据配置创建Embedding实例
        
        Args:
            provider: 提供商名称 (openai/huggingface/cohere/dashscope/qianfan)
            model: 模型名称
            api_key: API密钥（商业API需要）
            api_base: 自定义API地址（可选）
            dimension: 向量维度（部分模型支持自定义）
            normalize: 是否归一化向量
            use_gpu: 是否使用GPU（本地模型）
            batch_size: 批处理大小
            timeout: 超时时间（秒）
            max_retries: 最大重试次数
            **kwargs: 其他自定义参数
            
        Returns:
            Embeddings: LangChain Embeddings实例
            
        Raises:
            ValueError: 不支持的提供商或配置错误
            ImportError: LangChain依赖未安装
        """
        
        if not LANGCHAIN_AVAILABLE:
            raise ImportError(
                "LangChain依赖未安装，请运行: "
                "pip install langchain langchain-openai langchain-community langchain-huggingface"
            )
        
        provider = EmbeddingProvider(provider)  # 验证提供商
        
        if provider == EmbeddingProvider.OPENAI:
            return cls._create_openai_embeddings(
                model=model,
                api_key=api_key,
                api_base=api_base,
                dimension=dimension,
                timeout=timeout,
                max_retries=max_retries,
                **kwargs
            )
        
        elif provider == EmbeddingProvider.HUGGINGFACE:
            return cls._create_huggingface_embeddings(
                model=model,
                use_gpu=use_gpu,
                normalize=normalize,
                **kwargs
            )
        
        elif provider == EmbeddingProvider.COHERE:
            return cls._create_cohere_embeddings(
                model=model,
                api_key=api_key,
                **kwargs
            )
        
        elif provider == EmbeddingProvider.DASHSCOPE:
            return cls._create_dashscope_embeddings(
                model=model,
                api_key=api_key,
                **kwargs
            )
        
        elif provider == EmbeddingProvider.QIANFAN:
            return cls._create_qianfan_embeddings(
                model=model,
                ak=kwargs.get('ak'),
                sk=kwargs.get('sk'),
                **kwargs
            )
        
        else:
            raise ValueError(f"不支持的Embedding提供商: {provider}")
    
    @staticmethod
    def _create_openai_embeddings(
        model: str,
        api_key: Optional[str],
        api_base: Optional[str],
        dimension: Optional[int],
        timeout: int,
        max_retries: int,
        **kwargs
    ) -> OpenAIEmbeddings:
        """创建OpenAI Embeddings"""
        config = {
            "model": model,
            "timeout": timeout,
            "max_retries": max_retries,
        }
        
        if api_key:
            config["api_key"] = api_key
        if api_base:
            config["base_url"] = api_base
        if dimension:
            config["dimensions"] = dimension
        
        return OpenAIEmbeddings(**config)
    
    @staticmethod
    def _create_huggingface_embeddings(
        model: str,
        use_gpu: bool,
        normalize: bool,
        **kwargs
    ) -> HuggingFaceEmbeddings:
        """创建HuggingFace Embeddings（本地模型）"""
        return HuggingFaceEmbeddings(
            model_name=model,
            model_kwargs={
                'device': 'cuda' if use_gpu else 'cpu'
            },
            encode_kwargs={
                'normalize_embeddings': normalize,
                'batch_size': kwargs.get('batch_size', 32)
            }
        )
    
    @staticmethod
    def _create_cohere_embeddings(
        model: str,
        api_key: Optional[str],
        **kwargs
    ) -> CohereEmbeddings:
        """创建Cohere Embeddings"""
        if not api_key:
            raise ValueError("Cohere需要提供api_key")
        
        return CohereEmbeddings(
            model=model,
            cohere_api_key=api_key,
            user_agent="kinit-rag"
        )
    
    @staticmethod
    def _create_dashscope_embeddings(
        model: str,
        api_key: Optional[str],
        **kwargs
    ) -> DashScopeEmbeddings:
        """创建阿里通义Embeddings"""
        if not api_key:
            raise ValueError("阿里通义需要提供api_key")
        
        return DashScopeEmbeddings(
            model=model,
            dashscope_api_key=api_key
        )
    
    @staticmethod
    def _create_qianfan_embeddings(
        model: str,
        ak: Optional[str],
        sk: Optional[str],
        **kwargs
    ) -> QianfanEmbeddingsEndpoint:
        """创建百度文心Embeddings"""
        if not ak or not sk:
            raise ValueError("百度文心需要提供ak和sk")
        
        return QianfanEmbeddingsEndpoint(
            model=model,
            qianfan_ak=ak,
            qianfan_sk=sk
        )
    
    @classmethod
    async def test_connection(
        cls,
        provider: str,
        model: str,
        api_key: Optional[str] = None,
        **kwargs
    ) -> Dict[str, Any]:
        """
        测试Embedding配置是否可用
        
        Returns:
            {
                "success": bool,
                "dimension": int,
                "message": str,
                "latency_ms": float
            }
        """
        import time
        try:
            embeddings = cls.create_embeddings(
                provider=provider,
                model=model,
                api_key=api_key,
                **kwargs
            )
            
            # 测试向量化
            test_text = "测试文本 test text"
            start_time = time.time()
            vector = await embeddings.aembed_query(test_text)
            latency_ms = (time.time() - start_time) * 1000
            
            return {
                "success": True,
                "dimension": len(vector),
                "message": "连接成功",
                "latency_ms": round(latency_ms, 2)
            }
        except Exception as e:
            return {
                "success": False,
                "dimension": 0,
                "message": f"连接失败: {str(e)}",
                "latency_ms": 0
            }
    
    @classmethod
    def get_available_models(cls, provider: str) -> List[Dict[str, Any]]:
        """获取提供商的可用模型列表"""
        models_map = {
            "openai": [
                {
                    "value": "text-embedding-3-small",
                    "label": "text-embedding-3-small (推荐)",
                    "dimension": 1536,
                    "price": "$0.02/1M tokens",
                    "description": "性价比最佳，适合大多数场景"
                },
                {
                    "value": "text-embedding-3-large",
                    "label": "text-embedding-3-large (高质量)",
                    "dimension": 3072,
                    "price": "$0.13/1M tokens",
                    "description": "最高质量，适合精度要求高的场景"
                },
                {
                    "value": "text-embedding-ada-002",
                    "label": "text-embedding-ada-002",
                    "dimension": 1536,
                    "price": "$0.10/1M tokens",
                    "description": "上一代模型"
                }
            ],
            "huggingface": [
                {
                    "value": "BAAI/bge-m3",
                    "label": "BGE-M3 (多语言)",
                    "dimension": 1024,
                    "price": "免费",
                    "description": "多语言支持，推荐"
                },
                {
                    "value": "BAAI/bge-large-zh-v1.5",
                    "label": "BGE-Large-zh (中文)",
                    "dimension": 1024,
                    "price": "免费",
                    "description": "中文优化"
                },
                {
                    "value": "thenlper/gte-large-zh",
                    "label": "GTE-Large (中文)",
                    "dimension": 1024,
                    "price": "免费",
                    "description": "阿里达摩院开源"
                },
                {
                    "value": "moka-ai/m3e-base",
                    "label": "M3E-Base (中文)",
                    "dimension": 768,
                    "price": "免费",
                    "description": "轻量级中文模型"
                }
            ],
            "cohere": [
                {
                    "value": "embed-multilingual-v3.0",
                    "label": "Embed Multilingual v3.0",
                    "dimension": 1024,
                    "price": "$0.10/1M tokens",
                    "description": "多语言支持"
                },
                {
                    "value": "embed-english-v3.0",
                    "label": "Embed English v3.0",
                    "dimension": 1024,
                    "price": "$0.10/1M tokens",
                    "description": "英文优化"
                }
            ],
            "dashscope": [
                {
                    "value": "text-embedding-v2",
                    "label": "Text Embedding v2",
                    "dimension": 1536,
                    "price": "¥0.0007/千tokens",
                    "description": "阿里通义千问"
                }
            ],
            "qianfan": [
                {
                    "value": "embedding-v1",
                    "label": "Embedding v1",
                    "dimension": 384,
                    "price": "¥0.002/千tokens",
                    "description": "百度文心一言"
                }
            ]
        }
        
        return models_map.get(provider, [])

