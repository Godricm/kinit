#!/usr/bin/python
# -*- coding: utf-8 -*-
# @version        : 1.0
# @Create Time    : 2025/01/08
# @File           : prompt_parser.py
# @IDE            : PyCharm
# @desc           : Prompt 变量解析工具

import re
from typing import List, Dict, Any


class PromptParser:
    """
    Prompt 变量解析器
    
    支持 {{variable}} 格式的变量提取和替换
    """
    
    # 变量匹配模式：{{variable}} 或 {{ variable }}
    VARIABLE_PATTERN = re.compile(r'\{\{\s*([a-zA-Z_][a-zA-Z0-9_]*)\s*\}\}')
    
    @staticmethod
    def extract_variables(prompt_content: str) -> List[str]:
        """
        从 Prompt 内容中提取变量列表
        
        :param prompt_content: Prompt 内容
        :return: 变量名称列表（去重，按出现顺序）
        
        示例:
        >>> PromptParser.extract_variables("Hello {{name}}, your age is {{age}}")
        ['name', 'age']
        """
        variables = PromptParser.VARIABLE_PATTERN.findall(prompt_content)
        # 去重但保持顺序
        seen = set()
        result = []
        for var in variables:
            if var not in seen:
                seen.add(var)
                result.append(var)
        return result
    
    @staticmethod
    def replace_variables(prompt_content: str, variables: Dict[str, Any]) -> str:
        """
        替换 Prompt 中的变量
        
        :param prompt_content: Prompt 内容
        :param variables: 变量字典，key 为变量名，value 为替换值
        :return: 替换后的 Prompt 内容
        
        示例:
        >>> PromptParser.replace_variables("Hello {{name}}", {"name": "World"})
        'Hello World'
        """
        def replace_func(match):
            var_name = match.group(1)
            return str(variables.get(var_name, match.group(0)))
        
        return PromptParser.VARIABLE_PATTERN.sub(replace_func, prompt_content)
    
    @staticmethod
    def validate_variables(prompt_content: str, provided_variables: Dict[str, Any]) -> tuple[bool, List[str]]:
        """
        验证提供的变量是否完整
        
        :param prompt_content: Prompt 内容
        :param provided_variables: 提供的变量字典
        :return: (是否完整, 缺失的变量列表)
        
        示例:
        >>> PromptParser.validate_variables("Hello {{name}}", {"name": "World"})
        (True, [])
        >>> PromptParser.validate_variables("Hello {{name}}", {})
        (False, ['name'])
        """
        required_vars = PromptParser.extract_variables(prompt_content)
        missing_vars = [var for var in required_vars if var not in provided_variables]
        return len(missing_vars) == 0, missing_vars
    
    @staticmethod
    def get_variables_info(prompt_content: str) -> List[Dict[str, str]]:
        """
        获取变量信息列表（包括变量名和位置信息）
        
        :param prompt_content: Prompt 内容
        :return: 变量信息列表，每个元素包含 {'name': 'var_name', 'start': pos, 'end': pos}
        """
        variables = []
        for match in PromptParser.VARIABLE_PATTERN.finditer(prompt_content):
            variables.append({
                'name': match.group(1),
                'start': match.start(),
                'end': match.end(),
                'full_match': match.group(0)
            })
        return variables





