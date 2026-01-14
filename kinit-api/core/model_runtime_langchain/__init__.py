"""
LangChain 统一 LLM 客户端模块

这个模块提供了基于 LangChain 的统一 LLM 接口，支持:
- OpenAI 及其兼容提供商 (Qwen, GLM, Moonshot, Yi, DeepSeek, Mistral)
- Anthropic Claude
- Ollama 本地模型
- 未来可扩展更多提供商 (Google Gemini, 百度文心等)

使用方式:
    from core.model_runtime_langchain import LangChainClientFactory, LangChainChatClient
    
    # 创建客户端
    chat_model = LangChainClientFactory.create_chat_model(
        provider_type="openai",
        model_name="gpt-3.5-turbo",
        temperature=0.7,
        api_key="your-api-key"
    )
    
    # 使用客户端
    client = LangChainChatClient(chat_model)
    response = await client.chat(messages=[...], system_prompt="...")
"""

from .factory import LangChainClientFactory
from .chat_client import LangChainChatClient
from .adapter import LangChainAdapter

__all__ = ["LangChainClientFactory", "LangChainChatClient", "LangChainAdapter"]
