#!/usr/bin/python
# -*- coding: utf-8 -*-
# @version        : 1.0
# @Create Time    : 2026/01/14
# @File           : model_utils.py
# @IDE            : PyCharm
# @desc           : 模型工具函数

def get_category_from_model_type(model_type: str) -> str:
    """
    从模型类型推导出分类
    
    Args:
        model_type: 模型类型（text/embedding/rerank/audio/video/image/speech/tts）
    
    Returns:
        模型分类（llm/embedding/rerank/audio/video/multimodal）
    """
    category_map = {
        "text": "llm",
        "embedding": "embedding",
        "rerank": "rerank",
        "audio": "audio",
        "speech": "audio",
        "tts": "audio",
        "video": "video",
        "image": "multimodal"
    }
    return category_map.get(model_type, "other")








