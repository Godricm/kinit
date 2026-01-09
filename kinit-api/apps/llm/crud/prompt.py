#!/usr/bin/python
# -*- coding: utf-8 -*-
# @version        : 1.0
# @Create Time    : 2025/01/08
# @File           : prompt.py
# @IDE            : PyCharm
# @desc           : 提示词模板 CRUD

from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm.strategy_options import _AbstractLoad
from typing import Any
from core.crud import DalBase
from core.exception import CustomException
from utils import status
from .. import models, schemas
from ..utils.prompt_parser import PromptParser


class PromptDal(DalBase):
    """提示词模板数据访问层"""
    
    def __init__(self, db: AsyncSession):
        super(PromptDal, self).__init__()
        self.db = db
        self.model = models.PromptTemplate
        self.schema = schemas.PromptTemplateSimpleOut
    
    async def create_data(
            self,
            data: schemas.PromptTemplateIn,
            v_options: list[_AbstractLoad] = None,
            v_return_obj: bool = False,
            v_schema: Any = None
    ) -> Any:
        """
        创建提示词模板
        
        :param data: 模板数据
        :param v_options: 查询选项
        :param v_return_obj: 是否返回对象
        :param v_schema: 指定的序列化对象
        :return: 创建的数据
        """
        # 检查应用是否存在
        from ..crud.app import AppDal
        app = await AppDal(self.db).get_data(data.app_id, v_return_none=True)
        if not app:
            raise CustomException(f"应用 ID {data.app_id} 不存在", code=status.HTTP_ERROR)
        
        # 自动提取变量（如果没有提供）
        variables = data.variables
        if variables is None:
            variables = PromptParser.extract_variables(data.content)
        
        # 检查同一应用下名称是否重复
        existing = await self.get_data(
            app_id=data.app_id,
            name=data.name,
            v_return_none=True
        )
        if existing:
            raise CustomException(
                f"应用 '{app.name}' 下已存在模板名称 '{data.name}'",
                code=status.HTTP_ERROR
            )
        
        # 创建数据对象
        obj_data = {
            "app_id": data.app_id,
            "name": data.name,
            "content": data.content,
            "variables": variables,
            "is_system": data.is_system or False
        }
        
        obj = self.model(**obj_data)
        await self.flush(obj)
        
        return await self.out_dict(obj, v_options, v_return_obj, v_schema)
    
    async def put_data(
            self,
            data_id: int,
            data: schemas.PromptTemplateUpdate,
            v_options: list[_AbstractLoad] = None,
            v_return_obj: bool = False,
            v_schema: Any = None
    ) -> Any:
        """
        更新提示词模板
        
        :param data_id: 模板ID
        :param data: 更新数据
        :param v_options: 查询选项
        :param v_return_obj: 是否返回对象
        :param v_schema: 指定的序列化对象
        :return: 更新后的数据
        """
        obj = await self.get_data(data_id, v_options=v_options)
        
        # 如果更新名称，检查是否重复
        if data.name and data.name != obj.name:
            existing = await self.get_data(
                app_id=obj.app_id,
                name=data.name,
                v_return_none=True
            )
            if existing:
                raise CustomException(
                    f"应用下已存在模板名称 '{data.name}'",
                    code=status.HTTP_ERROR
                )
        
        # 如果更新内容，自动提取变量
        update_data = data.model_dump(exclude_none=True)
        if data.content is not None and data.variables is None:
            update_data["variables"] = PromptParser.extract_variables(data.content)
        
        for key, value in update_data.items():
            setattr(obj, key, value)
        
        await self.flush(obj)
        
        return await self.out_dict(obj, None, v_return_obj, v_schema)

