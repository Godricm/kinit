#!/usr/bin/python
# -*- coding: utf-8 -*-
# @version        : 1.0
# @Create Time    : 2025/01/08
# @File           : app.py
# @IDE            : PyCharm
# @desc           : LLM应用查询参数

from fastapi import Depends, Query
from core.dependencies import Paging, QueryParams


class AppParams(QueryParams):
    """应用列表查询参数"""
    
    def __init__(
            self,
            name: str | None = Query(None, title="应用名称"),
            mode: str | None = Query(None, title="应用模式"),
            status: str | None = Query(None, title="应用状态"),
            is_public: bool | None = Query(None, title="是否公开"),
            params: Paging = Depends()
    ):
        super().__init__(params)
        self.name = ("like", name)
        self.mode = mode
        self.status = status
        self.is_public = is_public





