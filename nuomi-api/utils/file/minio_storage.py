#!/usr/bin/python
# -*- coding: utf-8 -*-
# @version        : 1.0
# @Create Time    : 2024/12/01
# @File           : minio_storage.py
# @IDE            : PyCharm
# @desc           : MinIO对象存储

import io
from fastapi import UploadFile
from pydantic import BaseModel
from minio import Minio
from minio.error import S3Error
from core.exception import CustomException
from core.logger import logger
from utils import status
from utils.file.file_base import FileBase


class MinIOConf(BaseModel):
    """MinIO配置模型"""
    endpoint: str           # MinIO服务地址，如：localhost:9000
    access_key: str         # 访问密钥
    secret_key: str         # 秘密密钥
    bucket: str             # Bucket名称
    secure: bool = False    # 是否使用HTTPS
    base_url: str = None    # 文件访问的基础URL，如：http://localhost:9000/nuomi-files


class MinIOStorage(FileBase):
    """
    MinIO对象存储
    
    使用Python SDK上传文件到MinIO，接口与AliyunOSS保持一致
    官方文档：https://min.io/docs/minio/linux/developers/python/API.html
    """

    def __init__(self, config: MinIOConf):
        """
        初始化MinIO客户端
        
        :param config: MinIO配置
        """
        try:
            self.client = Minio(
                config.endpoint,
                access_key=config.access_key,
                secret_key=config.secret_key,
                secure=config.secure
            )
            self.bucket = config.bucket
            self.base_url = config.base_url or f"{'https' if config.secure else 'http'}://{config.endpoint}/{config.bucket}"
            
            # 确保bucket存在
            if not self.client.bucket_exists(self.bucket):
                self.client.make_bucket(self.bucket)
                logger.info(f"创建MinIO bucket: {self.bucket}")
        except S3Error as e:
            logger.error(f"MinIO初始化失败: {e}")
            raise CustomException(f"MinIO连接失败: {str(e)}", code=status.HTTP_ERROR)
        except Exception as e:
            logger.error(f"MinIO初始化异常: {e}")
            raise CustomException(f"MinIO初始化失败: {str(e)}", code=status.HTTP_ERROR)

    async def upload_image(self, path: str, file: UploadFile, max_size: int = 10) -> str:
        """
        上传图片到MinIO
        
        :param path: 存储路径前缀，如：images/avatars
        :param file: 文件对象
        :param max_size: 图片文件最大值，单位 MB，默认 10MB
        :return: 上传后的文件URL
        """
        # 验证图片类型
        await self.validate_file(file, max_size, self.IMAGE_ACCEPT)
        # 生成文件路径
        object_path = self.generate_relative_path(path, file.filename)
        file_data = await file.read()
        return await self.__upload_file_to_minio(object_path, file_data)

    async def upload_video(self, path: str, file: UploadFile, max_size: int = 100) -> str:
        """
        上传视频到MinIO
        
        :param path: 存储路径前缀
        :param file: 文件对象
        :param max_size: 视频文件最大值，单位 MB，默认 100MB
        :return: 上传后的文件URL
        """
        # 验证视频类型
        await self.validate_file(file, max_size, self.VIDEO_ACCEPT)
        # 生成文件路径
        object_path = self.generate_relative_path(path, file.filename)
        file_data = await file.read()
        return await self.__upload_file_to_minio(object_path, file_data)

    async def upload_file(self, path: str, file: UploadFile) -> str:
        """
        上传文件到MinIO
        
        :param path: 存储路径前缀，如：datasets/documents
        :param file: 文件对象
        :return: 上传后的文件URL
        """
        # 生成文件路径
        object_path = self.generate_relative_path(path, file.filename)
        file_data = await file.read()
        return await self.__upload_file_to_minio(object_path, file_data, file.content_type)

    async def __upload_file_to_minio(self, object_path: str, file_data: bytes, content_type: str = None) -> str:
        """
        上传文件到MinIO
        
        :param object_path: 对象路径（包含文件名），如：datasets/20241201/xxx.pdf
        :param file_data: 文件数据
        :param content_type: 文件MIME类型
        :return: 上传后的文件URL
        """
        try:
            # 将文件数据转换为字节流
            file_stream = io.BytesIO(file_data)
            file_size = len(file_data)
            
            # 上传文件
            result = self.client.put_object(
                self.bucket,
                object_path,
                file_stream,
                file_size,
                content_type=content_type
            )
            
            logger.info(f"文件上传到MinIO成功: {object_path}, ETag: {result.etag}")
            
            # 返回文件URL
            file_url = f"{self.base_url}/{object_path}".replace("//", "/").replace("http:/", "http://").replace("https:/", "https://")
            return file_url
            
        except S3Error as e:
            logger.error(f"文件上传到MinIO失败: {e}")
            raise CustomException(f"上传文件失败: {str(e)}", code=status.HTTP_ERROR)
        except Exception as e:
            logger.error(f"文件上传到MinIO异常: {e}")
            raise CustomException(f"上传文件失败: {str(e)}", code=status.HTTP_ERROR)

    def delete_file(self, object_path: str) -> bool:
        """
        删除MinIO中的文件
        
        :param object_path: 对象路径
        :return: 是否删除成功
        """
        try:
            self.client.remove_object(self.bucket, object_path)
            logger.info(f"文件从MinIO删除成功: {object_path}")
            return True
        except S3Error as e:
            logger.error(f"文件从MinIO删除失败: {e}")
            return False

    def get_file_url(self, object_path: str, expires: int = 3600) -> str:
        """
        获取文件的预签名URL（临时访问链接）
        
        :param object_path: 对象路径
        :param expires: 过期时间（秒），默认1小时
        :return: 预签名URL
        """
        try:
            from datetime import timedelta
            url = self.client.presigned_get_object(
                self.bucket,
                object_path,
                expires=timedelta(seconds=expires)
            )
            return url
        except S3Error as e:
            logger.error(f"获取文件预签名URL失败: {e}")
            return ""

