#!/usr/bin/python
# -*- coding: utf-8 -*-
# @version        : 1.0
# @Create Time    : 2024/12/01
# @File           : dataset.py
# @IDE            : PyCharm
# @desc           : 知识库查询参数

from fastapi import Depends, Query
from core.dependencies import Paging, QueryParams


class DatasetParams(QueryParams):
    """知识库查询参数"""

    def __init__(
        self,
        name: str | None = Query(None, title="知识库名称"),
        indexing_technique: str | None = Query(None, title="索引技术"),
        permission: str | None = Query(None, title="权限"),
        created_by: int | None = Query(None, title="创建人ID"),
        params: Paging = Depends()
    ):
        super().__init__(params)
        self.name = ("like", name) if name else None
        self.indexing_technique = indexing_technique
        self.permission = permission
        self.created_by = created_by
        self.v_order = "desc"
        self.v_order_field = "create_datetime"


class DocumentParams(QueryParams):
    """文档查询参数"""

    def __init__(
        self,
        name: str | None = Query(None, title="文档名称"),
        file_type: str | None = Query(None, title="文件类型"),
        indexing_status: str | None = Query(None, title="索引状态"),
        created_by: int | None = Query(None, title="创建人ID"),
        params: Paging = Depends()
    ):
        super().__init__(params)
        self.name = ("like", name) if name else None
        self.file_type = file_type
        self.indexing_status = indexing_status
        self.created_by = created_by
        self.v_order = "desc"
        self.v_order_field = "create_datetime"
