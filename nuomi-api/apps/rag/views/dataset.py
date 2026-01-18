#!/usr/bin/python
# -*- coding: utf-8 -*-
# @version        : 1.0
# @Create Time    : 2024/12/01
# @File           : dataset.py
# @IDE            : PyCharm
# @desc           : 知识库管理 API

from fastapi import APIRouter, Depends, UploadFile, File
from typing import List
from utils.response import SuccessResponse, ErrorResponse
from core.dependencies import IdList
from apps.vadmin.auth.utils.current import AllUserAuth
from apps.vadmin.auth.utils.validation.auth import Auth
from .. import schemas, crud, params
from utils.file.minio_storage import MinIOStorage, MinIOConf
from application import settings
from loguru import logger

app = APIRouter()


# ==================== 知识库管理 ====================

@app.get("/datasets", summary="获取知识库列表")
async def get_datasets(
    p: params.DatasetParams = Depends(),
    auth: Auth = Depends(AllUserAuth())
):
    """获取知识库列表"""
    datas, count = await crud.DatasetDal(auth.db).get_datas(
        **p.dict(),
        v_return_count=True,
        v_schema=schemas.DatasetOut
    )
    return SuccessResponse(datas, count=count)


@app.get("/datasets/simple", summary="获取知识库简化列表")
async def get_datasets_simple(
    auth: Auth = Depends(AllUserAuth())
):
    """获取知识库简化列表（用于下拉框）"""
    datas = await crud.DatasetDal(auth.db).get_simple_list(
        created_by=auth.user.id
    )
    return SuccessResponse(datas)


@app.get("/datasets/{data_id}", summary="获取知识库详情")
async def get_dataset(
    data_id: int,
    include_documents: bool = False,
    auth: Auth = Depends(AllUserAuth())
):
    """获取知识库详情"""
    if include_documents:
        result = await crud.DatasetDal(auth.db).get_dataset_with_documents(data_id)
        if not result:
            return ErrorResponse("知识库不存在")
    else:
        result = await crud.DatasetDal(auth.db).get_data(
            data_id,
            v_schema=schemas.DatasetOut
        )
    return SuccessResponse(result)


@app.post("/datasets", summary="创建知识库")
async def create_dataset(
    data: schemas.DatasetIn,
    auth: Auth = Depends(AllUserAuth())
):
    """创建知识库"""
    # 手动构造数据字典（因为 DatasetDal 没有重写 create_data）
    obj_dict = data.model_dump()
    obj_dict["created_by"] = auth.user.id
    
    result = await crud.DatasetDal(auth.db).create_data(
        data=obj_dict,
        v_schema=schemas.DatasetOut
    )
    return SuccessResponse(result, msg="创建成功")


@app.put("/datasets/{data_id}", summary="更新知识库")
async def update_dataset(
    data_id: int,
    data: schemas.DatasetUpdate,
    auth: Auth = Depends(AllUserAuth())
):
    """更新知识库"""
    # 权限检查：只能更新自己创建的知识库
    dataset_obj = await crud.DatasetDal(auth.db).get_data(
        data_id,
        v_schema=None,
        v_return_none=True
    )
    if not dataset_obj:
        return ErrorResponse("知识库不存在")
    
    if dataset_obj.created_by != auth.user.id and not auth.user.is_superuser:
        return ErrorResponse("无权限操作")

    obj_dict = data.model_dump(exclude_unset=True)
    await crud.DatasetDal(auth.db).put_data(data_id, obj_dict)
    return SuccessResponse(msg="更新成功")


@app.delete("/datasets", summary="批量删除知识库")
async def delete_datasets(
    ids: IdList,
    auth: Auth = Depends(AllUserAuth())
):
    """批量删除知识库"""
    # 权限检查
    for dataset_id in ids.ids:
        dataset_obj = await crud.DatasetDal(auth.db).get_data(
            dataset_id,
            v_schema=None,
            v_return_none=True
        )
        if not dataset_obj:
            continue
        
        if dataset_obj.created_by != auth.user.id and not auth.user.is_superuser:
            return ErrorResponse(f"无权限删除知识库 ID: {dataset_id}")

    count = await crud.DatasetDal(auth.db).delete_datas(ids=ids.ids, soft=True)
    return SuccessResponse(msg=f"成功删除 {count} 条数据")


# ==================== 文档管理 ====================

@app.get("/datasets/{dataset_id}/documents", summary="获取文档列表")
async def get_documents(
    dataset_id: int,
    p: params.DocumentParams = Depends(),
    auth: Auth = Depends(AllUserAuth())
):
    """获取指定知识库的文档列表"""
    filter_dict = p.dict()
    filter_dict["dataset_id"] = dataset_id
    datas, count = await crud.DocumentDal(auth.db).get_datas(
        **filter_dict,
        v_return_count=True,
        v_schema=schemas.DocumentOut
    )
    return SuccessResponse(datas, count=count)


@app.get("/documents/{data_id}", summary="获取文档详情")
async def get_document(
    data_id: int,
    auth: Auth = Depends(AllUserAuth())
):
    """获取文档详情"""
    result = await crud.DocumentDal(auth.db).get_data(
        data_id,
        v_schema=schemas.DocumentOut
    )
    return SuccessResponse(result)


@app.post("/datasets/{dataset_id}/documents/upload", summary="上传文档")
async def upload_document(
    dataset_id: int,
    file: UploadFile = File(...),
    auth: Auth = Depends(AllUserAuth())
):
    """上传文档到知识库"""
    # 验证知识库是否存在
    dataset_obj = await crud.DatasetDal(auth.db).get_data(
        dataset_id,
        v_schema=None,
        v_return_none=True
    )
    if not dataset_obj:
        return ErrorResponse("知识库不存在")
    
    if dataset_obj.created_by != auth.user.id and not auth.user.is_superuser:
        return ErrorResponse("无权限操作")

    # 验证文件类型
    allowed_extensions = ['.pdf', '.docx', '.doc', '.txt', '.md']
    file_ext = '.' + file.filename.split('.')[-1].lower() if '.' in file.filename else ''
    if file_ext not in allowed_extensions:
        return ErrorResponse(f"不支持的文件类型: {file_ext}")

    try:
        # 读取文件内容
        file_content = await file.read()
        file_size = len(file_content)
        
        # 根据配置选择存储方式
        storage_type = settings.STORAGE_TYPE
        file_url = None
        
        if storage_type == "minio":
            try:
                # 上传到 MinIO
                minio_config = MinIOConf(**settings.MINIO_CONFIG)
                minio_storage = MinIOStorage(minio_config)
                
                # 创建临时 UploadFile 对象用于上传
                from io import BytesIO
                from fastapi import UploadFile as FastAPIUploadFile
                temp_file = FastAPIUploadFile(
                    filename=file.filename,
                    file=BytesIO(file_content),
                    size=file_size,
                    headers=file.headers
                )
                
                file_url = await minio_storage.upload_file(
                    path=f"datasets/{dataset_id}",
                    file=temp_file
                )
            except Exception as minio_error:
                logger.warning(f"MinIO上传失败，降级到本地存储: {minio_error}")
                storage_type = "local"
        
        if storage_type == "local" or file_url is None:
            # 使用本地存储
            from utils.file.file_manage import FileManage
            from io import BytesIO
            from fastapi import UploadFile as FastAPIUploadFile
            
            # 重新创建 UploadFile 对象（file.read() 后需要重置）
            temp_file = FastAPIUploadFile(
                filename=file.filename,
                file=BytesIO(file_content),
                size=file_size,
                headers=file.headers
            )
            
            file_manager = FileManage(temp_file, f"datasets/{dataset_id}")
            result = await file_manager.async_save_local()
            file_url = result['remote_path']
            storage_type = "local"

        # 创建文档记录
        doc_data = {
            "dataset_id": dataset_id,
            "name": file.filename,
            "file_name": file.filename,
            "file_type": file_ext.replace('.', ''),
            "file_size": file_size,
            "file_url": file_url,
            "storage_type": storage_type,
            "indexing_status": "waiting",
            "created_by": auth.user.id
        }

        doc_obj = await crud.DocumentDal(auth.db).create_data(
            data=doc_data,
            v_return_obj=True,
            v_schema=schemas.DocumentOut
        )

        # 更新知识库文档计数
        await crud.DatasetDal(auth.db).update_document_count(dataset_id)

        # 将 ORM 对象转换为 Pydantic schema
        doc_out = schemas.DocumentOut.model_validate(doc_obj)
        return SuccessResponse(doc_out.model_dump(), msg="文件上传成功")

    except Exception as e:
        logger.error(f"文件上传失败: {e}")
        return ErrorResponse(f"文件上传失败: {str(e)}")


@app.delete("/documents", summary="批量删除文档")
async def delete_documents(
    ids: IdList,
    auth: Auth = Depends(AllUserAuth())
):
    """批量删除文档"""
    # 权限检查并收集需要更新的知识库ID
    dataset_ids = set()
    for doc_id in ids.ids:
        doc_obj = await crud.DocumentDal(auth.db).get_data(
            doc_id,
            v_schema=None,
            v_return_none=True
        )
        if not doc_obj:
            continue
        
        if doc_obj.created_by != auth.user.id and not auth.user.is_superuser:
            return ErrorResponse(f"无权限删除文档 ID: {doc_id}")
        
        dataset_ids.add(doc_obj.dataset_id)

    count = await crud.DocumentDal(auth.db).delete_datas(ids=ids.ids, soft=True)

    # 更新所有相关知识库的文档计数
    for dataset_id in dataset_ids:
        await crud.DatasetDal(auth.db).update_document_count(dataset_id)

    return SuccessResponse(msg=f"成功删除 {count} 条数据")


@app.post("/documents/{doc_id}/start-indexing", summary="开始索引文档")
async def start_indexing(
    doc_id: int,
    auth: Auth = Depends(AllUserAuth())
):
    """开始索引文档（触发后台任务）"""
    # 验证文档是否存在
    doc_obj = await crud.DocumentDal(auth.db).get_data(
        doc_id,
        v_schema=None,
        v_return_none=True
    )
    if not doc_obj:
        return ErrorResponse("文档不存在")
    
    if doc_obj.created_by != auth.user.id and not auth.user.is_superuser:
        return ErrorResponse("无权限操作")

    # 获取知识库信息（用于获取 embedding 配置）
    dataset_obj = await crud.DatasetDal(auth.db).get_data(
        doc_obj.dataset_id,
        v_schema=None,
        v_return_none=True
    )
    if not dataset_obj:
        return ErrorResponse("知识库不存在")

    # 更新状态为 indexing
    await crud.DocumentDal(auth.db).update_indexing_status(
        doc_id,
        status="indexing"
    )

    # 触发 Celery 后台任务
    try:
        from apps.rag.tasks.indexing import index_document_task
        
        # 从知识库的 embedding_config 获取配置
        embedding_config = dataset_obj.embedding_config or {}
        
        # 优先使用知识库配置，其次使用全局配置
        embedding_provider = embedding_config.get('provider') or dataset_obj.embedding_model_provider or "openai"
        embedding_api_key = embedding_config.get('api_key') or getattr(settings, 'OPENAI_API_KEY', None)
        embedding_model = embedding_config.get('model') or embedding_config.get('model_id') or dataset_obj.embedding_model
        embedding_api_base = embedding_config.get('api_base')
        
        logger.info(f"准备发送索引任务: document_id={doc_id}, provider={embedding_provider}, model={embedding_model}")
        
        # 异步触发任务
        task = index_document_task.delay(
            document_id=doc_id,
            embedding_provider=embedding_provider,
            embedding_api_key=embedding_api_key,
            embedding_model=embedding_model,
            embedding_api_base=embedding_api_base
        )
        
        logger.info(f"索引任务已发送: task_id={task.id}")

        return SuccessResponse({
            'task_id': task.id,
            'document_id': doc_id,
            'status': 'indexing',
            'message': '索引任务已启动'
        })
    except Exception as e:
        logger.error(f"发送索引任务失败: {e}")
        return ErrorResponse(f"发送索引任务失败: {str(e)}")


@app.post("/datasets/{dataset_id}/reindex", summary="重建知识库索引")
async def reindex_dataset(
    dataset_id: int,
    auth: Auth = Depends(AllUserAuth())
):
    """重建整个知识库的索引"""
    # 验证知识库是否存在
    dataset_obj = await crud.DatasetDal(auth.db).get_data(
        dataset_id,
        v_schema=None,
        v_return_none=True
    )
    if not dataset_obj:
        return ErrorResponse("知识库不存在")
    
    if dataset_obj.created_by != auth.user.id and not auth.user.is_superuser:
        return ErrorResponse("无权限操作")

    # 触发重建索引任务
    from apps.rag.tasks.indexing import reindex_dataset_task
    task = reindex_dataset_task.delay(dataset_id)

    return SuccessResponse({
        'task_id': task.id,
        'message': '重建索引任务已启动'
    })


@app.get("/tasks/{task_id}/status", summary="查询任务状态")
async def get_task_status(
    task_id: str,
    auth: Auth = Depends(AllUserAuth())
):
    """查询 Celery 任务状态"""
    from celery.result import AsyncResult
    from core.celery_app import celery_app
    
    task_result = AsyncResult(task_id, app=celery_app)
    
    return SuccessResponse({
        'task_id': task_id,
        'status': task_result.state,
        'result': task_result.result if task_result.ready() else None
    })

