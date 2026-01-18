#!/usr/bin/python
# -*- coding: utf-8 -*-
# @version        : 1.0
# @Create Time    : 2026/01/18
# @File           : text_cleaner.py
# @IDE            : PyCharm
# @desc           : 文本清洗服务

import re
from typing import Dict, Any, List, Optional
from loguru import logger


class TextCleaner:
    """
    文本清洗服务
    支持多种清洗规则，可配置启用/禁用
    """

    def __init__(self, config: Optional[Dict[str, Any]] = None):
        """
        初始化文本清洗器
        
        Args:
            config: 清洗配置，支持以下选项：
                - remove_extra_whitespace: 移除多余空白（默认 True）
                - remove_urls: 移除 URL（默认 False）
                - remove_emails: 移除邮箱地址（默认 False）
                - remove_phone_numbers: 移除电话号码（默认 False）
                - remove_html_tags: 移除 HTML 标签（默认 True）
                - remove_special_chars: 移除特殊字符（默认 False）
                - normalize_unicode: 统一 Unicode 字符（默认 True）
                - min_line_length: 最小行长度，短于此的行会被移除（默认 0，不移除）
                - custom_patterns: 自定义正则模式列表
        """
        self.config = config or {}
        
        # 默认配置
        self.remove_extra_whitespace = self.config.get('remove_extra_whitespace', True)
        self.remove_urls = self.config.get('remove_urls', False)
        self.remove_emails = self.config.get('remove_emails', False)
        self.remove_phone_numbers = self.config.get('remove_phone_numbers', False)
        self.remove_html_tags = self.config.get('remove_html_tags', True)
        self.remove_special_chars = self.config.get('remove_special_chars', False)
        self.normalize_unicode = self.config.get('normalize_unicode', True)
        self.min_line_length = self.config.get('min_line_length', 0)
        self.custom_patterns = self.config.get('custom_patterns', [])

    def clean(self, text: str) -> str:
        """
        执行文本清洗
        
        Args:
            text: 原始文本
            
        Returns:
            清洗后的文本
        """
        if not text:
            return ""
        
        original_length = len(text)
        
        # 1. 移除 HTML 标签
        if self.remove_html_tags:
            text = self._remove_html_tags(text)
        
        # 2. 统一 Unicode
        if self.normalize_unicode:
            text = self._normalize_unicode(text)
        
        # 3. 移除 URL
        if self.remove_urls:
            text = self._remove_urls(text)
        
        # 4. 移除邮箱
        if self.remove_emails:
            text = self._remove_emails(text)
        
        # 5. 移除电话号码
        if self.remove_phone_numbers:
            text = self._remove_phone_numbers(text)
        
        # 6. 移除特殊字符
        if self.remove_special_chars:
            text = self._remove_special_chars(text)
        
        # 7. 应用自定义模式
        for pattern in self.custom_patterns:
            try:
                text = re.sub(pattern, '', text)
            except re.error as e:
                logger.warning(f"无效的自定义正则模式: {pattern}, 错误: {e}")
        
        # 8. 移除短行
        if self.min_line_length > 0:
            text = self._remove_short_lines(text)
        
        # 9. 移除多余空白（最后执行）
        if self.remove_extra_whitespace:
            text = self._remove_extra_whitespace(text)
        
        cleaned_length = len(text)
        if original_length > 0:
            reduction = (1 - cleaned_length / original_length) * 100
            if reduction > 10:
                logger.info(f"文本清洗完成，长度减少 {reduction:.1f}%")
        
        return text

    def _remove_html_tags(self, text: str) -> str:
        """移除 HTML 标签"""
        # 移除 script 和 style 内容
        text = re.sub(r'<script[^>]*>.*?</script>', '', text, flags=re.DOTALL | re.IGNORECASE)
        text = re.sub(r'<style[^>]*>.*?</style>', '', text, flags=re.DOTALL | re.IGNORECASE)
        # 移除所有 HTML 标签
        text = re.sub(r'<[^>]+>', '', text)
        # 解码常见 HTML 实体
        html_entities = {
            '&nbsp;': ' ',
            '&lt;': '<',
            '&gt;': '>',
            '&amp;': '&',
            '&quot;': '"',
            '&apos;': "'",
            '&#39;': "'",
        }
        for entity, char in html_entities.items():
            text = text.replace(entity, char)
        return text

    def _normalize_unicode(self, text: str) -> str:
        """统一 Unicode 字符"""
        import unicodedata
        # NFKC 标准化：兼容性分解后再标准组合
        text = unicodedata.normalize('NFKC', text)
        
        # 统一中文标点
        punctuation_map = {
            '，': ',',  # 保留中文逗号，不转换
            '。': '。',  # 保留中文句号
            '！': '！',  # 保留中文感叹号
            '？': '？',  # 保留中文问号
            '：': '：',  # 保留中文冒号
            '；': '；',  # 保留中文分号
            '"': '"',
            '"': '"',
            ''': "'",
            ''': "'",
            '【': '[',
            '】': ']',
            '（': '(',
            '）': ')',
        }
        # 注意：保留中文标点，只转换全角英文标点
        fullwidth_to_halfwidth = {
            '０': '0', '１': '1', '２': '2', '３': '3', '４': '4',
            '５': '5', '６': '6', '７': '7', '８': '8', '９': '9',
            'Ａ': 'A', 'Ｂ': 'B', 'Ｃ': 'C', 'Ｄ': 'D', 'Ｅ': 'E',
            'Ｆ': 'F', 'Ｇ': 'G', 'Ｈ': 'H', 'Ｉ': 'I', 'Ｊ': 'J',
            'Ｋ': 'K', 'Ｌ': 'L', 'Ｍ': 'M', 'Ｎ': 'N', 'Ｏ': 'O',
            'Ｐ': 'P', 'Ｑ': 'Q', 'Ｒ': 'R', 'Ｓ': 'S', 'Ｔ': 'T',
            'Ｕ': 'U', 'Ｖ': 'V', 'Ｗ': 'W', 'Ｘ': 'X', 'Ｙ': 'Y', 'Ｚ': 'Z',
            'ａ': 'a', 'ｂ': 'b', 'ｃ': 'c', 'ｄ': 'd', 'ｅ': 'e',
            'ｆ': 'f', 'ｇ': 'g', 'ｈ': 'h', 'ｉ': 'i', 'ｊ': 'j',
            'ｋ': 'k', 'ｌ': 'l', 'ｍ': 'm', 'ｎ': 'n', 'ｏ': 'o',
            'ｐ': 'p', 'ｑ': 'q', 'ｒ': 'r', 'ｓ': 's', 'ｔ': 't',
            'ｕ': 'u', 'ｖ': 'v', 'ｗ': 'w', 'ｘ': 'x', 'ｙ': 'y', 'ｚ': 'z',
        }
        for full, half in fullwidth_to_halfwidth.items():
            text = text.replace(full, half)
        
        return text

    def _remove_urls(self, text: str) -> str:
        """移除 URL"""
        # HTTP/HTTPS URL
        text = re.sub(r'https?://\S+', '', text)
        # FTP URL
        text = re.sub(r'ftp://\S+', '', text)
        # www 开头的 URL
        text = re.sub(r'www\.\S+', '', text)
        return text

    def _remove_emails(self, text: str) -> str:
        """移除邮箱地址"""
        return re.sub(r'[\w\.-]+@[\w\.-]+\.\w+', '', text)

    def _remove_phone_numbers(self, text: str) -> str:
        """移除电话号码"""
        # 中国手机号
        text = re.sub(r'1[3-9]\d{9}', '', text)
        # 中国固话
        text = re.sub(r'0\d{2,3}-?\d{7,8}', '', text)
        # 国际格式
        text = re.sub(r'\+?\d{1,4}[-.\s]?\(?\d{1,4}\)?[-.\s]?\d{1,4}[-.\s]?\d{1,9}', '', text)
        return text

    def _remove_special_chars(self, text: str) -> str:
        """移除特殊字符（保留中英文、数字、常用标点）"""
        # 保留中文、英文、数字、常用标点
        return re.sub(r'[^\u4e00-\u9fff\u3000-\u303fa-zA-Z0-9\s.,!?;:\'\"()\[\]{}\-_@#$%&*+=/<>。，！？；：""''（）【】、]', '', text)

    def _remove_short_lines(self, text: str) -> str:
        """移除短行"""
        lines = text.split('\n')
        filtered_lines = [
            line for line in lines 
            if len(line.strip()) >= self.min_line_length
        ]
        return '\n'.join(filtered_lines)

    def _remove_extra_whitespace(self, text: str) -> str:
        """移除多余空白"""
        # 将多个空格替换为单个空格
        text = re.sub(r'[ \t]+', ' ', text)
        # 将多个换行替换为两个换行（保留段落）
        text = re.sub(r'\n{3,}', '\n\n', text)
        # 移除行首行尾空白
        lines = [line.strip() for line in text.split('\n')]
        text = '\n'.join(lines)
        # 移除首尾空白
        return text.strip()


# 预设清洗配置
CLEANING_PRESETS = {
    "minimal": {
        "remove_extra_whitespace": True,
        "remove_html_tags": True,
        "normalize_unicode": True,
    },
    "standard": {
        "remove_extra_whitespace": True,
        "remove_html_tags": True,
        "normalize_unicode": True,
        "remove_urls": True,
        "min_line_length": 5,
    },
    "aggressive": {
        "remove_extra_whitespace": True,
        "remove_html_tags": True,
        "normalize_unicode": True,
        "remove_urls": True,
        "remove_emails": True,
        "remove_phone_numbers": True,
        "min_line_length": 10,
    }
}


def get_cleaner(preset: str = "standard", custom_config: Dict[str, Any] = None) -> TextCleaner:
    """
    获取文本清洗器
    
    Args:
        preset: 预设配置名（minimal/standard/aggressive）
        custom_config: 自定义配置（会覆盖预设）
        
    Returns:
        TextCleaner 实例
    """
    config = CLEANING_PRESETS.get(preset, CLEANING_PRESETS["standard"]).copy()
    if custom_config:
        config.update(custom_config)
    return TextCleaner(config)

