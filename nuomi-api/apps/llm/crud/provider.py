#!/usr/bin/python
# -*- coding: utf-8 -*-
# @version        : 1.0
# @Create Time    : 2025/01/07
# @File           : provider.py
# @IDE            : PyCharm
# @desc           : 模型提供商 CRUD

import json
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm.strategy_options import _AbstractLoad
from typing import Any
from core.crud import DalBase
from core.exception import CustomException
from utils import status
from .. import models, schemas
from ..utils.encryption import get_encrypter


class ProviderDal(DalBase):
    """模型提供商数据访问层"""
    
    def __init__(self, db: AsyncSession):
        super(ProviderDal, self).__init__()
        self.db = db
        self.model = models.LLMProvider
        self.schema = schemas.LLMProviderSimpleOut
        self.encrypter = get_encrypter()
    
    async def create_data(
            self,
            data: schemas.LLMProviderIn,
            created_by: int,
            v_options: list[_AbstractLoad] = None,
            v_return_obj: bool = False,
            v_schema: Any = None
    ) -> Any:
        """
        创建提供商
        
        :param data: 提供商数据
        :param created_by: 创建人ID
        :param v_options: 查询选项
        :param v_return_obj: 是否返回对象
        :param v_schema: 指定的序列化对象
        :return: 创建的数据
        """
        # 检查名称是否已存在
        existing = await self.get_data(name=data.name, v_return_none=True)
        if existing:
            raise CustomException(f"提供商名称 '{data.name}' 已存在", code=status.HTTP_ERROR)
        
        # 加密配置
        config_encrypted = ""
        if data.config:
            config_encrypted = self.encrypter.encrypt_config(data.config.model_dump(exclude_none=True))
        
        # 创建数据对象
        obj_data = {
            "name": data.name,
            "type": data.type,
            "icon": data.icon,
            "description": data.description,
            "config_encrypted": config_encrypted,
            "is_valid": False,  # 默认无效，需要测试后设置为有效
            "created_by": created_by
        }
        
        obj = self.model(**obj_data)
        await self.flush(obj)
        
        return await self.out_dict(obj, v_options, v_return_obj, v_schema)
    
    async def put_data(
            self,
            data_id: int,
            data: schemas.LLMProviderUpdate,
            v_options: list[_AbstractLoad] = None,
            v_return_obj: bool = False,
            v_schema: Any = None
    ) -> Any:
        """
        更新提供商
        
        :param data_id: 提供商ID
        :param data: 更新数据
        :param v_options: 查询选项
        :param v_return_obj: 是否返回对象
        :param v_schema: 指定的序列化对象
        :return: 更新后的数据
        """
        obj = await self.get_data(data_id, v_options=v_options)
        
        # 如果更新名称，检查是否重复
        if data.name and data.name != obj.name:
            existing = await self.get_data(name=data.name, v_return_none=True)
            if existing:
                raise CustomException(f"提供商名称 '{data.name}' 已存在", code=status.HTTP_ERROR)
        
        # 更新字段
        update_data = data.model_dump(exclude_none=True, exclude={"config"})
        
        # 如果更新配置，需要加密
        if data.config:
            config_encrypted = self.encrypter.encrypt_config(data.config.model_dump(exclude_none=True))
            update_data["config_encrypted"] = config_encrypted
        
        for key, value in update_data.items():
            setattr(obj, key, value)
        
        await self.flush(obj)
        
        return await self.out_dict(obj, None, v_return_obj, v_schema)
    
    async def get_data_with_config(
            self,
            data_id: int,
            v_options: list[_AbstractLoad] = None,
            v_return_obj: bool = False
    ) -> dict:
        """
        获取提供商数据（包含解密后的配置）
        
        :param data_id: 提供商ID
        :param v_options: 查询选项
        :param v_return_obj: 是否返回对象
        :return: 包含配置的字典数据
        """
        obj = await self.get_data(data_id, v_options=v_options)
        
        # 解密配置
        config = None
        if obj.config_encrypted:
            try:
                config_dict = self.encrypter.decrypt_config(obj.config_encrypted)
                config = schemas.ProviderConfig(**config_dict)
            except Exception:
                # 解密失败，返回 None
                config = None
        
        # 构建输出数据
        result = schemas.LLMProviderOut.model_validate(obj).model_dump()
        result["config"] = config.model_dump() if config else None
        
        return result










