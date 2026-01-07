# MinIO文件存储配置指南

## 一、概述

MinIO是一个高性能的对象存储服务，兼容Amazon S3 API。本指南介绍如何在Kinit项目中集成MinIO作为文件存储后端，与现有的本地存储和阿里云OSS并列。

## 二、MinIO简介

### 2.1 特性

- **S3兼容**: 完全兼容Amazon S3 API
- **高性能**: 支持高并发读写
- **易于部署**: 单机或集群部署都很简单
- **开源**: Apache 2.0许可证
- **多存储后端**: 支持本地磁盘、网络存储等

### 2.2 适用场景

- 需要自托管对象存储的场景
- 本地或内网环境部署
- 需要S3兼容API的现有应用迁移
- 开发测试环境

---

## 三、安装部署

### 3.1 Docker部署（推荐）

#### 3.1.1 docker-compose配置

在 `docker-compose.yml` 中添加MinIO服务：

```yaml
services:
  minio:
    image: minio/minio:latest
    container_name: kinit-minio
    ports:
      - "9000:9000"  # API端口
      - "9001:9001"  # 控制台端口
    environment:
      MINIO_ROOT_USER: minioadmin
      MINIO_ROOT_PASSWORD: minioadmin
    command: server /data --console-address ":9001"
    volumes:
      - minio_data:/data
    networks:
      - kinit-network
    healthcheck:
      test: ["CMD", "curl", "-f", "http://localhost:9000/minio/health/live"]
      interval: 30s
      timeout: 20s
      retries: 3

volumes:
  minio_data:
    driver: local

networks:
  kinit-network:
    driver: bridge
```

#### 3.1.2 启动MinIO

```bash
docker-compose up -d minio
```

#### 3.1.3 访问控制台

打开浏览器访问：`http://localhost:9001`

- 用户名：`minioadmin`
- 密码：`minioadmin`

### 3.2 二进制安装

```bash
# 下载MinIO
wget https://dl.min.io/server/minio/release/linux-amd64/minio
chmod +x minio

# 启动MinIO
./minio server /data --console-address ":9001"
```

### 3.3 创建Bucket

在MinIO控制台或使用命令行创建bucket：

```bash
# 使用mc客户端（MinIO Client）
mc alias set myminio http://localhost:9000 minioadmin minioadmin
mc mb myminio/kinit-files
mc policy set public myminio/kinit-files
```

---

## 四、代码实现

### 4.1 安装依赖

```bash
pip install minio>=7.2.0
```

### 4.2 创建MinIO存储类

创建文件 `kinit-api/utils/file/minio_storage.py`：

```python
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
    base_url: str = None    # 文件访问的基础URL，如：http://localhost:9000/kinit-files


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
```

### 4.3 配置文件

在 `kinit-api/application/config/development.py` 中添加：

```python
"""
MinIO对象存储配置
MinIO是一个高性能的对象存储服务，兼容Amazon S3 API
"""
MINIO_CONFIG = {
    "endpoint": "localhost:9000",
    "access_key": "minioadmin",
    "secret_key": "minioadmin",
    "bucket": "kinit-files",
    "secure": False,  # 开发环境使用HTTP
    "base_url": "http://localhost:9000/kinit-files"
}

# 文件存储类型选择：local/oss/minio
STORAGE_TYPE = "minio"  # 或 "local" 或 "oss"
```

在 `kinit-api/application/config/production.py` 中添加：

```python
"""
MinIO对象存储配置（生产环境）
"""
MINIO_CONFIG = {
    "endpoint": os.getenv("MINIO_ENDPOINT", "minio.example.com:9000"),
    "access_key": os.getenv("MINIO_ACCESS_KEY", ""),
    "secret_key": os.getenv("MINIO_SECRET_KEY", ""),
    "bucket": os.getenv("MINIO_BUCKET", "kinit-files"),
    "secure": os.getenv("MINIO_SECURE", "true").lower() == "true",  # 生产环境使用HTTPS
    "base_url": os.getenv("MINIO_BASE_URL", "https://minio.example.com/kinit-files")
}

STORAGE_TYPE = os.getenv("STORAGE_TYPE", "minio")
```

在 `kinit-api/application/settings.py` 中添加：

```python
from application.config.development import MINIO_CONFIG, STORAGE_TYPE

# 导出配置
__all__ = [..., "MINIO_CONFIG", "STORAGE_TYPE"]
```

### 4.4 添加上传接口

在 `kinit-api/apps/vadmin/system/views.py` 中添加：

```python
from utils.file.minio_storage import MinIOStorage, MinIOConf
from application.settings import MINIO_CONFIG

@app.post("/upload/image/to/minio", summary="上传图片到MinIO")
async def upload_image_to_minio(file: UploadFile, path: str = Form(...)):
    """
    上传图片到MinIO对象存储
    
    :param file: 图片文件
    :param path: 存储路径前缀，如：images/avatars
    :return: 文件URL
    """
    result = await MinIOStorage(MinIOConf(**MINIO_CONFIG)).upload_image(path, file)
    return SuccessResponse(result)


@app.post("/upload/video/to/minio", summary="上传视频到MinIO")
async def upload_video_to_minio(file: UploadFile, path: str = Form(...)):
    """上传视频到MinIO"""
    result = await MinIOStorage(MinIOConf(**MINIO_CONFIG)).upload_video(path, file)
    return SuccessResponse(result)


@app.post("/upload/file/to/minio", summary="上传文件到MinIO")
async def upload_file_to_minio(file: UploadFile, path: str = Form(...)):
    """上传文件到MinIO"""
    result = await MinIOStorage(MinIOConf(**MINIO_CONFIG)).upload_file(path, file)
    return SuccessResponse(result)
```

### 4.5 统一文件上传接口（可选）

创建一个统一的文件上传接口，根据配置自动选择存储后端：

```python
from application.settings import STORAGE_TYPE, MINIO_CONFIG, ALIYUN_OSS
from utils.file.minio_storage import MinIOStorage, MinIOConf
from utils.file.aliyun_oss import AliyunOSS, BucketConf
from utils.file.file_manage import FileManage

@app.post("/upload/file", summary="上传文件（自动选择存储后端）")
async def upload_file(
    file: UploadFile,
    path: str = Form(...),
    storage_type: str = Form(None)  # 可选，覆盖默认配置
):
    """
    统一文件上传接口，根据配置自动选择存储后端
    
    :param file: 文件
    :param path: 存储路径
    :param storage_type: 存储类型（local/oss/minio），可选
    :return: 文件URL
    """
    storage = storage_type or STORAGE_TYPE
    
    if storage == "minio":
        minio_storage = MinIOStorage(MinIOConf(**MINIO_CONFIG))
        file_url = await minio_storage.upload_file(path, file)
    elif storage == "oss":
        oss_storage = AliyunOSS(BucketConf(**ALIYUN_OSS))
        file_url = await oss_storage.upload_file(path, file)
    else:
        # 本地存储
        file_manage = FileManage(file, path)
        result = await file_manage.async_save_local()
        file_url = result["remote_path"]
    
    return SuccessResponse({
        "url": file_url,
        "storage_type": storage
    })
```

---

## 五、使用示例

### 5.1 在知识库文档上传中使用

```python
# apps/rag/views.py
from utils.file.minio_storage import MinIOStorage, MinIOConf
from application.settings import MINIO_CONFIG, STORAGE_TYPE

@app.post("/datasets/{dataset_id}/documents")
async def upload_document(
    dataset_id: str,
    file: UploadFile,
    auth: Auth = Depends(AllUserAuth())
):
    """上传文档到知识库"""
    
    # 根据配置选择存储后端
    if STORAGE_TYPE == "minio":
        storage = MinIOStorage(MinIOConf(**MINIO_CONFIG))
        file_url = await storage.upload_file("datasets", file)
    elif STORAGE_TYPE == "oss":
        storage = AliyunOSS(BucketConf(**ALIYUN_OSS))
        file_url = await storage.upload_file("datasets", file)
    else:
        # 本地存储
        manage = FileManage(file, "datasets")
        result = await manage.async_save_local()
        file_url = result["remote_path"]
    
    # 保存文档记录到数据库
    document = await DatasetDocumentDal(auth.db).create_data(
        schemas.DatasetDocumentCreate(
            dataset_id=dataset_id,
            name=file.filename,
            file_name=file.filename,
            file_type=file.content_type,
            file_size=file.size,
            file_url=file_url,
            storage_type=STORAGE_TYPE
        )
    )
    
    # 异步处理文档（提取文本、分段、向量化）
    # ... 使用Celery任务处理
    
    return SuccessResponse(document)
```

---

## 六、配置说明

### 6.1 环境变量

生产环境建议使用环境变量配置：

```bash
# .env
MINIO_ENDPOINT=minio.example.com:9000
MINIO_ACCESS_KEY=your_access_key
MINIO_SECRET_KEY=your_secret_key
MINIO_BUCKET=kinit-files
MINIO_SECURE=true
MINIO_BASE_URL=https://minio.example.com/kinit-files
STORAGE_TYPE=minio
```

### 6.2 Bucket权限配置

**公开访问**（适合开发环境）：
```bash
mc policy set public myminio/kinit-files
```

**私有访问**（生产环境推荐）：
```bash
mc policy set download myminio/kinit-files  # 仅下载
# 或使用预签名URL进行临时访问
```

---

## 七、性能优化

### 7.1 大文件上传

对于大文件（>100MB），建议使用分片上传：

```python
# MinIO支持分片上传，但当前实现使用简单上传
# 如需要，可以后续优化为分片上传
```

### 7.2 连接池

MinIO客户端支持连接池，可以在初始化时配置：

```python
from minio import Minio

client = Minio(
    endpoint,
    access_key=access_key,
    secret_key=secret_key,
    secure=secure,
    http_client=Minio.create_http_client()  # 可以配置连接池
)
```

### 7.3 CDN加速

生产环境可以将MinIO与CDN结合，通过CDN加速文件访问。

---

## 八、监控和维护

### 8.1 MinIO监控

MinIO提供Prometheus监控指标：

```yaml
# docker-compose.yml
minio:
  environment:
    MINIO_PROMETHEUS_AUTH_TYPE: "public"
```

访问监控指标：`http://localhost:9000/minio/v2/metrics/cluster`

### 8.2 日志查看

```bash
# Docker日志
docker logs kinit-minio

# 日志文件位置（二进制安装）
/data/.minio/logs/
```

### 8.3 备份策略

MinIO支持：
- **副本备份**: 多节点部署自动副本
- **快照备份**: 定期快照
- **数据迁移**: 使用`mc mirror`命令

---

## 九、常见问题

### 9.1 连接失败

**问题**: 无法连接到MinIO服务器

**解决**:
1. 检查MinIO服务是否启动
2. 检查endpoint配置是否正确
3. 检查网络连接和防火墙设置

### 9.2 权限错误

**问题**: Access Denied

**解决**:
1. 检查access_key和secret_key是否正确
2. 检查bucket是否存在
3. 检查bucket权限配置

### 9.3 文件URL访问失败

**问题**: 文件URL无法访问

**解决**:
1. 检查base_url配置是否正确
2. 检查bucket权限是否为public
3. 生产环境考虑使用预签名URL

---

## 十、参考资源

- [MinIO官方文档](https://min.io/docs)
- [MinIO Python SDK文档](https://min.io/docs/minio/linux/developers/python/API.html)
- [MinIO Docker部署指南](https://min.io/docs/minio/container/index.html)
- [MinIO Client (mc) 使用指南](https://min.io/docs/minio/linux/reference/minio-mc.html)

---

## 十一、总结

MinIO作为文件存储后端，提供了与阿里云OSS和本地存储统一的接口。通过配置`STORAGE_TYPE`，可以灵活切换存储后端，满足不同环境的需求。

**优势**：
- 自托管，成本可控
- S3兼容，易于迁移
- 高性能，支持高并发
- 易于部署和维护

**适用场景**：
- 开发测试环境
- 私有化部署
- 需要S3兼容API的场景

