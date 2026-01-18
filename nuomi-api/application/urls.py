# -*- coding: utf-8 -*-
# @version        : 1.0
# @Create Time    : 2021/10/19 15:47
# @File           : urls.py
# @IDE            : PyCharm
# @desc           : 路由文件

from apps.vadmin.auth.utils.login import app as auth_app
from apps.vadmin.auth.views import app as vadmin_auth_app
from apps.vadmin.system.views import app as vadmin_system_app
from apps.vadmin.record.views import app as vadmin_record_app
from apps.vadmin.workplace.views import app as vadmin_workplace_app
from apps.vadmin.analysis.views import app as vadmin_analysis_app
from apps.vadmin.help.views import app as vadmin_help_app
from apps.vadmin.resource.views import app as vadmin_resource_app
from apps.llm.views.provider import app as llm_provider_app
from apps.llm.views.app import app as llm_app_app
from apps.llm.views.prompt import app as llm_prompt_app
from apps.llm.views.chat import app as llm_chat_app
from apps.llm.views.tool import router as llm_tool_app
from apps.llm.views.agent_chat import router as llm_agent_app
from apps.rag.views.dataset import app as rag_dataset_app
from apps.rag.views.retrieval import app as rag_retrieval_app
from apps.rag.views import rag_config_router  # RAG配置路由
from apps.workflow.views import workflow_router, workflow_run_router, workflow_debug_router, workflow_trigger_router, workflow_template_router  # 工作流路由


# 引入应用中的路由
urlpatterns = [
    {"ApiRouter": auth_app, "prefix": "/auth", "tags": ["系统认证"]},
    {"ApiRouter": vadmin_auth_app, "prefix": "/vadmin/auth", "tags": ["权限管理"]},
    {"ApiRouter": vadmin_system_app, "prefix": "/vadmin/system", "tags": ["系统管理"]},
    {"ApiRouter": vadmin_record_app, "prefix": "/vadmin/record", "tags": ["记录管理"]},
    {"ApiRouter": vadmin_workplace_app, "prefix": "/vadmin/workplace", "tags": ["工作区管理"]},
    {"ApiRouter": vadmin_analysis_app, "prefix": "/vadmin/analysis", "tags": ["数据分析管理"]},
    {"ApiRouter": vadmin_help_app, "prefix": "/vadmin/help", "tags": ["帮助中心管理"]},
    {"ApiRouter": vadmin_resource_app, "prefix": "/vadmin/resource", "tags": ["资源管理"]},
    {"ApiRouter": llm_provider_app, "prefix": "/llm", "tags": ["LLM管理"]},
    {"ApiRouter": llm_app_app, "prefix": "/llm", "tags": ["LLM管理"]},
    {"ApiRouter": llm_prompt_app, "prefix": "/llm", "tags": ["LLM管理"]},
    {"ApiRouter": llm_chat_app, "prefix": "/llm", "tags": ["LLM管理"]},
    {"ApiRouter": llm_tool_app, "prefix": "/llm", "tags": ["工具管理"]},
    {"ApiRouter": llm_agent_app, "prefix": "/llm", "tags": ["Agent对话"]},
    {"ApiRouter": rag_dataset_app, "prefix": "/rag", "tags": ["知识库管理"]},
    {"ApiRouter": rag_retrieval_app, "prefix": "/rag", "tags": ["知识库管理"]},
    {"ApiRouter": rag_config_router, "prefix": "", "tags": ["RAG配置"]},  # RAG配置API（已包含/rag前缀）
    {"ApiRouter": workflow_router, "prefix": "/workflow", "tags": ["工作流管理"]},
    {"ApiRouter": workflow_run_router, "prefix": "/workflow", "tags": ["工作流执行"]},
    {"ApiRouter": workflow_debug_router, "prefix": "/workflow", "tags": ["工作流调试"]},
    {"ApiRouter": workflow_trigger_router, "prefix": "/workflow", "tags": ["工作流触发器"]},
    {"ApiRouter": workflow_template_router, "prefix": "/workflow", "tags": ["模板市场"]},
]
