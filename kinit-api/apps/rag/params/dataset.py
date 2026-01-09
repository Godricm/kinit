#!/usr/bin/python
# -*- coding: utf-8 -*-
# @version        : 1.0
# @Create Time    : 2024/12/01
# @File           : dataset.py
# @IDE            : PyCharm
# @desc           : 知识库查询参数

from core.dependencies import Paging, QueryParams


class DatasetParams(QueryParams):
    """知识库查询参数"""

    def __init__(
        self,
        name: str | None = None,
        indexing_technique: str | None = None,
        permission: str | None = None,
        created_by: int | None = None,
        page: int = 1,
        limit: int = 10
    ):
        super().__init__(page=page, limit=limit)
        self.name = name
        self.indexing_technique = indexing_technique
        self.permission = permission
        self.created_by = created_by
        self.v_order = "desc"
        self.v_order_field = "create_datetime"

    def to_filter(self) -> dict:
        """转换为过滤条件"""
        filters = {}
        if self.name:
            filters["name__contains"] = self.name
        if self.indexing_technique:
            filters["indexing_technique"] = self.indexing_technique
        if self.permission:
            filters["permission"] = self.permission
        if self.created_by:
            filters["created_by"] = self.created_by
        return filters


class DocumentParams(QueryParams):
    """文档查询参数"""

    def __init__(
        self,
        dataset_id: int | None = None,
        name: str | None = None,
        file_type: str | None = None,
        indexing_status: str | None = None,
        created_by: int | None = None,
        page: int = 1,
        limit: int = 10
    ):
        super().__init__(page=page, limit=limit)
        self.dataset_id = dataset_id
        self.name = name
        self.file_type = file_type
        self.indexing_status = indexing_status
        self.created_by = created_by
        self.v_order = "desc"
        self.v_order_field = "create_datetime"

    def to_filter(self) -> dict:
        """转换为过滤条件"""
        filters = {}
        if self.dataset_id:
            filters["dataset_id"] = self.dataset_id
        if self.name:
            filters["name__contains"] = self.name
        if self.file_type:
            filters["file_type"] = self.file_type
        if self.indexing_status:
            filters["indexing_status"] = self.indexing_status
        if self.created_by:
            filters["created_by"] = self.created_by
        return filters

