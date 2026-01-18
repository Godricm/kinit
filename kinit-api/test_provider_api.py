#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Provider API 测试脚本

使用方法：
1. 进入 kinit-api 目录: cd kinit-api
2. 确保服务已启动: python main.py run
3. 编辑此脚本，设置 LOGIN_TELEPHONE 和 LOGIN_PASSWORD
4. 运行此脚本: python test_provider_api.py
"""

import requests
import json
from typing import Dict, Any


BASE_URL = "http://localhost:8000"
# 登录凭据
LOGIN_TELEPHONE = "15020221010"  # 请替换为实际的手机号
LOGIN_PASSWORD = "kinit2022"      # 请替换为实际的密码
AUTH_TOKEN = None  # 会自动获取


def get_token() -> str:
    """获取认证 token"""
    global AUTH_TOKEN
    
    if AUTH_TOKEN:
        return AUTH_TOKEN
    
    print("\n=== 获取认证 Token ===")
    url = f"{BASE_URL}/auth/login"
    
    data = {
        "telephone": LOGIN_TELEPHONE,
        "password": LOGIN_PASSWORD,
        "platform": "0",
        "method": "0"
    }
    
    try:
        response = requests.post(url, json=data)
        result = response.json()
        
        if result.get("code") == 200:
            AUTH_TOKEN = result["data"]["access_token"]
            print(f"✅ Token 获取成功")
            return AUTH_TOKEN
        else:
            print(f"❌ Token 获取失败: {result.get('msg')}")
            return None
    except Exception as e:
        print(f"❌ 获取 Token 出错: {str(e)}")
        return None


def get_headers() -> Dict[str, str]:
    """获取请求头"""
    token = get_token()
    if not token:
        raise Exception("无法获取认证 Token，请检查登录凭据")
    
    return {
        "Authorization": f"Bearer {token}",
        "Content-Type": "application/json"
    }


def test_create_provider():
    """测试创建提供商"""
    print("\n=== 测试创建提供商 ===")
    url = f"{BASE_URL}/llm/providers"
    
    data = {
        "name": "Test OpenAI",
        "type": "openai",
        "description": "测试用的 OpenAI 提供商",
        "config": {
            "api_key": "sk-test123456789",
            "base_url": "https://api.openai.com/v1"
        }
    }
    
    response = requests.post(url, json=data, headers=get_headers())
    print(f"Status Code: {response.status_code}")
    print(f"Response: {json.dumps(response.json(), indent=2, ensure_ascii=False)}")
    
    if response.status_code == 200:
        provider_id = response.json().get("data", {}).get("id")
        print(f"✅ 创建成功，提供商 ID: {provider_id}")
        return provider_id
    else:
        print("❌ 创建失败")
        return None


def test_get_providers():
    """测试获取提供商列表"""
    print("\n=== 测试获取提供商列表 ===")
    url = f"{BASE_URL}/llm/providers"
    
    params = {
        "page": 1,
        "limit": 10
    }
    
    response = requests.get(url, params=params, headers=get_headers())
    print(f"Status Code: {response.status_code}")
    print(f"Response: {json.dumps(response.json(), indent=2, ensure_ascii=False)}")
    
    if response.status_code == 200:
        print("✅ 获取列表成功")
        return response.json().get("data", [])
    else:
        print("❌ 获取列表失败")
        return []


def test_get_provider(provider_id: int):
    """测试获取提供商详情"""
    print(f"\n=== 测试获取提供商详情 (ID: {provider_id}) ===")
    url = f"{BASE_URL}/llm/providers/{provider_id}"
    
    response = requests.get(url, headers=get_headers())
    print(f"Status Code: {response.status_code}")
    
    # 不打印完整的响应，因为包含敏感信息
    result = response.json()
    if response.status_code == 200:
        data = result.get("data", {})
        print(f"✅ 获取详情成功")
        print(f"  名称: {data.get('name')}")
        print(f"  类型: {data.get('type')}")
        print(f"  有效: {data.get('is_valid')}")
        print(f"  配置: {'已配置' if data.get('config') else '未配置'}")
        return data
    else:
        print(f"❌ 获取详情失败: {result}")
        return None


def test_update_provider(provider_id: int):
    """测试更新提供商"""
    print(f"\n=== 测试更新提供商 (ID: {provider_id}) ===")
    url = f"{BASE_URL}/llm/providers/{provider_id}"
    
    data = {
        "description": "更新后的描述",
        "is_valid": False
    }
    
    response = requests.put(url, json=data, headers=get_headers())
    print(f"Status Code: {response.status_code}")
    print(f"Response: {json.dumps(response.json(), indent=2, ensure_ascii=False)}")
    
    if response.status_code == 200:
        print("✅ 更新成功")
    else:
        print("❌ 更新失败")


def test_test_provider_config():
    """测试提供商配置（不保存）"""
    print("\n=== 测试提供商配置（不保存） ===")
    url = f"{BASE_URL}/llm/providers/test"
    
    data = {
        "provider_type": "openai",
        "config": {
            "api_key": "sk-test123456789",
            "base_url": "https://api.openai.com/v1"
        }
    }
    
    response = requests.post(url, json=data, headers=get_headers())
    print(f"Status Code: {response.status_code}")
    result = response.json()
    
    # 注意：实际的 API Key 可能测试失败，这是正常的
    print(f"Response: {json.dumps(result, indent=2, ensure_ascii=False)}")
    
    if response.status_code == 200:
        success = result.get("data", {}).get("success", False)
        if success:
            print("✅ 配置测试成功")
        else:
            print("⚠️  配置测试失败（可能是无效的 API Key）")
    else:
        print("❌ 请求失败")


def test_test_provider_connection(provider_id: int):
    """测试提供商连接"""
    print(f"\n=== 测试提供商连接 (ID: {provider_id}) ===")
    url = f"{BASE_URL}/llm/providers/{provider_id}/test"
    
    response = requests.post(url, headers=get_headers())
    print(f"Status Code: {response.status_code}")
    result = response.json()
    print(f"Response: {json.dumps(result, indent=2, ensure_ascii=False)}")
    
    if response.status_code == 200:
        success = result.get("data", {}).get("success", False)
        if success:
            print("✅ 连接测试成功")
        else:
            print("⚠️  连接测试失败（可能是无效的配置）")
    else:
        print("❌ 请求失败")


def test_delete_provider(provider_id: int):
    """测试删除提供商"""
    print(f"\n=== 测试删除提供商 (ID: {provider_id}) ===")
    url = f"{BASE_URL}/llm/providers"
    
    data = {
        "ids": [provider_id]
    }
    
    response = requests.delete(url, json=data, headers=get_headers())
    print(f"Status Code: {response.status_code}")
    print(f"Response: {json.dumps(response.json(), indent=2, ensure_ascii=False)}")
    
    if response.status_code == 200:
        print("✅ 删除成功")
    else:
        print("❌ 删除失败")


def main():
    """主测试函数"""
    print("=" * 60)
    print("Provider API 测试")
    print("=" * 60)
    print(f"\n⚠️  注意: 请先更新 AUTH_TOKEN 变量为有效的认证 token")
    print(f"BASE_URL: {BASE_URL}")
    
    if LOGIN_TELEPHONE == "你的手机号" or LOGIN_PASSWORD == "你的密码":
        print("\n❌ 错误: 请先设置登录凭据")
        print("   请更新脚本中的 LOGIN_TELEPHONE 和 LOGIN_PASSWORD 变量")
        return
    
    try:
        # 1. 获取列表
        providers = test_get_providers()
        
        # 2. 创建提供商
        provider_id = test_create_provider()
        
        if provider_id:
            # 3. 获取详情
            test_get_provider(provider_id)
            
            # 4. 更新提供商
            test_update_provider(provider_id)
            
            # 5. 测试配置（不保存）
            test_test_provider_config()
            
            # 6. 测试连接（可选，可能需要有效的 API Key）
            # test_test_provider_connection(provider_id)
            
            # 7. 删除提供商（可选）
            # test_delete_provider(provider_id)
        
        print("\n" + "=" * 60)
        print("测试完成")
        print("=" * 60)
    
    except requests.exceptions.ConnectionError:
        print("\n❌ 连接错误: 无法连接到服务器")
        print(f"   请确保服务已启动: {BASE_URL}")
    except Exception as e:
        print(f"\n❌ 测试出错: {str(e)}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    main()






