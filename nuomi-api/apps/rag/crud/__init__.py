#!/usr/bin/python
# -*- coding: utf-8 -*-
# @version        : 1.0
# @Create Time    : 2024/12/01
# @File           : __init__.py
# @IDE            : PyCharm
# @desc           : RAG CRUD

from .dataset import DatasetDal
from .document import DocumentDal

__all__ = ["DatasetDal", "DocumentDal"]





