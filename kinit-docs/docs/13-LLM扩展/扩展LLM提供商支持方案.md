# 扩展 LLM 提供商支持方案

## 当前状态

### ✅ 已支持的提供商
1. **OpenAI** - GPT-3.5, GPT-4, GPT-4o 等
2. **Anthropic** - Claude 系列

### 架构说明
```
LLMClient (基类)
├── OpenAIClient
├── AnthropicClient
└── [待扩展]
```

---

## 🎯 可扩展的 LLM 提供商清单

### 🔥 **优先级 1：主流国产 LLM**（推荐优先支持）

#### 1. **阿里云 - 通义千问（Qwen）** 🇨🇳
**官网**：https://dashscope.aliyun.com/
**模型**：
- `qwen-turbo` - 快速版
- `qwen-plus` - 增强版
- `qwen-max` - 旗舰版
- `qwen-vl-plus` - 视觉理解

**API 兼容性**：兼容 OpenAI 格式
**优势**：
- ✅ 中文理解能力强
- ✅ 价格实惠
- ✅ 国内访问快
- ✅ 支持多模态

---

#### 2. **智谱 AI - GLM 系列** 🇨🇳
**官网**：https://open.bigmodel.cn/
**模型**：
- `glm-4` - 最新版本
- `glm-4-flash` - 快速版
- `glm-3-turbo` - 经济版
- `glm-4v` - 视觉版

**API 兼容性**：兼容 OpenAI 格式
**优势**：
- ✅ 中英文双语优秀
- ✅ 价格实惠
- ✅ 支持长上下文（128K）
- ✅ Function Call 支持好

---

#### 3. **百度 - 文心一言（ERNIE）** 🇨🇳
**官网**：https://cloud.baidu.com/doc/WENXINWORKSHOP/
**模型**：
- `ERNIE-4.0-8K` - 最新版
- `ERNIE-3.5-8K` - 性价比版
- `ERNIE-Speed` - 快速版
- `ERNIE-Lite` - 轻量版

**API 兼容性**：自有格式（需要适配）
**优势**：
- ✅ 中文能力强
- ✅ 百度生态集成
- ✅ 企业级支持

---

#### 4. **腾讯云 - 混元（Hunyuan）** 🇨🇳
**官网**：https://cloud.tencent.com/product/hunyuan
**模型**：
- `hunyuan-lite` - 轻量版
- `hunyuan-standard` - 标准版
- `hunyuan-pro` - 专业版

**API 兼容性**：自有格式
**优势**：
- ✅ 中文理解优秀
- ✅ 腾讯云集成
- ✅ 企业级服务

---

#### 5. **月之暗面 - Moonshot（Kimi）** 🇨🇳
**官网**：https://platform.moonshot.cn/
**模型**：
- `moonshot-v1-8k`
- `moonshot-v1-32k`
- `moonshot-v1-128k` - 超长上下文

**API 兼容性**：兼容 OpenAI 格式
**优势**：
- ✅ **超长上下文**（128K tokens）
- ✅ 中文能力出色
- ✅ 长文档理解
- ✅ API 简单易用

---

#### 6. **零一万物 - Yi** 🇨🇳
**官网**：https://platform.lingyiwanwu.com/
**模型**：
- `yi-large`
- `yi-medium`
- `yi-vision` - 视觉理解

**API 兼容性**：兼容 OpenAI 格式
**优势**：
- ✅ 多模态能力
- ✅ 开源友好
- ✅ 性能优秀

---

#### 7. **MiniMax** 🇨🇳
**官网**：https://api.minimax.chat/
**模型**：
- `abab6.5-chat`
- `abab6-chat`
- `abab5.5-chat`

**API 兼容性**：自有格式
**优势**：
- ✅ 语音合成能力
- ✅ 多模态支持

---

### ⭐ **优先级 2：国际主流 LLM**

#### 8. **Google - Gemini** 🌍
**官网**：https://ai.google.dev/
**模型**：
- `gemini-pro` - 文本
- `gemini-pro-vision` - 多模态
- `gemini-ultra` - 旗舰版

**API 兼容性**：自有格式
**优势**：
- ✅ 多模态能力强
- ✅ 长上下文
- ✅ Google 生态

---

#### 9. **Mistral AI** 🌍
**官网**：https://mistral.ai/
**模型**：
- `mistral-large`
- `mistral-medium`
- `mistral-small`
- `mixtral-8x7b`

**API 兼容性**：兼容 OpenAI 格式
**优势**：
- ✅ 开源友好
- ✅ 欧洲隐私保护
- ✅ 性价比高

---

#### 10. **Cohere** 🌍
**官网**：https://cohere.com/
**模型**：
- `command-r-plus`
- `command-r`
- `command`

**API 兼容性**：自有格式
**优势**：
- ✅ 企业级 RAG 优化
- ✅ 多语言支持
- ✅ 嵌入模型优秀

---

### ✨ **优先级 3：开源/本地部署**

#### 11. **Ollama（本地部署）** 💻
**官网**：https://ollama.ai/
**模型**：
- `llama3`
- `mistral`
- `gemma`
- `qwen`

**API 兼容性**：兼容 OpenAI 格式
**优势**：
- ✅ **完全本地部署**
- ✅ 数据隐私保护
- ✅ 无调用费用
- ✅ 支持多种开源模型

---

#### 12. **vLLM / Text-Generation-Inference** 💻
**用途**：自托管开源模型
**优势**：
- ✅ 完全控制
- ✅ 定制化部署
- ✅ 兼容 OpenAI API

---

#### 13. **LM Studio** 💻
**用途**：桌面端本地运行
**优势**：
- ✅ 图形化界面
- ✅ 简单易用
- ✅ 兼容 OpenAI API

---

## 🚀 实施方案

### 阶段 1：架构优化（1-2小时）

#### 1.1 扩展提供商类型

```python
# apps/llm/models/provider.py

class ProviderType(str, Enum):
    """提供商类型枚举"""
    # 国际主流
    OPENAI = "openai"
    ANTHROPIC = "anthropic"
    GOOGLE = "google"
    MISTRAL = "mistral"
    COHERE = "cohere"
    
    # 国产主流
    QWEN = "qwen"  # 通义千问
    GLM = "glm"  # 智谱 GLM
    ERNIE = "ernie"  # 百度文心
    HUNYUAN = "hunyuan"  # 腾讯混元
    MOONSHOT = "moonshot"  # Kimi
    YI = "yi"  # 零一万物
    MINIMAX = "minimax"
    
    # 本地部署
    OLLAMA = "ollama"
    VLLM = "vllm"
    
    # 自定义
    CUSTOM = "custom"
```

#### 1.2 创建提供商客户端工厂

```python
# core/model_runtime/client_factory.py

from typing import Dict, Type
from .client import LLMClient
from .openai_client import OpenAIClient
from .anthropic_client import AnthropicClient
# ... 其他客户端

class ClientFactory:
    """LLM 客户端工厂"""
    
    _clients: Dict[str, Type[LLMClient]] = {
        "openai": OpenAIClient,
        "anthropic": AnthropicClient,
        # OpenAI 兼容的提供商（可以直接使用 OpenAIClient）
        "qwen": OpenAIClient,
        "glm": OpenAIClient,
        "moonshot": OpenAIClient,
        "yi": OpenAIClient,
        "mistral": OpenAIClient,
        "ollama": OpenAIClient,
        # 需要自定义客户端的提供商
        "ernie": None,  # 百度文心（待实现）
        "hunyuan": None,  # 腾讯混元（待实现）
        "google": None,  # Google Gemini（待实现）
        "cohere": None,  # Cohere（待实现）
        "minimax": None,  # MiniMax（待实现）
    }
    
    @classmethod
    def create(cls, provider_type: str, config: dict) -> LLMClient:
        """
        创建 LLM 客户端
        
        Args:
            provider_type: 提供商类型
            config: 配置信息
            
        Returns:
            LLMClient 实例
        """
        client_class = cls._clients.get(provider_type)
        
        if client_class is None:
            raise ValueError(f"不支持的提供商类型: {provider_type}")
        
        # 根据不同提供商，调整配置参数
        if provider_type in ["qwen", "glm", "moonshot", "yi", "mistral"]:
            # OpenAI 兼容的提供商
            return client_class(
                api_key=config.get("api_key"),
                base_url=config.get("base_url"),
            )
        elif provider_type == "openai":
            return client_class(
                api_key=config.get("api_key"),
                base_url=config.get("base_url"),
                organization_id=config.get("organization_id")
            )
        elif provider_type == "anthropic":
            return client_class(
                api_key=config.get("api_key"),
                base_url=config.get("base_url")
            )
        elif provider_type == "ollama":
            # Ollama 默认地址
            return client_class(
                api_key="ollama",  # Ollama 不需要 API Key
                base_url=config.get("base_url", "http://localhost:11434/v1")
            )
        else:
            return client_class(api_key=config.get("api_key"), **config)
    
    @classmethod
    def register(cls, provider_type: str, client_class: Type[LLMClient]):
        """注册新的客户端类型"""
        cls._clients[provider_type] = client_class
```

#### 1.3 修改 ChatService

```python
# apps/llm/services/chat_service.py

from core.model_runtime.client_factory import ClientFactory

class ChatService:
    def _get_llm_client(self, provider: models.LLMProvider, provider_config: dict) -> LLMClient:
        """获取 LLM 客户端（使用工厂模式）"""
        config = self.encrypter.decrypt_config(provider.config_encrypted)
        
        # 合并配置
        merged_config = {**config, **provider_config}
        
        # 使用工厂创建客户端
        return ClientFactory.create(provider.type, merged_config)
```

---

### 阶段 2：快速支持国产主流 LLM（2-3小时）

这些提供商都兼容 OpenAI API 格式，无需额外开发客户端！

#### 2.1 创建配置模板

```python
# apps/llm/constants.py

PROVIDER_TEMPLATES = {
    "qwen": {
        "name": "通义千问",
        "icon": "https://img.alicdn.com/imgextra/i1/O1CN01bVMxzg1K3Z4L6F4Ww_!!6000000001107-2-tps-200-200.png",
        "base_url": "https://dashscope.aliyuncs.com/compatible-mode/v1",
        "models": [
            {"id": "qwen-turbo", "name": "通义千问-Turbo", "type": "text"},
            {"id": "qwen-plus", "name": "通义千问-Plus", "type": "text"},
            {"id": "qwen-max", "name": "通义千问-Max", "type": "text"},
        ]
    },
    "glm": {
        "name": "智谱 GLM",
        "icon": "https://maas-api-hosted-assets.s3.cn-north-1.amazonaws.com.cn/avatar/zhipuai.png",
        "base_url": "https://open.bigmodel.cn/api/paas/v4",
        "models": [
            {"id": "glm-4", "name": "GLM-4", "type": "text"},
            {"id": "glm-4-flash", "name": "GLM-4-Flash", "type": "text"},
            {"id": "glm-3-turbo", "name": "GLM-3-Turbo", "type": "text"},
        ]
    },
    "moonshot": {
        "name": "Moonshot AI (Kimi)",
        "icon": "https://platform.moonshot.cn/static/favicon.ico",
        "base_url": "https://api.moonshot.cn/v1",
        "models": [
            {"id": "moonshot-v1-8k", "name": "Moonshot-8K", "type": "text"},
            {"id": "moonshot-v1-32k", "name": "Moonshot-32K", "type": "text"},
            {"id": "moonshot-v1-128k", "name": "Moonshot-128K (超长上下文)", "type": "text"},
        ]
    },
    "yi": {
        "name": "零一万物 (Yi)",
        "icon": "https://static.lingyiwanwu.com/favicon.ico",
        "base_url": "https://api.lingyiwanwu.com/v1",
        "models": [
            {"id": "yi-large", "name": "Yi-Large", "type": "text"},
            {"id": "yi-medium", "name": "Yi-Medium", "type": "text"},
            {"id": "yi-vision", "name": "Yi-Vision", "type": "text"},
        ]
    },
    "ollama": {
        "name": "Ollama (本地部署)",
        "icon": "https://ollama.ai/public/ollama.png",
        "base_url": "http://localhost:11434/v1",
        "models": [
            {"id": "llama3", "name": "Llama 3", "type": "text"},
            {"id": "mistral", "name": "Mistral", "type": "text"},
            {"id": "qwen:14b", "name": "Qwen 14B", "type": "text"},
        ]
    },
    "mistral": {
        "name": "Mistral AI",
        "icon": "https://mistral.ai/images/logo_hubc88c4ece131b91c7cb753f40e9e1cc5_2589_256x0_resize_q97_h2_lanczos_3.webp",
        "base_url": "https://api.mistral.ai/v1",
        "models": [
            {"id": "mistral-large-latest", "name": "Mistral Large", "type": "text"},
            {"id": "mistral-medium-latest", "name": "Mistral Medium", "type": "text"},
            {"id": "mistral-small-latest", "name": "Mistral Small", "type": "text"},
        ]
    }
}
```

#### 2.2 前端快速添加提供商

```vue
<!-- CreateProviderDialog.vue -->
<el-form-item label="提供商类型">
  <el-select v-model="form.type" @change="handleTypeChange">
    <el-option-group label="国际主流">
      <el-option label="OpenAI" value="openai" />
      <el-option label="Anthropic (Claude)" value="anthropic" />
      <el-option label="Mistral AI" value="mistral" />
    </el-option-group>
    
    <el-option-group label="国产主流">
      <el-option label="通义千问 (Qwen)" value="qwen" />
      <el-option label="智谱 GLM" value="glm" />
      <el-option label="Moonshot (Kimi)" value="moonshot" />
      <el-option label="零一万物 (Yi)" value="yi" />
    </el-option-group>
    
    <el-option-group label="本地部署">
      <el-option label="Ollama" value="ollama" />
    </el-option-group>
  </el-select>
</el-form-item>

<!-- 根据类型显示提示 -->
<el-alert 
  v-if="form.type === 'qwen'"
  type="info"
  :closable="false"
>
  <template #title>
    <div>
      <p><strong>通义千问配置说明：</strong></p>
      <p>Base URL: https://dashscope.aliyuncs.com/compatible-mode/v1</p>
      <p>获取 API Key: <a href="https://dashscope.console.aliyun.com/apiKey" target="_blank">前往控制台</a></p>
    </div>
  </template>
</el-alert>
```

---

### 阶段 3：实现特殊格式提供商（按需实现）

#### 3.1 百度文心一言客户端

```python
# core/model_runtime/ernie_client.py

import json
import httpx
from typing import AsyncIterator, List, Dict, Any, Optional
from .client import LLMClient, Message

class ErnieClient(LLMClient):
    """百度文心一言客户端"""
    
    def __init__(self, api_key: str, secret_key: str, base_url: Optional[str] = None):
        """
        初始化文心客户端
        
        :param api_key: API Key
        :param secret_key: Secret Key
        :param base_url: Base URL
        """
        if base_url is None:
            base_url = "https://aip.baidubce.com"
        super().__init__(api_key, base_url, secret_key=secret_key)
        self.secret_key = secret_key
        self.access_token = None
    
    async def _get_access_token(self) -> str:
        """获取 Access Token"""
        if self.access_token:
            return self.access_token
        
        url = f"{self.base_url}/oauth/2.0/token"
        params = {
            "grant_type": "client_credentials",
            "client_id": self.api_key,
            "client_secret": self.secret_key
        }
        
        async with httpx.AsyncClient() as client:
            response = await client.post(url, params=params)
            result = response.json()
            self.access_token = result["access_token"]
            return self.access_token
    
    async def chat_completion(
        self,
        messages: List[Message],
        model: str,
        temperature: float = 0.7,
        max_tokens: Optional[int] = None,
        stream: bool = False,
        **kwargs
    ) -> AsyncIterator[Dict[str, Any]]:
        """
        聊天补全
        
        百度文心的 API 格式：
        {
            "messages": [
                {"role": "user", "content": "..."}
            ],
            "temperature": 0.7,
            "stream": false
        }
        """
        access_token = await self._get_access_token()
        
        # 模型映射
        model_map = {
            "ERNIE-4.0-8K": "/rpc/2.0/ai_custom/v1/wenxinworkshop/chat/completions_pro",
            "ERNIE-3.5-8K": "/rpc/2.0/ai_custom/v1/wenxinworkshop/chat/completions",
        }
        
        endpoint = model_map.get(model, model_map["ERNIE-3.5-8K"])
        url = f"{self.base_url}{endpoint}?access_token={access_token}"
        
        payload = {
            "messages": [{"role": msg.role, "content": msg.content} for msg in messages],
            "temperature": temperature,
            "stream": stream
        }
        
        if max_tokens:
            payload["max_output_tokens"] = max_tokens
        
        async with httpx.AsyncClient(timeout=60.0) as client:
            if stream:
                async with client.stream("POST", url, json=payload) as response:
                    async for line in response.aiter_lines():
                        if line.startswith("data: "):
                            data = json.loads(line[6:])
                            yield data
            else:
                response = await client.post(url, json=payload)
                yield response.json()
    
    async def completion(self, prompt: str, model: str, **kwargs):
        """文本补全（文心也使用 chat 接口）"""
        messages = [Message(role="user", content=prompt)]
        async for chunk in self.chat_completion(messages, model, **kwargs):
            yield chunk
```

#### 3.2 Google Gemini 客户端

```python
# core/model_runtime/gemini_client.py

import json
import httpx
from typing import AsyncIterator, List, Dict, Any, Optional
from .client import LLMClient, Message

class GeminiClient(LLMClient):
    """Google Gemini 客户端"""
    
    def __init__(self, api_key: str, base_url: Optional[str] = None):
        if base_url is None:
            base_url = "https://generativelanguage.googleapis.com/v1beta"
        super().__init__(api_key, base_url)
    
    async def chat_completion(
        self,
        messages: List[Message],
        model: str,
        temperature: float = 0.7,
        max_tokens: Optional[int] = None,
        stream: bool = False,
        **kwargs
    ) -> AsyncIterator[Dict[str, Any]]:
        """
        Gemini API 格式：
        {
            "contents": [
                {
                    "role": "user",
                    "parts": [{"text": "..."}]
                }
            ],
            "generationConfig": {
                "temperature": 0.7,
                "maxOutputTokens": 2048
            }
        }
        """
        url = f"{self.base_url}/models/{model}:generateContent"
        if stream:
            url = f"{self.base_url}/models/{model}:streamGenerateContent"
        
        url += f"?key={self.api_key}"
        
        # 转换消息格式
        contents = []
        for msg in messages:
            role = "model" if msg.role == "assistant" else msg.role
            contents.append({
                "role": role,
                "parts": [{"text": msg.content}]
            })
        
        payload = {
            "contents": contents,
            "generationConfig": {
                "temperature": temperature,
            }
        }
        
        if max_tokens:
            payload["generationConfig"]["maxOutputTokens"] = max_tokens
        
        async with httpx.AsyncClient(timeout=60.0) as client:
            if stream:
                async with client.stream("POST", url, json=payload) as response:
                    async for line in response.aiter_lines():
                        if line:
                            data = json.loads(line)
                            yield data
            else:
                response = await client.post(url, json=payload)
                yield response.json()
    
    async def completion(self, prompt: str, model: str, **kwargs):
        messages = [Message(role="user", content=prompt)]
        async for chunk in self.chat_completion(messages, model, **kwargs):
            yield chunk
```

---

## 📦 完整实施步骤

### Step 1: 更新基础架构（30分钟）
```bash
1. 扩展 ProviderType 枚举
2. 创建 ClientFactory
3. 更新 ChatService 使用工厂模式
4. 添加 PROVIDER_TEMPLATES 常量
```

### Step 2: 快速支持兼容提供商（30分钟）
```bash
5. 更新前端提供商选择器
6. 添加配置提示信息
7. 测试 Qwen / GLM / Moonshot
```

### Step 3: 实现特殊格式提供商（按需，每个1-2小时）
```bash
8. 实现 ErnieClient（百度文心）
9. 实现 GeminiClient（Google Gemini）
10. 实现其他特殊格式客户端
```

### Step 4: 完善测试和文档（1小时）
```bash
11. 添加连接测试
12. 更新文档
13. 添加使用示例
```

---

## 💡 推荐方案

### 方案 A：快速扩展（推荐）⚡
**目标**：1-2小时内支持主流国产 LLM
**步骤**：
1. 实现 ClientFactory（30分钟）
2. 添加前端选择器（30分钟）
3. 测试 Qwen、GLM、Moonshot（30分钟）

**收益**：
- ✅ 立即支持 6+ 个提供商
- ✅ 无需额外客户端开发
- ✅ 用户选择更多

---

### 方案 B：完整实现（全面）🚀
**目标**：1周内支持所有主流 LLM
**步骤**：
1. 实现 ClientFactory + OpenAI兼容（1天）
2. 实现百度文心客户端（1天）
3. 实现 Google Gemini客户端（1天）
4. 实现其他特殊格式（2天）
5. 测试和文档（1天）

**收益**：
- ✅ 支持 10+ 个提供商
- ✅ 覆盖主流场景
- ✅ 产品竞争力强

---

## 🎯 建议

1. **立即开始**：实现 ClientFactory（推荐方案 A）
2. **本周完成**：支持 Qwen、GLM、Moonshot、Yi
3. **下周扩展**：根据用户需求，逐步添加其他提供商

**您觉得如何？要不要先实现快速扩展方案？** 🚀

