"""
LangChain 客户端工厂

负责根据提供商类型创建对应的 LangChain ChatModel 实例
"""

from typing import Any
from langchain_openai import ChatOpenAI
from langchain_anthropic import ChatAnthropic
from langchain_community.chat_models import ChatOllama


class LangChainClientFactory:
    """统一的 LangChain 客户端工厂"""
    
    # 提供商类型映射
    PROVIDER_MAP = {
        "openai": ChatOpenAI,
        "anthropic": ChatAnthropic,
        "ollama": ChatOllama,
        # OpenAI 兼容提供商
        "qwen": ChatOpenAI,
        "glm": ChatOpenAI,
        "moonshot": ChatOpenAI,
        "yi": ChatOpenAI,
        "deepseek": ChatOpenAI,
        "mistral": ChatOpenAI,
    }
    
    # OpenAI 兼容的提供商列表
    OPENAI_COMPATIBLE_PROVIDERS = [
        "openai",
        "qwen",
        "glm",
        "moonshot",
        "yi",
        "deepseek",
        "mistral",
    ]
    
    @classmethod
    def create_chat_model(
        cls,
        provider_type: str,
        model_name: str,
        temperature: float = 0.7,
        api_key: str | None = None,
        api_base: str | None = None,
        **kwargs: Any
    ) -> Any:
        """
        创建 LangChain ChatModel 实例
        
        Args:
            provider_type: 提供商类型 (openai, anthropic, ollama, qwen, glm, etc.)
            model_name: 模型名称
            temperature: 温度参数
            api_key: API 密钥
            api_base: API 基础地址 (用于自定义端点或兼容提供商)
            **kwargs: 其他配置参数
            
        Returns:
            LangChain ChatModel 实例
            
        Raises:
            ValueError: 不支持的提供商类型
        """
        model_class = cls.PROVIDER_MAP.get(provider_type)
        if not model_class:
            raise ValueError(f"不支持的提供商类型: {provider_type}")
        
        # 转换配置为 LangChain 格式
        langchain_config = cls._convert_config(
            provider_type=provider_type,
            model_name=model_name,
            temperature=temperature,
            api_key=api_key,
            api_base=api_base,
            **kwargs
        )
        
        return model_class(**langchain_config)
    
    @classmethod
    def _convert_config(
        cls,
        provider_type: str,
        model_name: str,
        temperature: float,
        api_key: str | None,
        api_base: str | None,
        **kwargs: Any
    ) -> dict[str, Any]:
        """
        将内部配置转换为 LangChain 配置格式
        
        Args:
            provider_type: 提供商类型
            model_name: 模型名称
            temperature: 温度参数
            api_key: API 密钥
            api_base: API 基础地址
            **kwargs: 其他配置参数
            
        Returns:
            LangChain 配置字典
        """
        if provider_type == "openai":
            config = {
                "model": model_name,
                "temperature": temperature,
                "api_key": api_key,
            }
            # OpenAI 可选自定义 base_url
            if api_base:
                config["base_url"] = api_base
            return config
        
        elif provider_type == "anthropic":
            return {
                "model": model_name,
                "temperature": temperature,
                "anthropic_api_key": api_key,
            }
        
        elif provider_type == "ollama":
            config = {
                "model": model_name,
                "temperature": temperature,
            }
            # Ollama 使用 base_url 指定服务地址
            if api_base:
                config["base_url"] = api_base
            else:
                config["base_url"] = "http://localhost:11434"
            return config
        
        elif provider_type in ["qwen", "glm", "moonshot", "yi", "deepseek", "mistral"]:
            # OpenAI 兼容模式：必须指定 base_url 和 api_key
            if not api_base:
                raise ValueError(f"{provider_type} 提供商需要指定 api_base")
            if not api_key:
                raise ValueError(f"{provider_type} 提供商需要指定 api_key")
            
            return {
                "model": model_name,
                "temperature": temperature,
                "api_key": api_key,
                "base_url": api_base,
            }
        
        else:
            raise ValueError(f"未知的提供商类型: {provider_type}")








