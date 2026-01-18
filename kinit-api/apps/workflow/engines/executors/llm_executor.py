#!/usr/bin/python
# -*- coding: utf-8 -*-
# @version        : 1.0
# @Create Time    : 2026/01/18
# @File           : llm_executor.py
# @IDE            : PyCharm
# @desc           : LLM节点执行器

from typing import Dict, Any
from loguru import logger
from ..node_executor import BaseNodeExecutor, NodeExecutionResult, NodeExecutorFactory


@NodeExecutorFactory.register("llm")
class LLMNodeExecutor(BaseNodeExecutor):
    """
    LLM节点执行器
    
    调用大语言模型进行推理
    """
    
    node_type = "llm"
    
    async def execute(self) -> NodeExecutionResult:
        """执行LLM调用"""
        try:
            # 获取模型配置
            model_config = self.node_config.get("model", {})
            provider_id = model_config.get("provider_id")
            model_id = model_config.get("model_id")
            temperature = model_config.get("temperature", 0.7)
            max_tokens = model_config.get("max_tokens", 2000)
            
            # 获取提示词配置
            prompt_config = self.node_config.get("prompt_template", {})
            system_prompt = self.resolve_variable(prompt_config.get("system", ""))
            user_prompt = self.resolve_variable(prompt_config.get("user", ""))
            
            # 获取上下文（如果有知识库检索结果）
            context_config = self.node_config.get("context", {})
            context = ""
            if context_config.get("enabled"):
                context_var = context_config.get("variable", "")
                if context_var:
                    context = self.resolve_variable(f"{{{{{context_var}}}}}")
            
            # 构建完整提示词
            if context:
                user_prompt = f"参考信息：\n{context}\n\n{user_prompt}"
            
            # 发送开始事件
            await self.emit_event("node_running", {
                "message": f"正在调用 LLM (model: {model_id})..."
            })
            
            # 调用 LLM
            # 这里需要集成现有的 LLM 服务
            from apps.llm.crud import ProviderDal
            from core.model_runtime.client_factory import LLMClientFactory
            from core.model_runtime import Message
            
            # 获取数据库会话（从变量池获取）
            db = self.variable_pool.get_system_var("db")
            
            if db:
                provider_dal = ProviderDal(db)
                provider = await provider_dal.get_data(provider_id)
                
                if not provider:
                    return NodeExecutionResult(
                        success=False,
                        outputs={},
                        error=f"找不到提供商 ID: {provider_id}"
                    )
                
                # 创建 LLM 客户端
                from apps.llm.utils.encryption import get_encrypter
                config = get_encrypter().decrypt(provider.config_encrypted)
                llm_client = LLMClientFactory.create(provider.type, config)
                
                # 构建消息
                messages = []
                if system_prompt:
                    messages.append(Message(role="system", content=system_prompt))
                messages.append(Message(role="user", content=user_prompt))
                
                # 调用 LLM
                response = await llm_client.complete(
                    messages=messages,
                    model=model_id,
                    temperature=temperature,
                    max_tokens=max_tokens
                )
                
                output_content = response.content
                usage = {
                    "prompt_tokens": getattr(response, "prompt_tokens", 0),
                    "completion_tokens": getattr(response, "completion_tokens", 0),
                    "total_tokens": getattr(response, "total_tokens", 0)
                }
            else:
                # 没有数据库会话，返回模拟结果
                output_content = f"[LLM模拟输出] {user_prompt[:100]}..."
                usage = {"total_tokens": 0}
            
            return NodeExecutionResult(
                success=True,
                outputs={
                    "output": output_content,
                    "text": output_content
                },
                metadata={
                    "usage": usage,
                    "model": model_id
                }
            )
            
        except Exception as e:
            logger.error(f"LLM节点执行失败: {str(e)}")
            return NodeExecutionResult(
                success=False,
                outputs={},
                error=str(e)
            )

