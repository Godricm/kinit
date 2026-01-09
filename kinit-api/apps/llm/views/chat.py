#!/usr/bin/python
# -*- coding: utf-8 -*-
# @version        : 1.0
# @Create Time    : 2025/01/08
# @File           : chat.py
# @IDE            : PyCharm
# @desc           : 对话 API 接口

import json
from fastapi import APIRouter, Depends
from fastapi.responses import StreamingResponse
from utils.response import SuccessResponse
from apps.vadmin.auth.utils.current import AllUserAuth
from apps.vadmin.auth.utils.validation.auth import Auth
from core.dependencies import IdList
from .. import schemas, crud
from ..services.chat_service import ChatService
from ..params.conversation import ConversationParams

app = APIRouter()


async def sse_generator(chat_service: ChatService, request: schemas.ChatRequest, user_id: int):
    """SSE 生成器"""
    try:
        async for chunk in chat_service.chat(request, user_id):
            if isinstance(chunk, dict):
                if "event" in chunk:
                    # SSE 格式
                    yield f"event: {chunk['event']}\n"
                    yield f"data: {chunk['data']}\n\n"
                else:
                    # 普通响应
                    yield f"data: {json.dumps(chunk, ensure_ascii=False)}\n\n"
    except Exception as e:
        error_data = json.dumps({"error": str(e)}, ensure_ascii=False)
        yield f"event: error\n"
        yield f"data: {error_data}\n\n"


@app.post("/chat", summary="发送聊天消息（支持流式）")
async def chat(
        request: schemas.ChatRequest,
        auth: Auth = Depends(AllUserAuth())
):
    """
    发送聊天消息
    
    支持流式和非流式响应
    """
    chat_service = ChatService(auth.db)
    
    if request.stream:
        # 流式响应（SSE）
        return StreamingResponse(
            sse_generator(chat_service, request, auth.user.id),
            media_type="text/event-stream",
            headers={
                "Cache-Control": "no-cache",
                "Connection": "keep-alive",
                "X-Accel-Buffering": "no"  # 禁用 Nginx 缓冲
            }
        )
    else:
        # 非流式响应
        result = None
        async for chunk in chat_service.chat(request, auth.user.id):
            result = chunk
        return SuccessResponse(result)


@app.post("/conversations", summary="创建新对话")
async def create_conversation(
        data: schemas.ConversationIn,
        auth: Auth = Depends(AllUserAuth())
):
    """创建新对话"""
    result = await crud.ConversationDal(auth.db).create_data(data, auth.user.id)
    return SuccessResponse(result)


@app.get("/conversations", summary="获取对话列表")
async def get_conversations(
        params: ConversationParams = Depends(),
        auth: Auth = Depends(AllUserAuth())
):
    """获取对话列表"""
    # 默认只返回当前用户的对话
    params.user_id = auth.user.id
    datas, count = await crud.ConversationDal(auth.db).get_datas(
        **params.dict(),
        v_return_count=True
    )
    return SuccessResponse(datas, count=count)


@app.get("/conversations/{data_id}", summary="获取对话详情")
async def get_conversation(
        data_id: int,
        auth: Auth = Depends(AllUserAuth())
):
    """获取对话详情（包含消息列表）"""
    # 获取 ORM 对象进行权限验证
    conv_obj = await crud.ConversationDal(auth.db).get_data(data_id, v_schema=None, v_return_none=True)
    if not conv_obj:
        from core.exception import CustomException
        from utils import status
        raise CustomException("对话不存在", code=status.HTTP_ERROR)
    
    # 验证权限
    if conv_obj.user_id != auth.user.id:
        from core.exception import CustomException
        from utils import status
        raise CustomException("无权访问该对话", code=status.HTTP_ERROR)
    
    # 获取消息列表
    messages = await crud.MessageDal(auth.db).get_conversation_messages(data_id)
    
    # 转换为字典并添加消息列表
    conv_dict = schemas.ConversationOut.model_validate(conv_obj).model_dump()
    conv_dict["messages"] = messages
    
    return SuccessResponse(conv_dict)


@app.delete("/conversations", summary="批量删除对话")
async def delete_conversations(
        ids: IdList,
        auth: Auth = Depends(AllUserAuth())
):
    """批量删除对话"""
    # 验证所有对话都属于当前用户
    for conv_id in ids.ids:
        conv_obj = await crud.ConversationDal(auth.db).get_data(conv_id, v_schema=None, v_return_none=True)
        if not conv_obj:
            from core.exception import CustomException
            from utils import status
            raise CustomException(f"对话 {conv_id} 不存在", code=status.HTTP_ERROR)
        if conv_obj.user_id != auth.user.id:
            from core.exception import CustomException
            from utils import status
            raise CustomException(f"无权删除对话 {conv_id}", code=status.HTTP_ERROR)
    
    await crud.ConversationDal(auth.db).delete_datas(ids=ids.ids, v_soft=True)
    return SuccessResponse("删除成功")

