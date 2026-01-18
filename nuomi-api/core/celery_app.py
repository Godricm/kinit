#!/usr/bin/python
# -*- coding: utf-8 -*-
# @version        : 1.0
# @Create Time    : 2024/12/01
# @File           : celery_app.py
# @IDE            : PyCharm
# @desc           : Celery 应用配置

from celery import Celery
from application import settings

# 创建 Celery 应用
celery_app = Celery(
    'nuomi',
    broker=settings.REDIS_DB_URL,
    backend=settings.REDIS_DB_URL,
    include=['apps.rag.tasks.indexing']  # 包含任务模块
)

# Celery 配置
celery_app.conf.update(
    # 时区设置
    timezone='Asia/Shanghai',
    enable_utc=True,
    
    # 任务序列化
    task_serializer='json',
    accept_content=['json'],
    result_serializer='json',
    
    # 任务结果配置
    result_expires=3600,  # 结果过期时间（秒）
    # result_backend_transport_options={'master_name': 'mymaster'},  # 仅在使用 Redis Sentinel 时需要
    
    # 任务路由
    task_routes={
        'apps.rag.tasks.indexing.*': {'queue': 'indexing'},
        'apps.rag.tasks.search.*': {'queue': 'search'},
    },
    
    # 任务优先级
    task_acks_late=True,
    task_reject_on_worker_lost=True,
    
    # Worker 配置
    worker_prefetch_multiplier=1,
    worker_max_tasks_per_child=1000,
    
    # 任务限速
    task_annotations={
        'apps.rag.tasks.indexing.index_document': {
            'rate_limit': '10/m'  # 每分钟最多 10 个任务
        }
    },
    
    # 任务时间限制
    task_time_limit=1800,  # 30 分钟
    task_soft_time_limit=1500,  # 25 分钟（软限制，可以捕获异常清理）
)

# 自动发现任务
celery_app.autodiscover_tasks(['apps.rag.tasks'])

