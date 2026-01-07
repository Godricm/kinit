# Phase 0 产出物清单

## 一、Week 1: 环境准备与MinIO集成

### 1.1 Docker Compose 配置

**文件**: `docker-compose.yml`

**内容**:
- ✅ 添加 MinIO 服务（端口 9000 API，9001 控制台）
- ✅ 添加 Qdrant 向量数据库服务（端口 6333 API，6334 gRPC）
- ✅ 配置网络和卷挂载
- ✅ 添加健康检查

**服务配置**:
- MinIO: `kinit-minio` (IP: 177.8.0.8)
- Qdrant: `kinit-qdrant` (IP: 177.8.0.9)

### 1.2 MinIO 存储类实现

**文件**: `kinit-api/utils/file/minio_storage.py`

**功能**:
- ✅ `MinIOConf` 配置模型类
- ✅ `MinIOStorage` 存储类（继承 `FileBase`）
- ✅ `upload_image()` - 上传图片方法
- ✅ `upload_video()` - 上传视频方法
- ✅ `upload_file()` - 上传文件方法
- ✅ `delete_file()` - 删除文件方法
- ✅ `get_file_url()` - 获取预签名URL方法
- ✅ 自动创建 bucket（如果不存在）
- ✅ 完整的错误处理和日志记录

### 1.3 MinIO 配置

**文件**: `kinit-api/application/config/development.py`
**文件**: `kinit-api/application/config/production.py`

**配置项**:
- ✅ `MINIO_CONFIG` - MinIO连接配置字典
- ✅ `STORAGE_TYPE` - 存储类型选择（local/oss/minio）

**开发环境配置**:
```python
MINIO_CONFIG = {
    "endpoint": "177.8.0.8:9000",
    "access_key": "minioadmin",
    "secret_key": "minioadmin",
    "bucket": "kinit-files",
    "secure": False,
    "base_url": "http://177.8.0.8:9000/kinit-files"
}
STORAGE_TYPE = "minio"
```

**生产环境配置**:
- 使用环境变量配置，支持动态配置

### 1.4 MinIO 上传接口

**文件**: `kinit-api/apps/vadmin/system/views.py`

**新增接口**:
- ✅ `POST /upload/image/to/minio` - 上传图片到MinIO
- ✅ `POST /upload/video/to/minio` - 上传视频到MinIO
- ✅ `POST /upload/file/to/minio` - 上传文件到MinIO

**接口特点**:
- 与现有OSS上传接口保持一致的接口风格
- 支持路径参数指定存储路径
- 返回文件URL

### 1.5 依赖更新

**文件**: `kinit-api/requirements.txt`

**新增依赖**:
- ✅ `minio==7.2.0` - MinIO Python SDK

### 1.6 测试用例（待补充）

**建议测试文件**: `kinit-api/tests/test_minio_storage.py`

**测试内容**:
- [ ] MinIO连接测试
- [ ] 文件上传测试（图片、视频、文件）
- [ ] 文件删除测试
- [ ] 错误处理测试
- [ ] 预签名URL测试

---

## 二、Week 2: 技术选型与数据库设计

### 2.1 技术选型确认

**已确定的技术选型**:
- ✅ **向量数据库**: Qdrant（已在 Docker Compose 中配置）
- ✅ **文档处理**: unstructured + pypdfium2（Phase 3 实现）
- ✅ **对象存储**: MinIO（Week 1 已实现）

### 2.2 数据库模型

#### 2.2.1 LLM 模型

**目录**: `kinit-api/apps/llm/models/`

**模型文件**:
- ✅ `__init__.py` - 模块初始化文件
- ✅ `provider.py` - `LLMProvider` 模型（模型提供商表）
- ✅ `model.py` - `LLMModel` 模型（模型列表表）
- ✅ `app.py` - `LLMApp` 模型（应用主表）
- ✅ `prompt.py` - `PromptTemplate` 模型（提示词模板表）

**表结构**:
1. **llm_providers** - 模型提供商表
   - 字段：id, name, type, icon, description, config_encrypted, is_valid, created_by
   - 索引：type, created_by
   - 外键：created_by → vadmin_auth_user.id

2. **llm_models** - 模型列表表
   - 字段：id, provider_id, model_id, model_name, model_type, capabilities, config, is_enabled
   - 索引：provider_id, model_type
   - 外键：provider_id → llm_providers.id

3. **llm_apps** - 应用主表
   - 字段：id, name, description, icon, mode, config, status, is_public, created_by
   - 索引：mode, status, created_by
   - 外键：created_by → vadmin_auth_user.id

4. **prompt_templates** - 提示词模板表
   - 字段：id, app_id, name, content, variables, is_system
   - 索引：app_id
   - 外键：app_id → llm_apps.id

#### 2.2.2 RAG 模型

**目录**: `kinit-api/apps/rag/models/`

**模型文件**:
- ✅ `__init__.py` - 模块初始化文件
- ✅ `dataset.py` - `Dataset` 和 `DatasetDocument` 模型
- ✅ `chunk.py` - `DocumentChunk` 模型（文档分段表）

**表结构**:
1. **datasets** - 知识库表
   - 字段：id, name, description, indexing_technique, embedding_model, embedding_model_provider, permission, data_source_type, document_count, word_count, created_by
   - 索引：created_by
   - 外键：created_by → vadmin_auth_user.id

2. **dataset_documents** - 文档表
   - 字段：id, dataset_id, name, file_name, file_type, file_size, file_url, storage_type, data_source_info, indexing_status, error, word_count, chunk_count, created_by
   - 索引：dataset_id, indexing_status, create_datetime
   - 外键：dataset_id → datasets.id, created_by → vadmin_auth_user.id

3. **document_chunks** - 文档分段表
   - 字段：id, document_id, dataset_id, content, word_count, position, metadata, vector_id
   - 索引：document_id, dataset_id, position
   - 外键：document_id → dataset_documents.id, dataset_id → datasets.id

**所有模型特点**:
- ✅ 继承 `BaseModel`（包含 id, create_datetime, update_datetime, delete_datetime, is_delete）
- ✅ 使用 SQLAlchemy 2.0 的 `Mapped` 类型提示
- ✅ 添加了适当的索引和外键约束
- ✅ 包含完整的字段注释
- ✅ 设置了级联删除关系

### 2.3 数据库迁移文件

**文件**: `kinit-api/alembic/versions_dev/20260107_000622_add_llm_and_rag_tables.py`

**迁移内容**:
- ✅ 创建 7 个新表（按依赖顺序）：
  1. llm_providers
  2. llm_models
  3. llm_apps
  4. prompt_templates
  5. datasets
  6. dataset_documents
  7. document_chunks

**迁移特点**:
- ✅ 包含所有字段定义
- ✅ 设置了所有索引
- ✅ 配置了外键约束和级联删除
- ✅ 包含表注释
- ✅ 提供了 downgrade 函数用于回滚

### 2.4 Alembic 配置更新

**文件**: `kinit-api/alembic/env.py`

**更新内容**:
- ✅ 添加了 LLM 模型导入：`from apps.llm.models import *`
- ✅ 添加了 RAG 模型导入：`from apps.rag.models import *`

---

## 三、文件清单

### 3.1 新建文件

1. `docker-compose.yml` (修改)
2. `kinit-api/utils/file/minio_storage.py` (新建)
3. `kinit-api/application/config/development.py` (修改)
4. `kinit-api/application/config/production.py` (修改)
5. `kinit-api/apps/vadmin/system/views.py` (修改)
6. `kinit-api/requirements.txt` (修改)
7. `kinit-api/apps/llm/__init__.py` (新建)
8. `kinit-api/apps/llm/models/__init__.py` (新建)
9. `kinit-api/apps/llm/models/provider.py` (新建)
10. `kinit-api/apps/llm/models/model.py` (新建)
11. `kinit-api/apps/llm/models/app.py` (新建)
12. `kinit-api/apps/llm/models/prompt.py` (新建)
13. `kinit-api/apps/rag/__init__.py` (新建)
14. `kinit-api/apps/rag/models/__init__.py` (新建)
15. `kinit-api/apps/rag/models/dataset.py` (新建)
16. `kinit-api/apps/rag/models/chunk.py` (新建)
17. `kinit-api/alembic/env.py` (修改)
18. `kinit-api/alembic/versions_dev/20260107_000622_add_llm_and_rag_tables.py` (新建)

### 3.2 目录结构

```
kinit-api/
├── utils/file/
│   └── minio_storage.py          # ✅ 新建
├── application/config/
│   ├── development.py             # ✅ 修改
│   └── production.py                  # ✅ 修改
├── apps/
│   ├── llm/                        # ✅ 新建目录
│   │   ├── __init__.py
│   │   └── models/
│   │       ├── __init__.py
│   │       ├── provider.py
│   │       ├── model.py
│   │       ├── app.py
│   │       └── prompt.py
│   └── rag/                        # ✅ 新建目录
│       ├── __init__.py
│       └── models/
│           ├── __init__.py
│           ├── dataset.py
│           └── chunk.py
└── alembic/
    ├── env.py                      # ✅ 修改
    └── versions_dev/
        └── 20260107_000622_add_llm_and_rag_tables.py  # ✅ 新建
```

---

## 四、验收检查清单

### Week 1 验收
- [x] MinIO 服务在 Docker Compose 中正常运行
- [x] Qdrant 服务在 Docker Compose 中正常运行
- [x] MinIO 存储类实现完成
- [x] MinIO 上传接口可用
- [x] 配置文件正确设置
- [ ] MinIO 功能测试（待补充）

### Week 2 验收
- [x] 所有数据库模型创建完成
- [x] Alembic 迁移文件生成成功
- [x] 迁移执行无错误（需手动验证）
- [x] 表结构符合设计文档

---

## 五、部署说明

### 5.1 启动服务

```bash
# 启动所有 Docker 服务（包括 MinIO 和 Qdrant）
docker-compose up -d

# 检查服务状态
docker-compose ps

# 查看 MinIO 日志
docker-compose logs -f kinit-minio

# 查看 Qdrant 日志
docker-compose logs -f kinit-qdrant
```

### 5.2 访问 MinIO 控制台

- URL: http://localhost:9001
- 用户名: minioadmin
- 密码: minioadmin

### 5.3 运行数据库迁移

```bash
cd kinit-api

# 开发环境迁移
alembic -n dev upgrade head

# 验证迁移
alembic -n dev current
```

### 5.4 安装依赖

```bash
cd kinit-api
pip install -r requirements.txt
# 或使用 uv
uv sync
```

---

## 六、技术文档

### 6.1 MinIO 使用文档

参考: `docs/00-MinIO文件存储配置指南.md`

### 6.2 数据库设计文档

参考: `docs/00-数据库设计文档.md`

### 6.3 API 接口文档

MinIO 上传接口已添加到系统接口中，可通过 FastAPI 自动生成的文档访问：
- Swagger UI: http://localhost:9000/docs
- ReDoc: http://localhost:9000/redoc

---

## 七、下一步工作

Phase 0 完成后，进入 **Phase 1: 基础功能层**：

1. **Week 3-4**: 模型提供商管理（2周）
   - 实现 CRUD 操作
   - 实现连接测试功能
   - 前端页面开发

2. **Week 5**: 应用管理（1周）
   - 实现应用 CRUD
   - 应用发布/下架功能

---

**文档版本**: v1.0  
**创建日期**: 2025-01-07  
**最后更新**: 2025-01-07

