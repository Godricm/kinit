#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Kinit 后端 API 测试脚本
用于测试对话系统 v2.0 的所有功能
"""

import requests
import json
import time
from typing import Optional

# 配置
BASE_URL = "http://localhost:8000"
API_PREFIX = "/api/v1/llm"

# 测试用户令牌（需要先登录获取）
TOKEN = ""

# 请求头
HEADERS = {
    "Content-Type": "application/json",
    "Authorization": f"Bearer {TOKEN}" if TOKEN else ""
}


class Colors:
    """终端颜色"""
    HEADER = '\033[95m'
    OKBLUE = '\033[94m'
    OKCYAN = '\033[96m'
    OKGREEN = '\033[92m'
    WARNING = '\033[93m'
    FAIL = '\033[91m'
    ENDC = '\033[0m'
    BOLD = '\033[1m'


def print_header(text: str):
    """打印标题"""
    print(f"\n{Colors.HEADER}{Colors.BOLD}{'=' * 60}{Colors.ENDC}")
    print(f"{Colors.HEADER}{Colors.BOLD}{text:^60}{Colors.ENDC}")
    print(f"{Colors.HEADER}{Colors.BOLD}{'=' * 60}{Colors.ENDC}\n")


def print_success(text: str):
    """打印成功信息"""
    print(f"{Colors.OKGREEN}✓ {text}{Colors.ENDC}")


def print_error(text: str):
    """打印错误信息"""
    print(f"{Colors.FAIL}✗ {text}{Colors.ENDC}")


def print_info(text: str):
    """打印信息"""
    print(f"{Colors.OKCYAN}ℹ {text}{Colors.ENDC}")


def test_health_check():
    """测试健康检查"""
    print_header("1. 健康检查")
    
    try:
        response = requests.get(f"{BASE_URL}/health", timeout=5)
        if response.status_code == 200:
            print_success("后端服务正常运行")
            return True
        else:
            print_error(f"后端服务异常：{response.status_code}")
            return False
    except Exception as e:
        print_error(f"无法连接到后端服务：{e}")
        print_info("请确保后端服务已启动：cd nuomi-api && uv run --project . python main.py")
        return False


def test_create_conversation(app_id: int = 1) -> Optional[dict]:
    """测试创建对话"""
    print_header("2. 创建对话")
    
    data = {
        "app_id": app_id,
        "title": "测试对话 v2.0",
        "mode": "chat",
        "from_source": "api",
        "model_provider": "openai",
        "model_id": "gpt-3.5-turbo"
    }
    
    try:
        response = requests.post(
            f"{BASE_URL}{API_PREFIX}/conversations",
            headers=HEADERS,
            json=data,
            timeout=10
        )
        
        if response.status_code == 200:
            result = response.json()
            conv = result.get("data", {})
            print_success(f"对话创建成功")
            print_info(f"对话 ID: {conv.get('id')}")
            print_info(f"对话 UUID: {conv.get('uuid')}")
            print_info(f"对话模式: {conv.get('mode')}")
            return conv
        else:
            print_error(f"创建失败：{response.status_code}")
            print_error(f"响应：{response.text}")
            return None
    except Exception as e:
        print_error(f"请求异常：{e}")
        return None


def test_chat_stream(conversation_id: int, message: str = "你好，请介绍一下你自己"):
    """测试流式聊天"""
    print_header("3. 测试流式聊天")
    
    data = {
        "app_id": 1,
        "conversation_id": conversation_id,
        "message": message,
        "stream": True
    }
    
    try:
        response = requests.post(
            f"{BASE_URL}{API_PREFIX}/chat",
            headers=HEADERS,
            json=data,
            stream=True,
            timeout=30
        )
        
        if response.status_code == 200:
            print_success("流式响应已建立")
            print_info("接收事件流...")
            
            event_count = 0
            for line in response.iter_lines():
                if line:
                    line_str = line.decode('utf-8')
                    if line_str.startswith('event:'):
                        event_type = line_str.split(':', 1)[1].strip()
                        print(f"{Colors.OKCYAN}  事件: {event_type}{Colors.ENDC}")
                        event_count += 1
                    elif line_str.startswith('data:'):
                        data_str = line_str.split(':', 1)[1].strip()
                        try:
                            data_obj = json.loads(data_str)
                            if 'content' in data_obj.get('data', {}):
                                content = data_obj['data']['content']
                                print(f"    内容: {content}")
                        except:
                            pass
            
            print_success(f"流式响应完成，共接收 {event_count} 个事件")
            return True
        else:
            print_error(f"聊天失败：{response.status_code}")
            print_error(f"响应：{response.text}")
            return False
    except Exception as e:
        print_error(f"请求异常：{e}")
        return False


def test_get_conversations():
    """测试获取对话列表"""
    print_header("4. 获取对话列表")
    
    try:
        response = requests.get(
            f"{BASE_URL}{API_PREFIX}/conversations",
            headers=HEADERS,
            timeout=10
        )
        
        if response.status_code == 200:
            result = response.json()
            convs = result.get("data", [])
            count = result.get("count", 0)
            print_success(f"获取成功，共 {count} 个对话")
            
            for conv in convs[:3]:  # 只显示前3个
                print_info(f"  - ID: {conv.get('id')}, 标题: {conv.get('title')}, 模式: {conv.get('mode')}")
            
            return convs
        else:
            print_error(f"获取失败：{response.status_code}")
            return []
    except Exception as e:
        print_error(f"请求异常：{e}")
        return []


def test_message_feedback(message_id: int):
    """测试消息反馈"""
    print_header("5. 测试消息反馈")
    
    data = {
        "rating": "like",
        "content": "很有帮助！测试反馈功能。"
    }
    
    try:
        response = requests.post(
            f"{BASE_URL}{API_PREFIX}/messages/{message_id}/feedback",
            headers=HEADERS,
            json=data,
            timeout=10
        )
        
        if response.status_code == 200:
            print_success("反馈添加成功")
            result = response.json()
            print_info(f"响应：{result.get('msg')}")
            return True
        else:
            print_error(f"添加失败：{response.status_code}")
            print_error(f"响应：{response.text}")
            return False
    except Exception as e:
        print_error(f"请求异常：{e}")
        return False


def test_message_annotation(message_id: int):
    """测试消息注释"""
    print_header("6. 测试消息注释")
    
    data = {
        "question": "测试问题",
        "content": "这是一个改进后的回答示例。"
    }
    
    try:
        response = requests.post(
            f"{BASE_URL}{API_PREFIX}/messages/{message_id}/annotation",
            headers=HEADERS,
            json=data,
            timeout=10
        )
        
        if response.status_code == 200:
            print_success("注释添加成功")
            result = response.json()
            annotation = result.get("data", {})
            print_info(f"注释 ID: {annotation.get('id')}")
            print_info(f"命中次数: {annotation.get('hit_count')}")
            return annotation
        else:
            print_error(f"添加失败：{response.status_code}")
            print_error(f"响应：{response.text}")
            return None
    except Exception as e:
        print_error(f"请求异常：{e}")
        return None


def test_pin_conversation(conversation_id: int):
    """测试置顶对话"""
    print_header("7. 测试置顶对话")
    
    try:
        response = requests.put(
            f"{BASE_URL}{API_PREFIX}/conversations/{conversation_id}/pin",
            headers=HEADERS,
            json={"is_pinned": True},
            timeout=10
        )
        
        if response.status_code == 200:
            print_success("对话置顶成功")
            return True
        else:
            print_error(f"置顶失败：{response.status_code}")
            return False
    except Exception as e:
        print_error(f"请求异常：{e}")
        return False


def test_get_annotations(app_id: int = 1):
    """测试获取注释列表"""
    print_header("8. 获取注释列表")
    
    try:
        response = requests.get(
            f"{BASE_URL}{API_PREFIX}/annotations?app_id={app_id}",
            headers=HEADERS,
            timeout=10
        )
        
        if response.status_code == 200:
            result = response.json()
            annotations = result.get("data", [])
            count = result.get("count", 0)
            print_success(f"获取成功，共 {count} 个注释")
            
            for ann in annotations[:3]:  # 只显示前3个
                print_info(f"  - ID: {ann.get('id')}, 命中: {ann.get('hit_count')} 次")
            
            return annotations
        else:
            print_error(f"获取失败：{response.status_code}")
            return []
    except Exception as e:
        print_error(f"请求异常：{e}")
        return []


def run_all_tests():
    """运行所有测试"""
    print(f"\n{Colors.BOLD}{Colors.HEADER}")
    print("╔════════════════════════════════════════════════════════════╗")
    print("║         Kinit 对话系统 v2.0 - 后端 API 测试              ║")
    print("╚════════════════════════════════════════════════════════════╝")
    print(f"{Colors.ENDC}\n")
    
    # 1. 健康检查
    if not test_health_check():
        print_error("\n后端服务未运行，测试终止")
        return
    
    time.sleep(1)
    
    # 2. 创建对话
    conv = test_create_conversation()
    if not conv:
        print_error("\n对话创建失败，后续测试可能无法进行")
        return
    
    conversation_id = conv.get('id')
    time.sleep(1)
    
    # 3. 流式聊天
    test_chat_stream(conversation_id)
    time.sleep(2)
    
    # 4. 获取对话列表
    convs = test_get_conversations()
    time.sleep(1)
    
    # 5. 消息反馈（假设消息 ID 为 1，需要根据实际情况调整）
    print_info("\n注意：消息反馈和注释测试需要有效的消息 ID")
    print_info("如果测试失败，请手动调整消息 ID")
    test_message_feedback(1)
    time.sleep(1)
    
    # 6. 消息注释
    test_message_annotation(1)
    time.sleep(1)
    
    # 7. 置顶对话
    test_pin_conversation(conversation_id)
    time.sleep(1)
    
    # 8. 获取注释列表
    test_get_annotations()
    
    # 总结
    print_header("测试完成")
    print_success("所有基础功能测试已执行")
    print_info("请查看上述输出，确认各项功能是否正常")
    print_info("\n下一步：")
    print_info("  1. 如果有失败项，请检查错误信息")
    print_info("  2. 查看后端日志，排查问题")
    print_info("  3. 运行单元测试以深入验证")


if __name__ == "__main__":
    # 提示用户设置令牌
    if not TOKEN:
        print(f"{Colors.WARNING}⚠ 警告：未设置认证令牌{Colors.ENDC}")
        print(f"{Colors.WARNING}请先登录获取令牌，然后在脚本中设置 TOKEN 变量{Colors.ENDC}")
        print(f"{Colors.WARNING}或者暂时使用未认证的测试（某些功能可能失败）{Colors.ENDC}\n")
        
        user_input = input("是否继续测试？(y/n): ")
        if user_input.lower() != 'y':
            exit(0)
    
    run_all_tests()

