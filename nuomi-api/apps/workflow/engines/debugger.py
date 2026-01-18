#!/usr/bin/python
# -*- coding: utf-8 -*-
# @version        : 1.0
# @Create Time    : 2026/01/18
# @File           : debugger.py
# @IDE            : PyCharm
# @desc           : 工作流调试器

from typing import Dict, Any, List, Optional, Set, Callable, Awaitable
from enum import Enum
from dataclasses import dataclass, field
from datetime import datetime
from loguru import logger
import asyncio


class DebugMode(str, Enum):
    """调试模式"""
    NORMAL = "normal"           # 正常执行
    DEBUG = "debug"             # 调试模式（支持断点）
    STEP = "step"               # 单步执行模式


class DebugCommand(str, Enum):
    """调试命令"""
    CONTINUE = "continue"       # 继续执行
    STEP_OVER = "step_over"     # 单步执行（跳过）
    STEP_INTO = "step_into"     # 单步执行（进入）
    STOP = "stop"               # 停止执行
    INSPECT = "inspect"         # 查看变量


@dataclass
class Breakpoint:
    """断点"""
    node_id: str
    condition: Optional[str] = None  # 条件断点表达式
    enabled: bool = True
    hit_count: int = 0


@dataclass
class DebugState:
    """调试状态"""
    mode: DebugMode = DebugMode.NORMAL
    paused: bool = False
    current_node: Optional[str] = None
    breakpoints: Dict[str, Breakpoint] = field(default_factory=dict)
    step_mode: bool = False
    history: List[Dict[str, Any]] = field(default_factory=list)


class WorkflowDebugger:
    """
    工作流调试器
    
    支持功能：
    - 断点设置和管理
    - 单步执行
    - 变量监控
    - 执行历史
    """
    
    def __init__(self, run_id: int):
        self.run_id = run_id
        self.state = DebugState()
        self._pause_event = asyncio.Event()
        self._pause_event.set()  # 默认不暂停
        self._command_queue: asyncio.Queue = asyncio.Queue()
        self._variable_snapshots: List[Dict[str, Any]] = []
        self._event_callback: Optional[Callable[[str, Dict], Awaitable[None]]] = None
    
    def set_event_callback(self, callback: Callable[[str, Dict], Awaitable[None]]):
        """设置事件回调"""
        self._event_callback = callback
    
    async def emit_event(self, event_type: str, data: Dict[str, Any]):
        """发送调试事件"""
        if self._event_callback:
            await self._event_callback(event_type, data)
    
    # ============ 断点管理 ============
    
    def add_breakpoint(self, node_id: str, condition: str = None) -> Breakpoint:
        """添加断点"""
        bp = Breakpoint(node_id=node_id, condition=condition)
        self.state.breakpoints[node_id] = bp
        logger.info(f"添加断点: {node_id}")
        return bp
    
    def remove_breakpoint(self, node_id: str) -> bool:
        """移除断点"""
        if node_id in self.state.breakpoints:
            del self.state.breakpoints[node_id]
            logger.info(f"移除断点: {node_id}")
            return True
        return False
    
    def toggle_breakpoint(self, node_id: str) -> bool:
        """切换断点启用状态"""
        if node_id in self.state.breakpoints:
            bp = self.state.breakpoints[node_id]
            bp.enabled = not bp.enabled
            return bp.enabled
        return False
    
    def clear_breakpoints(self):
        """清除所有断点"""
        self.state.breakpoints.clear()
    
    def get_breakpoints(self) -> List[Breakpoint]:
        """获取所有断点"""
        return list(self.state.breakpoints.values())
    
    # ============ 执行控制 ============
    
    def set_mode(self, mode: DebugMode):
        """设置调试模式"""
        self.state.mode = mode
        if mode == DebugMode.STEP:
            self.state.step_mode = True
    
    async def before_node_execute(
        self,
        node_id: str,
        node_type: str,
        variable_pool: Any
    ) -> bool:
        """
        节点执行前检查
        
        返回 True 表示继续执行，False 表示停止
        """
        self.state.current_node = node_id
        
        # 记录执行历史
        self.state.history.append({
            "node_id": node_id,
            "node_type": node_type,
            "event": "before_execute",
            "timestamp": datetime.now().isoformat()
        })
        
        # 检查是否需要暂停
        should_pause = False
        
        # 1. 单步模式
        if self.state.step_mode:
            should_pause = True
        
        # 2. 断点检查
        if node_id in self.state.breakpoints:
            bp = self.state.breakpoints[node_id]
            if bp.enabled:
                # 检查条件断点
                if bp.condition:
                    try:
                        # 简单的条件求值
                        condition_met = self._evaluate_condition(bp.condition, variable_pool)
                        if condition_met:
                            should_pause = True
                            bp.hit_count += 1
                    except Exception as e:
                        logger.error(f"断点条件求值失败: {e}")
                else:
                    should_pause = True
                    bp.hit_count += 1
        
        if should_pause:
            # 保存变量快照
            snapshot = self._create_variable_snapshot(node_id, variable_pool)
            self._variable_snapshots.append(snapshot)
            
            # 发送暂停事件
            await self.emit_event("debug_paused", {
                "node_id": node_id,
                "node_type": node_type,
                "variables": snapshot,
                "breakpoints": [bp.node_id for bp in self.state.breakpoints.values() if bp.enabled]
            })
            
            # 暂停执行
            self.state.paused = True
            self._pause_event.clear()
            
            # 等待继续命令
            await self._pause_event.wait()
            
            # 检查是否停止
            if self.state.mode == DebugMode.NORMAL and not self.state.step_mode:
                return True
        
        return True
    
    async def after_node_execute(
        self,
        node_id: str,
        node_type: str,
        success: bool,
        outputs: Dict[str, Any],
        variable_pool: Any
    ):
        """节点执行后处理"""
        # 记录执行历史
        self.state.history.append({
            "node_id": node_id,
            "node_type": node_type,
            "event": "after_execute",
            "success": success,
            "outputs": outputs,
            "timestamp": datetime.now().isoformat()
        })
        
        # 保存变量快照
        if self.state.mode != DebugMode.NORMAL:
            snapshot = self._create_variable_snapshot(node_id, variable_pool)
            self._variable_snapshots.append(snapshot)
            
            # 发送执行完成事件
            await self.emit_event("node_executed", {
                "node_id": node_id,
                "success": success,
                "outputs": outputs,
                "variables": snapshot
            })
    
    # ============ 调试命令 ============
    
    async def send_command(self, command: DebugCommand, params: Dict = None):
        """发送调试命令"""
        logger.info(f"调试命令: {command}, 参数: {params}")
        
        if command == DebugCommand.CONTINUE:
            # 继续执行
            self.state.step_mode = False
            self.state.paused = False
            self._pause_event.set()
            
        elif command == DebugCommand.STEP_OVER:
            # 单步执行
            self.state.step_mode = True
            self.state.paused = False
            self._pause_event.set()
            
        elif command == DebugCommand.STOP:
            # 停止执行
            self.state.mode = DebugMode.NORMAL
            self.state.step_mode = False
            self.state.paused = False
            self._pause_event.set()
            raise StopDebugException("用户停止调试")
            
        elif command == DebugCommand.INSPECT:
            # 查看变量
            if self._variable_snapshots:
                return self._variable_snapshots[-1]
            return {}
    
    # ============ 变量监控 ============
    
    def _create_variable_snapshot(
        self,
        node_id: str,
        variable_pool: Any
    ) -> Dict[str, Any]:
        """创建变量快照"""
        try:
            snapshot = {
                "node_id": node_id,
                "timestamp": datetime.now().isoformat(),
                "variables": {}
            }
            
            # 获取所有变量
            if hasattr(variable_pool, '_variables'):
                for namespace, vars_dict in variable_pool._variables.items():
                    snapshot["variables"][namespace] = {}
                    for key, value in vars_dict.items():
                        # 序列化值（处理不可序列化的对象）
                        snapshot["variables"][namespace][key] = self._serialize_value(value)
            
            return snapshot
        except Exception as e:
            logger.error(f"创建变量快照失败: {e}")
            return {"node_id": node_id, "error": str(e)}
    
    def _serialize_value(self, value: Any) -> Any:
        """序列化值"""
        if value is None or isinstance(value, (str, int, float, bool)):
            return value
        elif isinstance(value, (list, tuple)):
            return [self._serialize_value(v) for v in value[:100]]  # 限制数组长度
        elif isinstance(value, dict):
            return {k: self._serialize_value(v) for k, v in list(value.items())[:50]}  # 限制字典大小
        else:
            return str(value)[:500]  # 其他类型转字符串
    
    def _evaluate_condition(self, condition: str, variable_pool: Any) -> bool:
        """求值条件表达式"""
        # 简单的条件求值
        # 支持: {{var}} == "value", {{var}} > 10, 等
        import re
        
        # 替换变量引用
        def replace_var(match):
            var_ref = match.group(1)
            value = variable_pool.resolve(f"{{{{{var_ref}}}}}")
            if isinstance(value, str):
                return f'"{value}"'
            return str(value)
        
        resolved = re.sub(r'\{\{([^}]+)\}\}', replace_var, condition)
        
        try:
            return eval(resolved, {"__builtins__": {}}, {})
        except:
            return False
    
    # ============ 状态查询 ============
    
    def get_state(self) -> Dict[str, Any]:
        """获取调试状态"""
        return {
            "mode": self.state.mode.value,
            "paused": self.state.paused,
            "current_node": self.state.current_node,
            "breakpoints": [
                {
                    "node_id": bp.node_id,
                    "condition": bp.condition,
                    "enabled": bp.enabled,
                    "hit_count": bp.hit_count
                }
                for bp in self.state.breakpoints.values()
            ],
            "step_mode": self.state.step_mode,
            "history_count": len(self.state.history)
        }
    
    def get_history(self, limit: int = 50) -> List[Dict[str, Any]]:
        """获取执行历史"""
        return self.state.history[-limit:]
    
    def get_variable_snapshots(self, limit: int = 10) -> List[Dict[str, Any]]:
        """获取变量快照"""
        return self._variable_snapshots[-limit:]


class StopDebugException(Exception):
    """停止调试异常"""
    pass

