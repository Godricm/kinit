#!/usr/bin/python
# -*- coding: utf-8 -*-
# @version        : 1.0
# @Create Time    : 2026/01/18
# @File           : variable_pool.py
# @IDE            : PyCharm
# @desc           : 变量池

import re
from typing import Dict, Any, Optional
from datetime import datetime
from loguru import logger


class VariablePool:
    """
    变量池
    
    管理工作流执行过程中的所有变量
    
    变量命名空间：
    - sys.*: 系统变量
    - env.*: 环境变量
    - {node_id}.*: 节点输出变量
    """
    
    def __init__(
        self,
        workflow_inputs: Dict[str, Any] = None,
        environment_vars: Dict[str, Any] = None,
        system_vars: Dict[str, Any] = None
    ):
        self._variables: Dict[str, Any] = {}
        self._workflow_inputs = workflow_inputs or {}
        self._environment_vars = environment_vars or {}
        self._system_vars = system_vars or {}
        
        # 初始化系统变量
        self._init_system_vars()
    
    def _init_system_vars(self):
        """初始化系统变量"""
        self._system_vars.setdefault("current_time", datetime.now().isoformat())
    
    def set(self, key: str, value: Any):
        """
        设置变量
        
        Args:
            key: 变量路径，如 "node_id.output_name"
            value: 变量值
        """
        self._variables[key] = value
    
    def get(self, key: str, default: Any = None) -> Any:
        """
        获取变量
        
        Args:
            key: 变量路径
            default: 默认值
            
        Returns:
            变量值
        """
        # 检查系统变量
        if key.startswith("sys."):
            return self._system_vars.get(key[4:], default)
        
        # 检查环境变量
        if key.startswith("env."):
            return self._environment_vars.get(key[4:], default)
        
        # 检查普通变量
        return self._variables.get(key, default)
    
    def get_workflow_inputs(self) -> Dict[str, Any]:
        """获取工作流输入"""
        return self._workflow_inputs.copy()
    
    def get_system_var(self, name: str) -> Any:
        """获取系统变量"""
        return self._system_vars.get(name)
    
    def set_system_var(self, name: str, value: Any):
        """设置系统变量"""
        self._system_vars[name] = value
    
    def set_node_outputs(self, node_id: str, outputs: Dict[str, Any]):
        """
        设置节点输出
        
        Args:
            node_id: 节点ID
            outputs: 输出字典
        """
        for key, value in outputs.items():
            self.set(f"{node_id}.{key}", value)
    
    def get_node_output(self, node_id: str, output_name: str, default: Any = None) -> Any:
        """
        获取节点输出
        
        Args:
            node_id: 节点ID
            output_name: 输出名称
            default: 默认值
            
        Returns:
            输出值
        """
        return self.get(f"{node_id}.{output_name}", default)
    
    def resolve_template(self, template: str) -> str:
        """
        解析模板字符串
        
        支持 {{variable}} 格式的变量引用
        
        Args:
            template: 模板字符串
            
        Returns:
            解析后的字符串
        """
        if not template or "{{" not in template:
            return template
        
        def replace_var(match):
            var_path = match.group(1).strip()
            value = self._resolve_var_path(var_path)
            
            if value is None:
                logger.warning(f"变量未找到: {var_path}")
                return match.group(0)  # 保留原始引用
            
            return str(value)
        
        # 匹配 {{variable}} 格式
        pattern = r'\{\{([^}]+)\}\}'
        result = re.sub(pattern, replace_var, template)
        
        return result
    
    def _resolve_var_path(self, path: str) -> Any:
        """
        解析变量路径
        
        支持的格式：
        - node_id.output_name
        - sys.variable_name
        - env.variable_name
        
        Args:
            path: 变量路径
            
        Returns:
            变量值
        """
        path = path.strip()
        
        # 系统变量
        if path.startswith("sys."):
            return self._system_vars.get(path[4:])
        
        # 环境变量
        if path.startswith("env."):
            return self._environment_vars.get(path[4:])
        
        # 工作流输入
        if path.startswith("inputs."):
            return self._workflow_inputs.get(path[7:])
        
        # 节点输出变量
        return self._variables.get(path)
    
    def get_all_variables(self) -> Dict[str, Any]:
        """获取所有变量（用于调试）"""
        return {
            "system": self._system_vars.copy(),
            "environment": self._environment_vars.copy(),
            "inputs": self._workflow_inputs.copy(),
            "nodes": self._variables.copy()
        }
    
    def clear_node_outputs(self, node_id: str):
        """清除节点输出"""
        keys_to_remove = [
            key for key in self._variables.keys()
            if key.startswith(f"{node_id}.")
        ]
        for key in keys_to_remove:
            del self._variables[key]

