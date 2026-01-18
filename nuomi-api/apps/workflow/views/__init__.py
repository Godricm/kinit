#!/usr/bin/python
# -*- coding: utf-8 -*-
# @version        : 1.0
# @Create Time    : 2026/01/18
# @File           : __init__.py
# @IDE            : PyCharm
# @desc           : 工作流视图

from .workflow import router as workflow_router
from .workflow_run import router as workflow_run_router
from .workflow_debug import router as workflow_debug_router
from .workflow_trigger import router as workflow_trigger_router
from .workflow_template import router as workflow_template_router

__all__ = [
    "workflow_router",
    "workflow_run_router",
    "workflow_debug_router",
    "workflow_trigger_router",
    "workflow_template_router"
]

