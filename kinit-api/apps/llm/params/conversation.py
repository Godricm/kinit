#!/usr/bin/python
# -*- coding: utf-8 -*-
# @version        : 1.0
# @Create Time    : 2025/01/08
# @File           : conversation.py
# @IDE            : PyCharm
# @desc           : 对话查询参数

from fastapi import Depends, Query
from core.dependencies import Paging, QueryParams


class ConversationParams(QueryParams):
    """对话列表查询参数"""
    
    def __init__(
            self,
            app_id: int | None = Query(None, title="应用ID"),
            user_id: int | None = Query(None, title="用户ID"),
            title: str | None = Query(None, title="对话标题"),
            params: Paging = Depends()
    ):
        super().__init__(params)
        self.app_id = app_id
        self.user_id = user_id
        self.title = ("like", title)





