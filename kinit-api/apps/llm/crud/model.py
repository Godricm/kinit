#!/usr/bin/python
# -*- coding: utf-8 -*-
# @version        : 1.0
# @Create Time    : 2025/01/10
# @File           : model.py
# @IDE            : PyCharm
# @desc           : LLM模型 CRUD

from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm.strategy_options import _AbstractLoad
from typing import Any
from core.crud import DalBase
from core.exception import CustomException
from utils import status
from .. import models, schemas


class ModelDal(DalBase):
    """模型数据访问层"""

    def __init__(self, db: AsyncSession):
        super(ModelDal, self).__init__()
        self.db = db
        self.model = models.LLMModel
        self.schema = schemas.LLMModelOut

    async def get_models_by_provider(
            self,
            provider_id: int,
            v_options: list[_AbstractLoad] = None,
            v_return_obj: bool = False
    ) -> list[dict]:
        """获取指定提供商的所有模型"""
        from sqlalchemy import select, false
        
        stmt = select(self.model).where(
            self.model.provider_id == provider_id,
            self.model.is_delete == false()
        )
        
        if v_options:
            for option in v_options:
                stmt = stmt.options(option)
        
        result = await self.db.execute(stmt)
        objs = result.scalars().all()
        return [await self.out_dict(obj, None, v_return_obj) for obj in objs]

    async def sync_models_from_api(
            self,
            provider_id: int,
            models_data: list[dict],
            provider_type: str
    ) -> dict:
        """
        从 API 响应同步模型列表

        :param provider_id: 提供商ID
        :param models_data: API 返回的模型数据列表
        :param provider_type: 提供商类型
        :return: 同步结果
        """
        synced_count = 0
        updated_count = 0
        skipped_count = 0

        # 获取现有的模型列表（以 model_id 为唯一标识）
        from sqlalchemy import select, false
        
        stmt = select(self.model).where(
            self.model.provider_id == provider_id,
            self.model.is_delete == false()
        )
        result = await self.db.execute(stmt)
        existing_models = result.scalars().all()
        existing_model_ids = {m.model_id: m for m in existing_models}

        # 解析模型数据（根据不同的提供商类型）
        parsed_models = []
        if provider_type == "openai" or provider_type in ["qwen", "glm", "moonshot", "yi", "deepseek", "mistral"]:
            # OpenAI兼容API 返回格式: {"data": [{"id": "gpt-4", "object": "model", ...}]}
            api_models = models_data.get("data", []) if isinstance(models_data, dict) else models_data
            for model_data in api_models:
                model_id = model_data.get("id", "") if isinstance(model_data, dict) else str(model_data)
                if not model_id:
                    continue

                # 判断模型类型
                model_type = "text"
                model_id_lower = model_id.lower()
                if "embedding" in model_id_lower or "embed" in model_id_lower:
                    model_type = "embedding"
                elif "vision" in model_id_lower or "image" in model_id_lower or "dall" in model_id_lower:
                    model_type = "image"

                # 提取模型名称（优先使用自定义名称，否则使用 model_id）
                model_name = model_data.get("name") if isinstance(model_data, dict) else model_id
                if not model_name:
                    model_name = model_id

                parsed_models.append({
                    "model_id": model_id,
                    "model_name": model_name,
                    "model_type": model_type,
                    "capabilities": {
                        "context_length": model_data.get("context_length") if isinstance(model_data, dict) else None,
                        "created": model_data.get("created") if isinstance(model_data, dict) else None,
                    } if isinstance(model_data, dict) else {},
                    "config": {}
                })
        elif provider_type == "ollama":
            # Ollama API 返回格式: {"data": [{"id": "deepseek-r1:7b", "object": "model", ...}]}
            api_models = models_data.get("data", []) if isinstance(models_data, dict) else models_data
            for model_data in api_models:
                model_id = model_data.get("id", "") if isinstance(model_data, dict) else str(model_data)
                if not model_id:
                    continue

                # Ollama模型默认都是文本模型
                model_type = "text"
                
                # 提取模型名称（使用model_id作为名称）
                model_name = model_id

                parsed_models.append({
                    "model_id": model_id,
                    "model_name": model_name,
                    "model_type": model_type,
                    "capabilities": {
                        "created": model_data.get("created") if isinstance(model_data, dict) else 0,
                        "owned_by": model_data.get("owned_by") if isinstance(model_data, dict) else "ollama",
                    } if isinstance(model_data, dict) else {},
                    "config": {}
                })
        elif provider_type == "anthropic":
            # Anthropic 需要从文档或 API 获取模型列表
            # 这里使用常见的模型列表
            anthropic_models = [
                {"id": "claude-3-5-sonnet-20241022", "name": "Claude 3.5 Sonnet"},
                {"id": "claude-3-opus-20240229", "name": "Claude 3 Opus"},
                {"id": "claude-3-sonnet-20240229", "name": "Claude 3 Sonnet"},
                {"id": "claude-3-haiku-20240307", "name": "Claude 3 Haiku"},
            ]
            for model_info in anthropic_models:
                parsed_models.append({
                    "model_id": model_info["id"],
                    "model_name": model_info["name"],
                    "model_type": "text",
                    "capabilities": {},
                    "config": {}
                })

        # 同步模型到数据库
        for model_data in parsed_models:
            model_id = model_data["model_id"]

            if model_id in existing_model_ids:
                # 已存在的模型跳过，不进行修改
                skipped_count += 1
            else:
                # 创建新模型
                new_model = self.model(
                    provider_id=provider_id,
                    **model_data
                )
                await self.flush(new_model)
                synced_count += 1

        await self.db.commit()

        return {
            "synced": synced_count,
            "updated": updated_count,
            "skipped": skipped_count,
            "total": len(parsed_models)
        }

    async def put_data(
            self,
            data_id: int,
            data: schemas.LLMModelUpdate,
            v_options: list[_AbstractLoad] = None,
            v_return_obj: bool = False,
            v_schema: Any = None
    ) -> Any:
        """
        更新模型信息
        
        :param data_id: 模型ID
        :param data: 更新数据
        :param v_options: 查询选项
        :param v_return_obj: 是否返回对象
        :param v_schema: 指定的序列化对象
        :return: 更新后的数据
        """
        obj = await self.get_data(data_id, v_options=v_options)
        
        # 只更新提供的字段，排除 None 值
        update_data = data.model_dump(exclude_none=True)
        
        for key, value in update_data.items():
            setattr(obj, key, value)
        
        await self.flush(obj)
        return await self.out_dict(obj, None, v_return_obj, v_schema)

