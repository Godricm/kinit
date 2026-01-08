#!/bin/bash
# Provider API 测试脚本（使用 curl）
# 使用方法：在 kinit-api 目录下运行 ./test_provider_api.sh

BASE_URL="http://localhost:9000"
# 需要替换为实际的认证 token
# 或者先运行登录接口获取 token
AUTH_TOKEN="your_token_here"

# 颜色输出
GREEN='\033[0;32m'
RED='\033[0;31m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

echo "============================================================"
echo "Provider API 测试 (使用 curl)"
echo "============================================================"

if [ "$AUTH_TOKEN" == "your_token_here" ]; then
    echo -e "${RED}错误: 请先设置有效的 AUTH_TOKEN${NC}"
    exit 1
fi

# 测试 1: 获取提供商列表
echo -e "\n${YELLOW}=== 测试 1: 获取提供商列表 ===${NC}"
curl -X GET "${BASE_URL}/llm/providers?page=1&limit=10" \
  -H "Authorization: Bearer ${AUTH_TOKEN}" \
  -H "Content-Type: application/json" \
  -w "\nHTTP Status: %{http_code}\n" \
  -s | jq '.'

# 测试 2: 创建提供商
echo -e "\n${YELLOW}=== 测试 2: 创建提供商 ===${NC}"
PROVIDER_RESPONSE=$(curl -X POST "${BASE_URL}/llm/providers" \
  -H "Authorization: Bearer ${AUTH_TOKEN}" \
  -H "Content-Type: application/json" \
  -d '{
    "name": "Test OpenAI",
    "type": "openai",
    "description": "测试用的 OpenAI 提供商",
    "config": {
      "api_key": "sk-test123456789",
      "base_url": "https://api.openai.com/v1"
    }
  }' \
  -w "\nHTTP Status: %{http_code}\n" \
  -s)

echo "$PROVIDER_RESPONSE" | jq '.'
PROVIDER_ID=$(echo "$PROVIDER_RESPONSE" | jq -r '.data.id // empty')

if [ -z "$PROVIDER_ID" ] || [ "$PROVIDER_ID" == "null" ]; then
    echo -e "${RED}❌ 创建失败，无法获取提供商 ID${NC}"
    exit 1
else
    echo -e "${GREEN}✅ 创建成功，提供商 ID: $PROVIDER_ID${NC}"
fi

# 测试 3: 获取提供商详情
echo -e "\n${YELLOW}=== 测试 3: 获取提供商详情 (ID: $PROVIDER_ID) ===${NC}"
curl -X GET "${BASE_URL}/llm/providers/${PROVIDER_ID}" \
  -H "Authorization: Bearer ${AUTH_TOKEN}" \
  -H "Content-Type: application/json" \
  -w "\nHTTP Status: %{http_code}\n" \
  -s | jq '.'

# 测试 4: 更新提供商
echo -e "\n${YELLOW}=== 测试 4: 更新提供商 (ID: $PROVIDER_ID) ===${NC}"
curl -X PUT "${BASE_URL}/llm/providers/${PROVIDER_ID}" \
  -H "Authorization: Bearer ${AUTH_TOKEN}" \
  -H "Content-Type: application/json" \
  -d '{
    "description": "更新后的描述",
    "is_valid": false
  }' \
  -w "\nHTTP Status: %{http_code}\n" \
  -s | jq '.'

# 测试 5: 测试配置（不保存）
echo -e "\n${YELLOW}=== 测试 5: 测试提供商配置（不保存） ===${NC}"
curl -X POST "${BASE_URL}/llm/providers/test" \
  -H "Authorization: Bearer ${AUTH_TOKEN}" \
  -H "Content-Type: application/json" \
  -d '{
    "provider_type": "openai",
    "config": {
      "api_key": "sk-test123456789",
      "base_url": "https://api.openai.com/v1"
    }
  }' \
  -w "\nHTTP Status: %{http_code}\n" \
  -s | jq '.'

# 测试 6: 测试连接
echo -e "\n${YELLOW}=== 测试 6: 测试提供商连接 (ID: $PROVIDER_ID) ===${NC}"
curl -X POST "${BASE_URL}/llm/providers/${PROVIDER_ID}/test" \
  -H "Authorization: Bearer ${AUTH_TOKEN}" \
  -H "Content-Type: application/json" \
  -w "\nHTTP Status: %{http_code}\n" \
  -s | jq '.'

# 测试 7: 删除提供商（可选）
# echo -e "\n${YELLOW}=== 测试 7: 删除提供商 (ID: $PROVIDER_ID) ===${NC}"
# curl -X DELETE "${BASE_URL}/llm/providers" \
#   -H "Authorization: Bearer ${AUTH_TOKEN}" \
#   -H "Content-Type: application/json" \
#   -d "{\"ids\": [$PROVIDER_ID]}" \
#   -w "\nHTTP Status: %{http_code}\n" \
#   -s | jq '.'

echo -e "\n============================================================"
echo -e "${GREEN}测试完成${NC}"
echo "============================================================"






