#!/usr/bin/python
# -*- coding: utf-8 -*-
# @version        : 2.0
# @Create Time    : 2025/01/08
# @File           : chat.py
# @IDE            : PyCharm
# @desc           : 对话 API 接口（v2.0 升级版）

import json
import re
from typing import Optional
from fastapi import APIRouter, Depends, Path, Body
from fastapi.responses import StreamingResponse
from utils.response import SuccessResponse
from apps.vadmin.auth.utils.current import AllUserAuth
from apps.vadmin.auth.utils.validation.auth import Auth
from core.dependencies import IdList
from core.exception import CustomException
from utils import status
from .. import schemas, crud
from ..services.chat_service import ChatService
from ..params.conversation import ConversationParams

app = APIRouter()


async def sse_generator(chat_service: ChatService, request: schemas.ChatRequest, user_id: int):
    """
    SSE 生成器（v2.0 升级版）
    支持新的事件系统
    """
    try:
        async for chunk in chat_service.chat(request, user_id):
            # v2.0: chunk 已经是 SSE 格式的字符串
            if isinstance(chunk, str):
                yield chunk
            elif isinstance(chunk, dict):
                # 兼容旧版本
                if "event" in chunk:
                    yield f"event: {chunk['event']}\n"
                    yield f"data: {chunk['data']}\n\n"
                else:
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
    发送聊天消息（v2.0 升级版）
    
    支持流式和非流式响应
    新增功能：
    - UUID 支持
    - 多种事件类型
    - Token 和费用统计
    - 性能追踪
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
        # 非流式响应：解析 SSE 格式，提取 JSON 数据
        result_data = None
        async for chunk in chat_service.chat(request, auth.user.id):
            # chunk 是 SSE 格式字符串，例如: "event: message\ndata: {...}\n\n"
            # 提取 data 部分
            if chunk:
                # 查找 data: 后面的内容
                data_match = re.search(r'data:\s*({.*?})\s*\n', chunk, re.DOTALL)
                if data_match:
                    try:
                        data_json = json.loads(data_match.group(1))
                        # 如果是 message 事件，保存数据
                        if data_json.get('event') == 'message' or 'content' in data_json:
                            result_data = data_json
                    except json.JSONDecodeError:
                        pass
        
        # 如果没有解析到数据，返回错误
        if not result_data:
            raise CustomException("无法解析响应数据", code=status.HTTP_ERROR)
        
        # 转换为前端期望的格式
        response_data = {
            "conversation_id": result_data.get("conversation_id_int") or result_data.get("conversation_id"),
            "message_id": result_data.get("message_id_int") or result_data.get("message_id"),
            "content": result_data.get("content", ""),
            "finish_reason": result_data.get("finish_reason", "stop"),
            "usage": result_data.get("usage", {})
        }
        
        return SuccessResponse(response_data)


@app.post("/messages/{message_id}/feedback", summary="添加消息反馈")
async def add_message_feedback(
        message_id: int = Path(..., description="消息 ID"),
        feedback: schemas.MessageFeedbackIn = Body(...),
        auth: Auth = Depends(AllUserAuth())
):
    """
    添加消息反馈（点赞/点踩）
    
    Args:
        message_id: 消息 ID
        feedback: 反馈数据（rating: like/dislike, content: 反馈内容）
        
    Returns:
        反馈结果
    """
    # 验证消息存在性和权限
    message = await crud.MessageDal(auth.db).get_data(message_id, v_return_obj=True)
    if not message:
        raise CustomException("消息不存在", code=status.HTTP_404)
    
    # 验证对话权限
    conv = await crud.ConversationDal(auth.db).get_data(message.conversation_id, v_return_obj=True)
    if not conv or conv.user_id != auth.user.id:
        raise CustomException("无权访问该消息", code=status.HTTP_403)
    
    # 添加反馈
    chat_service = ChatService(auth.db)
    result = await chat_service.add_feedback(message_id, feedback, auth.user.id)
    
    return SuccessResponse(result, msg="反馈已保存")


@app.post("/messages/{message_id}/annotation", summary="添加消息注释")
async def add_message_annotation(
        message_id: int = Path(..., description="消息 ID"),
        annotation: schemas.MessageAnnotationIn = Body(...),
        auth: Auth = Depends(AllUserAuth())
):
    """
    添加消息注释（标注改进）
    
    Args:
        message_id: 消息 ID
        annotation: 注释数据（question: 原始问题, content: 改进后的回答）
        
    Returns:
        注释对象
    """
    # 验证消息存在性和权限
    message = await crud.MessageDal(auth.db).get_data(message_id, v_return_obj=True)
    if not message:
        raise CustomException("消息不存在", code=status.HTTP_404)
    
    # 验证对话权限
    conv = await crud.ConversationDal(auth.db).get_data(message.conversation_id, v_return_obj=True)
    if not conv or conv.user_id != auth.user.id:
        raise CustomException("无权访问该消息", code=status.HTTP_403)
    
    # 添加注释
    chat_service = ChatService(auth.db)
    result = await chat_service.add_annotation(message_id, annotation, auth.user.id)
    
    return SuccessResponse(
        schemas.MessageAnnotationOut.model_validate(result).model_dump(),
        msg="注释已保存"
    )


@app.get("/annotations", summary="获取应用的注释列表")
async def get_annotations(
        app_id: int,
        limit: int = 100,
        offset: int = 0,
        auth: Auth = Depends(AllUserAuth())
):
    """
    获取应用的注释列表
    
    Args:
        app_id: 应用 ID
        limit: 每页数量
        offset: 偏移量
        
    Returns:
        注释列表
    """
    # 验证应用权限
    app = await crud.AppDal(auth.db).get_data(app_id, v_return_obj=True)
    if not app:
        raise CustomException("应用不存在", code=status.HTTP_404)
    
    # 获取注释列表
    annotations = await crud.MessageAnnotationDal(auth.db).get_app_annotations(
        app_id=app_id,
        limit=limit,
        offset=offset
    )
    
    return SuccessResponse(annotations, count=len(annotations))


@app.delete("/annotations/{annotation_id}", summary="删除注释")
async def delete_annotation(
        annotation_id: int = Path(..., description="注释 ID"),
        auth: Auth = Depends(AllUserAuth())
):
    """
    删除注释
    
    Args:
        annotation_id: 注释 ID
        
    Returns:
        删除结果
    """
    # 验证注释存在性和权限
    annotation = await crud.MessageAnnotationDal(auth.db).get_data(annotation_id, v_return_obj=True)
    if not annotation:
        raise CustomException("注释不存在", code=status.HTTP_404)
    
    if annotation.account_id != auth.user.id:
        raise CustomException("无权删除该注释", code=status.HTTP_403)
    
    # 删除注释
    await crud.MessageAnnotationDal(auth.db).delete_annotation(annotation_id)
    
    return SuccessResponse(msg="删除成功")


@app.post("/conversations", summary="创建新对话")
async def create_conversation(
        data: schemas.ConversationIn,
        auth: Auth = Depends(AllUserAuth())
):
    """创建新对话（v2.0 升级版，支持更多字段）"""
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
        raise CustomException("对话不存在", code=status.HTTP_404)
    
    # 验证权限
    if conv_obj.user_id != auth.user.id:
        raise CustomException("无权访问该对话", code=status.HTTP_403)
    
    # 获取消息列表
    messages = await crud.MessageDal(auth.db).get_conversation_messages(data_id)
    
    # 转换为字典并添加消息列表
    conv_dict = schemas.ConversationOut.model_validate(conv_obj).model_dump()
    conv_dict["messages"] = messages
    
    return SuccessResponse(conv_dict)


@app.put("/conversations/{data_id}/pin", summary="置顶/取消置顶对话")
async def pin_conversation(
        data_id: int,
        is_pinned: bool = Body(..., embed=True),
        auth: Auth = Depends(AllUserAuth())
):
    """置顶或取消置顶对话"""
    # 验证权限
    conv_obj = await crud.ConversationDal(auth.db).get_data(data_id, v_schema=None, v_return_none=True)
    if not conv_obj:
        raise CustomException("对话不存在", code=status.HTTP_404)
    
    if conv_obj.user_id != auth.user.id:
        raise CustomException("无权操作该对话", code=status.HTTP_403)
    
    # 置顶/取消置顶
    await crud.ConversationDal(auth.db).pin_conversation(data_id, is_pinned)
    
    return SuccessResponse(msg="操作成功")


@app.put("/conversations/{data_id}", summary="更新对话")
async def update_conversation(
        data_id: int,
        title: Optional[str] = Body(None),
        summary: Optional[str] = Body(None),
        is_pinned: Optional[int] = Body(None),
        auth: Auth = Depends(AllUserAuth())
):
    """更新对话信息（重命名等）"""
    # 验证权限
    conv_obj = await crud.ConversationDal(auth.db).get_data(data_id, v_schema=None, v_return_none=True)
    if not conv_obj:
        raise CustomException("对话不存在", code=status.HTTP_404)
    
    if conv_obj.user_id != auth.user.id:
        raise CustomException("无权操作该对话", code=status.HTTP_403)
    
    # 更新数据
    if title is not None:
        conv_obj.title = title
    if summary is not None:
        conv_obj.summary = summary
    if is_pinned is not None:
        conv_obj.is_pinned = is_pinned
    
    await crud.ConversationDal(auth.db).flush(conv_obj)
    
    return SuccessResponse(msg="更新成功")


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
            raise CustomException(f"对话 {conv_id} 不存在", code=status.HTTP_404)
        if conv_obj.user_id != auth.user.id:
            raise CustomException(f"无权删除对话 {conv_id}", code=status.HTTP_403)
    
    await crud.ConversationDal(auth.db).delete_datas(ids=ids.ids, v_soft=True)
    return SuccessResponse("删除成功")


# ==================== 消息操作 API ====================

@app.put("/messages/{message_id}", summary="更新消息内容")
async def update_message(
        message_id: int,
        content: str = Body(..., embed=True),
        auth: Auth = Depends(AllUserAuth())
):
    """更新消息内容（仅支持用户消息）"""
    # 获取消息
    msg_obj = await crud.MessageDal(auth.db).get_data(message_id, v_schema=None, v_return_none=True)
    if not msg_obj:
        raise CustomException("消息不存在", code=status.HTTP_404)
    
    # 验证权限（通过对话验证）
    conv_obj = await crud.ConversationDal(auth.db).get_data(msg_obj.conversation_id, v_schema=None, v_return_none=True)
    if not conv_obj or conv_obj.user_id != auth.user.id:
        raise CustomException("无权操作该消息", code=status.HTTP_403)
    
    # 只允许编辑用户消息
    if msg_obj.role != 'user':
        raise CustomException("仅支持编辑用户消息", code=status.HTTP_400)
    
    # 更新内容
    msg_obj.content = content
    await crud.MessageDal(auth.db).flush(msg_obj)
    
    return SuccessResponse(msg="消息已更新")


@app.delete("/messages/{message_id}", summary="删除消息")
async def delete_message(
        message_id: int,
        auth: Auth = Depends(AllUserAuth())
):
    """删除消息（软删除）"""
    # 获取消息
    msg_obj = await crud.MessageDal(auth.db).get_data(message_id, v_schema=None, v_return_none=True)
    if not msg_obj:
        raise CustomException("消息不存在", code=status.HTTP_404)
    
    # 验证权限（通过对话验证）
    conv_obj = await crud.ConversationDal(auth.db).get_data(msg_obj.conversation_id, v_schema=None, v_return_none=True)
    if not conv_obj or conv_obj.user_id != auth.user.id:
        raise CustomException("无权操作该消息", code=status.HTTP_403)
    
    # 软删除
    await crud.MessageDal(auth.db).delete_datas(ids=[message_id], v_soft=True)
    
    return SuccessResponse(msg="消息已删除")

