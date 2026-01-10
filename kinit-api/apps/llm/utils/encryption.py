#!/usr/bin/python
# -*- coding: utf-8 -*-
# @version        : 1.0
# @Create Time    : 2025/01/07
# @File           : encryption.py
# @IDE            : PyCharm
# @desc           : 配置加密解密工具

import base64
import json
import hashlib
from Crypto.Cipher import AES
from Crypto.Util.Padding import pad, unpad
from Crypto.Random import get_random_bytes
from application.settings import SECRET_KEY
from core.exception import CustomException
from utils import status


class ProviderConfigEncryption:
    """
    模型提供商配置加密工具
    
    使用 AES-CBC 模式加密配置信息（如 API Key、Secret Key 等）
    密钥从应用的 SECRET_KEY 派生
    """
    
    def __init__(self, secret_key: str | None = None):
        """
        初始化加密器
        
        :param secret_key: 可选的密钥，如果未提供则使用应用 SECRET_KEY
        """
        secret_key = secret_key or SECRET_KEY or ""
        
        if not secret_key:
            raise CustomException("SECRET_KEY 未配置", code=status.HTTP_ERROR)
        
        # 使用 SHA-256 从 SECRET_KEY 派生 256 位密钥
        self.key = hashlib.sha256(secret_key.encode()).digest()
    
    def encrypt_config(self, config: dict) -> str:
        """
        加密配置字典
        
        :param config: 配置字典，例如 {"api_key": "xxx", "base_url": "xxx"}
        :return: Base64 编码的加密字符串
        """
        try:
            # 将配置字典转为 JSON 字符串
            json_str = json.dumps(config, ensure_ascii=False)
            
            # 生成随机 IV (16 字节)
            iv = get_random_bytes(16)
            
            # 创建 AES 加密器 (CBC 模式)
            cipher = AES.new(self.key, AES.MODE_CBC, iv)
            
            # 加密数据
            padded_data = pad(json_str.encode('utf-8'), AES.block_size)
            encrypted_data = cipher.encrypt(padded_data)
            
            # 组合 IV 和加密数据
            combined = iv + encrypted_data
            
            # 返回 Base64 编码的字符串
            return base64.b64encode(combined).decode('utf-8')
        
        except Exception as e:
            raise CustomException(f"配置加密失败: {str(e)}", code=status.HTTP_ERROR)
    
    def decrypt_config(self, encrypted_data: str) -> dict:
        """
        解密配置字符串
        
        :param encrypted_data: Base64 编码的加密字符串
        :return: 配置字典
        """
        try:
            # Base64 解码
            combined = base64.b64decode(encrypted_data.encode('utf-8'))
            
            # 提取 IV (前 16 字节) 和加密数据
            iv = combined[:16]
            encrypted_data = combined[16:]
            
            # 创建 AES 解密器
            cipher = AES.new(self.key, AES.MODE_CBC, iv)
            
            # 解密数据
            decrypted_padded = cipher.decrypt(encrypted_data)
            decrypted_data = unpad(decrypted_padded, AES.block_size)
            
            # 将 JSON 字符串转为字典
            config = json.loads(decrypted_data.decode('utf-8'))
            
            return config
        
        except Exception as e:
            raise CustomException(f"配置解密失败: {str(e)}", code=status.HTTP_ERROR)


# 全局加密器实例
_encrypter = None


def get_encrypter() -> ProviderConfigEncryption:
    """
    获取加密器实例（单例模式）
    
    :return: ProviderConfigEncryption 实例
    """
    global _encrypter
    if _encrypter is None:
        _encrypter = ProviderConfigEncryption()
    return _encrypter










