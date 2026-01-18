#!/usr/bin/python
# -*- coding: utf-8 -*-
# @version        : 1.0
# @Create Time    : 2025/01/08
# @File           : app.py
# @IDE            : PyCharm
# @desc           : LLM应用 CRUD

import json
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm.strategy_options import _AbstractLoad
from typing import Any
from core.crud import DalBase
from core.exception import CustomException
from utils import status
from .. import models, schemas


class AppDal(DalBase):
    """LLM应用数据访问层"""
    
    def __init__(self, db: AsyncSession):
        super(AppDal, self).__init__()
        self.db = db
        self.model = models.LLMApp
        self.schema = schemas.LLMAppSimpleOut
    
    async def create_data(
            self,
            data: schemas.LLMAppIn,
            created_by: int,
            v_options: list[_AbstractLoad] = None,
            v_return_obj: bool = False,
            v_schema: Any = None
    ) -> Any:
        """
        创建应用
        
        :param data: 应用数据
        :param created_by: 创建人ID
        :param v_options: 查询选项
        :param v_return_obj: 是否返回对象
        :param v_schema: 指定的序列化对象
        :return: 创建的数据
        """
        # 检查名称是否已存在
        existing = await self.get_data(name=data.name, v_return_none=True)
        if existing:
            raise CustomException(f"应用名称 '{data.name}' 已存在", code=status.HTTP_ERROR)
        
        # 处理配置
        config_dict = {}
        if data.config:
            if isinstance(data.config, dict):
                config_dict = data.config
            else:
                config_dict = data.config.model_dump(exclude_none=True)
        
        # 创建数据对象
        obj_data = {
            "name": data.name,
            "description": data.description,
            "icon": data.icon,
            "mode": data.mode,
            "config": config_dict,
            "status": data.status or "draft",
            "is_public": data.is_public or False,
            "created_by": created_by
        }
        
        obj = self.model(**obj_data)
        await self.flush(obj)
        
        return await self.out_dict(obj, v_options, v_return_obj, v_schema)
    
    async def put_data(
            self,
            data_id: int,
            data: schemas.LLMAppUpdate,
            v_options: list[_AbstractLoad] = None,
            v_return_obj: bool = False,
            v_schema: Any = None
    ) -> Any:
        """
        更新应用
        
        :param data_id: 应用ID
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
                raise CustomException(f"应用名称 '{data.name}' 已存在", code=status.HTTP_ERROR)
        
        # 更新字段
        update_data = data.model_dump(exclude_none=True, exclude={"config"})
        
        # 如果更新配置，需要处理
        if data.config is not None:
            if isinstance(data.config, dict):
                update_data["config"] = data.config
            else:
                update_data["config"] = data.config.model_dump(exclude_none=True)
        
        for key, value in update_data.items():
            setattr(obj, key, value)
        
        await self.flush(obj)
        
        return await self.out_dict(obj, None, v_return_obj, v_schema)
    
    async def publish_app(self, data_id: int) -> Any:
        """
        发布应用
        
        :param data_id: 应用ID
        :return: 更新后的数据
        """
        obj = await self.get_data(data_id)
        obj.status = "published"
        await self.flush(obj)
        return await self.out_dict(obj)
    
    async def archive_app(self, data_id: int) -> Any:
        """
        归档应用
        
        :param data_id: 应用ID
        :return: 更新后的数据
        """
        obj = await self.get_data(data_id)
        obj.status = "archived"
        await self.flush(obj)
        return await self.out_dict(obj)





