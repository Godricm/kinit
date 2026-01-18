"""
LangChain 客户端工厂测试
"""

import pytest
from core.model_runtime_langchain.factory import LangChainClientFactory
from langchain_openai import ChatOpenAI
from langchain_anthropic import ChatAnthropic
from langchain_community.chat_models import ChatOllama


class TestLangChainClientFactory:
    """测试 LangChain 客户端工厂"""
    
    def test_create_openai_client(self):
        """测试创建 OpenAI 客户端"""
        model = LangChainClientFactory.create_chat_model(
            provider_type="openai",
            model_name="gpt-3.5-turbo",
            temperature=0.7,
            api_key="test-key"
        )
        assert isinstance(model, ChatOpenAI)
        assert model.model_name == "gpt-3.5-turbo"
        assert model.temperature == 0.7
    
    def test_create_anthropic_client(self):
        """测试创建 Anthropic 客户端"""
        model = LangChainClientFactory.create_chat_model(
            provider_type="anthropic",
            model_name="claude-3-opus-20240229",
            temperature=0.7,
            api_key="test-key"
        )
        assert isinstance(model, ChatAnthropic)
        assert model.model == "claude-3-opus-20240229"
    
    def test_create_ollama_client(self):
        """测试创建 Ollama 客户端"""
        model = LangChainClientFactory.create_chat_model(
            provider_type="ollama",
            model_name="deepseek-r1:7b",
            temperature=0.7,
            api_base="http://localhost:11434"
        )
        assert isinstance(model, ChatOllama)
        assert model.model == "deepseek-r1:7b"
    
    def test_create_qwen_client(self):
        """测试创建 Qwen 客户端（OpenAI 兼容）"""
        model = LangChainClientFactory.create_chat_model(
            provider_type="qwen",
            model_name="qwen-turbo",
            temperature=0.7,
            api_key="test-key",
            api_base="https://dashscope.aliyuncs.com/compatible-mode/v1"
        )
        assert isinstance(model, ChatOpenAI)
        assert model.model_name == "qwen-turbo"
    
    def test_create_glm_client(self):
        """测试创建 GLM 客户端（OpenAI 兼容）"""
        model = LangChainClientFactory.create_chat_model(
            provider_type="glm",
            model_name="glm-4",
            temperature=0.7,
            api_key="test-key",
            api_base="https://open.bigmodel.cn/api/paas/v4"
        )
        assert isinstance(model, ChatOpenAI)
        assert model.model_name == "glm-4"
    
    def test_create_deepseek_client(self):
        """测试创建 DeepSeek 客户端（OpenAI 兼容）"""
        model = LangChainClientFactory.create_chat_model(
            provider_type="deepseek",
            model_name="deepseek-chat",
            temperature=0.7,
            api_key="test-key",
            api_base="https://api.deepseek.com/v1"
        )
        assert isinstance(model, ChatOpenAI)
        assert model.model_name == "deepseek-chat"
    
    def test_unsupported_provider(self):
        """测试不支持的提供商"""
        with pytest.raises(ValueError, match="不支持的提供商类型"):
            LangChainClientFactory.create_chat_model(
                provider_type="unknown_provider",
                model_name="test-model",
                temperature=0.7,
                api_key="test-key"
            )
    
    def test_openai_compatible_missing_api_base(self):
        """测试 OpenAI 兼容提供商缺少 api_base"""
        with pytest.raises(ValueError, match="需要指定 api_base"):
            LangChainClientFactory.create_chat_model(
                provider_type="qwen",
                model_name="qwen-turbo",
                temperature=0.7,
                api_key="test-key"
                # 缺少 api_base
            )
    
    def test_openai_compatible_missing_api_key(self):
        """测试 OpenAI 兼容提供商缺少 api_key"""
        with pytest.raises(ValueError, match="需要指定 api_key"):
            LangChainClientFactory.create_chat_model(
                provider_type="qwen",
                model_name="qwen-turbo",
                temperature=0.7,
                api_base="https://dashscope.aliyuncs.com/compatible-mode/v1"
                # 缺少 api_key
            )








