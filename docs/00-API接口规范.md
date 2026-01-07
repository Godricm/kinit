# API接口规范

## 一、API设计原则

### 1.1 RESTful设计

- 使用标准HTTP方法（GET、POST、PUT、DELETE）
- 资源导向的URL设计
- 统一的响应格式
- 合理的HTTP状态码

### 1.2 版本控制

- API版本通过URL路径体现：`/api/v1/`, `/api/v2/`
- 向后兼容，新版本保持旧版本接口可用

### 1.3 认证方式

- **Console API**: JWT Token（Header: `Authorization: Bearer {token}`）
- **Service API**: API Key（Header: `Authorization: Bearer {api_key}`）
- **Public API**: 可选Token或匿名访问

---

## 二、URL设计规范

### 2.1 基础路径

```
/api/v1/          # 服务API（对外提供）
/console/api/     # 管理API（后台管理）
/public/api/      # 公开API（无需认证）
```

### 2.2 资源路径

```
# 资源列表
GET    /api/v1/apps                    # 获取应用列表
POST   /api/v1/apps                    # 创建应用

# 单个资源
GET    /api/v1/apps/{app_id}           # 获取应用详情
PUT    /api/v1/apps/{app_id}           # 更新应用
DELETE /api/v1/apps/{app_id}           # 删除应用

# 子资源
GET    /api/v1/apps/{app_id}/conversations    # 获取应用的对话列表
POST   /api/v1/apps/{app_id}/conversations    # 创建对话

# 操作资源
POST   /api/v1/conversations/{id}/messages     # 发送消息
POST   /api/v1/workflows/{id}/run              # 运行工作流
```

### 2.3 查询参数

```
# 分页
?page=1&limit=20

# 排序
?order_by=created_at&order=desc

# 筛选
?status=published&mode=chat

# 搜索
?keyword=test&search_fields=name,description
```

---

## 三、请求规范

### 3.1 请求头

```http
Content-Type: application/json
Authorization: Bearer {token}
X-Request-ID: {uuid}  # 请求追踪ID（可选）
```

### 3.2 请求体

**创建资源**：
```json
POST /api/v1/apps
{
  "name": "我的应用",
  "mode": "chat",
  "description": "应用描述",
  "config": {
    "model": {
      "provider": "openai",
      "model": "gpt-4"
    }
  }
}
```

**更新资源**：
```json
PUT /api/v1/apps/{app_id}
{
  "name": "更新后的名称",
  "config": {...}
}
```

**批量操作**：
```json
DELETE /api/v1/apps
{
  "ids": ["id1", "id2", "id3"]
}
```

---

## 四、响应规范

### 4.1 成功响应

**单个资源**：
```json
{
  "code": 2000,
  "message": "success",
  "data": {
    "id": "uuid",
    "name": "应用名称",
    ...
  }
}
```

**列表资源**：
```json
{
  "code": 2000,
  "message": "success",
  "data": [
    {...},
    {...}
  ],
  "count": 100  // 总数量（分页时）
}
```

**分页响应**：
```json
{
  "code": 2000,
  "message": "success",
  "data": {
    "items": [...],
    "page": 1,
    "limit": 20,
    "total": 100,
    "pages": 5
  }
}
```

### 4.2 错误响应

**客户端错误（4xx）**：
```json
{
  "code": 4000,
  "message": "参数验证失败",
  "data": {
    "field": "name",
    "error": "名称不能为空"
  }
}
```

**服务端错误（5xx）**：
```json
{
  "code": 5000,
  "message": "服务器内部错误",
  "data": null
}
```

### 4.3 错误码定义

| 错误码 | HTTP状态码 | 说明 |
|--------|-----------|------|
| 2000 | 200 | 成功 |
| 4000 | 400 | 参数错误 |
| 4001 | 401 | 未认证 |
| 4003 | 403 | 无权限 |
| 4004 | 404 | 资源不存在 |
| 4009 | 409 | 资源冲突 |
| 5000 | 500 | 服务器错误 |

---

## 五、SSE流式响应

### 5.1 请求格式

```http
POST /api/v1/chat/messages
Content-Type: application/json
Accept: text/event-stream

{
  "conversation_id": "uuid",
  "query": "用户问题",
  "inputs": {},
  "response_mode": "streaming"
}
```

### 5.2 响应格式

```
event: message
data: {"event": "message", "data": "这是", "message_id": "uuid", "conversation_id": "uuid"}

event: message
data: {"event": "message", "data": "一段", "message_id": "uuid"}

event: message
data: {"event": "message", "data": "流式", "message_id": "uuid"}

event: message_end
data: {"event": "message_end", "message_id": "uuid", "metadata": {}}

event: error
data: {"event": "error", "message": "错误信息", "code": "error_code"}
```

### 5.3 事件类型

- `message`: 文本块
- `message_end`: 消息结束
- `message_replace`: 替换整个消息
- `node_started`: 节点开始执行（工作流）
- `node_finished`: 节点执行完成
- `workflow_started`: 工作流开始
- `workflow_finished`: 工作流完成
- `error`: 错误事件

---

## 六、核心API接口列表

### 6.1 模型提供商API

```http
GET    /console/api/providers              # 获取提供商列表
POST   /console/api/providers              # 创建提供商
GET    /console/api/providers/{id}         # 获取提供商详情
PUT    /console/api/providers/{id}         # 更新提供商
DELETE /console/api/providers/{id}         # 删除提供商
GET    /console/api/providers/{id}/models  # 获取模型列表
POST   /console/api/providers/{id}/test    # 测试连接
```

### 6.2 应用管理API

```http
GET    /console/api/apps                   # 获取应用列表
POST   /console/api/apps                   # 创建应用
GET    /console/api/apps/{id}              # 获取应用详情
PUT    /console/api/apps/{id}              # 更新应用
DELETE /console/api/apps/{id}              # 删除应用
POST   /console/api/apps/{id}/publish      # 发布应用
POST   /console/api/apps/{id}/unpublish    # 下架应用
POST   /console/api/apps/{id}/duplicate    # 复制应用
```

### 6.3 Prompt管理API

```http
GET    /console/api/apps/{app_id}/prompts           # 获取Prompt列表
POST   /console/api/apps/{app_id}/prompts           # 创建Prompt
GET    /console/api/apps/{app_id}/prompts/{id}      # 获取Prompt详情
PUT    /console/api/apps/{app_id}/prompts/{id}      # 更新Prompt
DELETE /console/api/apps/{app_id}/prompts/{id}      # 删除Prompt
POST   /console/api/apps/{app_id}/prompts/{id}/test # 测试Prompt
```

### 6.4 对话API

```http
GET    /api/v1/conversations                    # 获取对话列表
POST   /api/v1/conversations                    # 创建对话
GET    /api/v1/conversations/{id}               # 获取对话详情
PUT    /api/v1/conversations/{id}               # 更新对话
DELETE /api/v1/conversations/{id}               # 删除对话
POST   /api/v1/conversations/{id}/messages      # 发送消息（SSE）
GET    /api/v1/conversations/{id}/messages      # 获取消息列表
POST   /api/v1/conversations/{id}/read          # 标记已读
```

### 6.5 知识库API

```http
GET    /console/api/datasets                        # 获取知识库列表
POST   /console/api/datasets                        # 创建知识库
GET    /console/api/datasets/{id}                   # 获取知识库详情
PUT    /console/api/datasets/{id}                   # 更新知识库
DELETE /console/api/datasets/{id}                   # 删除知识库
GET    /console/api/datasets/{id}/documents         # 获取文档列表
POST   /console/api/datasets/{id}/documents         # 上传文档
DELETE /console/api/datasets/{id}/documents/{doc_id} # 删除文档
POST   /console/api/datasets/{id}/documents/batch   # 批量上传
POST   /console/api/datasets/{id}/index             # 触发索引
GET    /console/api/datasets/{id}/index/status      # 获取索引状态
```

### 6.6 工作流API

```http
GET    /console/api/workflows                   # 获取工作流列表
POST   /console/api/workflows                   # 创建工作流
GET    /console/api/workflows/{id}              # 获取工作流详情
PUT    /console/api/workflows/{id}              # 更新工作流
DELETE /console/api/workflows/{id}              # 删除工作流
POST   /api/v1/workflows/{id}/run               # 运行工作流（SSE）
GET    /console/api/workflows/{id}/runs         # 获取执行记录
GET    /console/api/workflows/{id}/runs/{run_id} # 获取执行详情
POST   /console/api/workflows/{id}/runs/{run_id}/stop # 停止执行
```

### 6.7 工具API

```http
GET    /console/api/tools                    # 获取工具列表
POST   /console/api/tools                    # 创建自定义工具
GET    /console/api/tools/{id}               # 获取工具详情
PUT    /console/api/tools/{id}               # 更新工具
DELETE /console/api/tools/{id}               # 删除工具
POST   /console/api/tools/{id}/test          # 测试工具
GET    /console/api/apps/{app_id}/tools      # 获取应用的工具列表
POST   /console/api/apps/{app_id}/tools      # 为应用添加工具
DELETE /console/api/apps/{app_id}/tools/{tool_id} # 移除工具
```

---

## 七、文件上传API

### 7.1 文件上传接口

```http
# 上传到MinIO
POST /console/api/upload/file/to/minio
Content-Type: multipart/form-data

file: (binary)
path: "datasets"  # 存储路径前缀

# 响应
{
  "code": 2000,
  "message": "success",
  "data": "http://localhost:9000/kinit-files/datasets/20241201/xxx.pdf"
}
```

### 7.2 支持的存储后端

- `/upload/file/to/local` - 本地存储
- `/upload/file/to/oss` - 阿里云OSS
- `/upload/file/to/minio` - MinIO存储

---

## 八、查询参数规范

### 8.1 分页参数

```typescript
interface PaginationParams {
  page?: number;      // 页码，从1开始，默认1
  limit?: number;     // 每页数量，默认20，最大100
}
```

### 8.2 排序参数

```typescript
interface SortParams {
  order_by?: string;  // 排序字段
  order?: 'asc' | 'desc';  // 排序方向，默认desc
}
```

### 8.3 筛选参数

```typescript
interface FilterParams {
  status?: string;           // 状态筛选
  mode?: string;            // 模式筛选
  keyword?: string;         // 关键词搜索
  created_by?: string;      // 创建人筛选
  date_range?: {            // 日期范围
    start: string;          // ISO日期字符串
    end: string;
  };
}
```

---

## 九、API文档

### 9.1 自动生成文档

使用FastAPI自动生成的交互式API文档：
- Swagger UI: `/docs`
- ReDoc: `/redoc`

### 9.2 文档要求

- 每个接口必须有summary和description
- 请求参数使用Pydantic模型定义
- 响应模型明确定义
- 提供请求示例

---

## 十、限流策略

### 10.1 接口限流

- **普通接口**: 100次/分钟/用户
- **文件上传**: 10次/分钟/用户
- **SSE接口**: 5个并发连接/用户

### 10.2 限流实现

使用Redis实现令牌桶算法或滑动窗口算法。

---

## 十一、错误处理

### 11.1 异常分类

- **参数验证错误**: 400 Bad Request
- **认证错误**: 401 Unauthorized
- **权限错误**: 403 Forbidden
- **资源不存在**: 404 Not Found
- **资源冲突**: 409 Conflict
- **服务器错误**: 500 Internal Server Error

### 11.2 错误响应格式

```json
{
  "code": 4000,
  "message": "错误描述",
  "data": {
    "field": "字段名",
    "error": "具体错误信息"
  },
  "trace_id": "追踪ID"  // 生产环境返回，用于问题排查
}
```

---

## 十二、API测试

### 12.1 测试工具

- Postman Collection
- curl命令示例
- Python requests示例

### 12.2 测试环境

- 开发环境：`http://localhost:9000`
- 测试环境：`http://test.example.com`
- 生产环境：`https://api.example.com`

