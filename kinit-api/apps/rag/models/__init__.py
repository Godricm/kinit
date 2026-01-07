# -*- coding: utf-8 -*-
# @version        : 1.0
# @Create Time    : 2024/12/01
# @File           : __init__.py
# @IDE            : PyCharm
# @desc           : RAG模型

from .dataset import Dataset, DatasetDocument
from .chunk import DocumentChunk

__all__ = ["Dataset", "DatasetDocument", "DocumentChunk"]

