#!/usr/bin/python
# -*- coding: utf-8 -*-
# @version        : 1.0
# @Create Time    : 2025/01/07
# @File           : provider.py
# @IDE            : PyCharm
# @desc           : 模型提供商查询参数

from fastapi import Depends, Query
from core.dependencies import Paging, QueryParams


class ProviderParams(QueryParams):
    """提供商列表查询参数"""
    
    def __init__(
            self,
            name: str | None = Query(None, title="提供商名称"),
            type: str | None = Query(None, title="提供商类型"),
            is_valid: bool | None = Query(None, title="是否有效"),
            params: Paging = Depends()
    ):
        super().__init__(params)
        self.name = ("like", name)
        self.type = type
        self.is_valid = is_valid










