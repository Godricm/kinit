#!/usr/bin/python
# -*- coding: utf-8 -*-
# @version        : 1.0
# @Create Time    : 2025/01/08
# @File           : prompt.py
# @IDE            : PyCharm
# @desc           : 提示词模板查询参数

from fastapi import Depends, Query
from core.dependencies import Paging, QueryParams


class PromptParams(QueryParams):
    """提示词模板列表查询参数"""
    
    def __init__(
            self,
            app_id: int | None = Query(None, title="应用ID"),
            name: str | None = Query(None, title="模板名称"),
            is_system: bool | None = Query(None, title="是否系统提示词"),
            params: Paging = Depends()
    ):
        super().__init__(params)
        self.app_id = app_id
        self.name = ("like", name)
        self.is_system = is_system

