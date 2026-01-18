#!/usr/bin/python
# -*- coding: utf-8 -*-
# @version        : 1.0
# @Create Time    : 2026/01/18
# @File           : tool.py
# @IDE            : PyCharm
# @desc           : 工具数据访问层

from typing import List, Optional
from sqlalchemy import select, and_
from sqlalchemy.ext.asyncio import AsyncSession

from db.db_base import DalBase
from apps.llm.models.tool import Tool, AppTool


class ToolDal(DalBase):
    """工具数据访问层"""
    
    def __init__(self, db: AsyncSession):
        super().__init__(db, Tool, None, None, None)
    
    async def get_by_name(self, name: str) -> Optional[Tool]:
        """根据名称获取工具"""
        result = await self.db.execute(
            select(Tool).where(
                and_(
                    Tool.name == name,
                    Tool.is_delete == False
                )
            )
        )
        return result.scalar_one_or_none()
    
    async def get_builtin_tools(self) -> List[Tool]:
        """获取所有内置工具"""
        result = await self.db.execute(
            select(Tool).where(
                and_(
                    Tool.is_builtin == True,
                    Tool.is_delete == False
                )
            )
        )
        return list(result.scalars().all())
    
    async def get_enabled_tools(self) -> List[Tool]:
        """获取所有启用的工具"""
        result = await self.db.execute(
            select(Tool).where(
                and_(
                    Tool.is_enabled == True,
                    Tool.is_delete == False
                )
            )
        )
        return list(result.scalars().all())
    
    async def get_by_category(self, category: str) -> List[Tool]:
        """根据分类获取工具"""
        result = await self.db.execute(
            select(Tool).where(
                and_(
                    Tool.category == category,
                    Tool.is_delete == False
                )
            )
        )
        return list(result.scalars().all())
    
    async def get_by_type(self, tool_type: str) -> List[Tool]:
        """根据类型获取工具"""
        result = await self.db.execute(
            select(Tool).where(
                and_(
                    Tool.type == tool_type,
                    Tool.is_delete == False
                )
            )
        )
        return list(result.scalars().all())
    
    async def create_builtin_tool(
        self,
        name: str,
        label: str,
        description: str,
        parameters: dict,
        category: str = "general",
        icon: str = None
    ) -> Tool:
        """创建内置工具"""
        tool = Tool(
            name=name,
            label=label,
            description=description,
            icon=icon,
            type="builtin",
            category=category,
            parameters=parameters,
            runtime_config={},
            is_builtin=True,
            is_enabled=True
        )
        self.db.add(tool)
        await self.db.flush()
        return tool
    
    async def sync_builtin_tools(self, tools: List[dict]) -> int:
        """同步内置工具到数据库"""
        count = 0
        for tool_data in tools:
            existing = await self.get_by_name(tool_data["name"])
            if existing:
                # 更新现有工具
                for key, value in tool_data.items():
                    setattr(existing, key, value)
            else:
                # 创建新工具
                await self.create_builtin_tool(**tool_data)
                count += 1
        
        await self.db.flush()
        return count


class AppToolDal(DalBase):
    """应用工具关联数据访问层"""
    
    def __init__(self, db: AsyncSession):
        super().__init__(db, AppTool, None, None, None)
    
    async def get_app_tools(self, app_id: int) -> List[AppTool]:
        """获取应用的所有工具关联"""
        result = await self.db.execute(
            select(AppTool).where(
                and_(
                    AppTool.app_id == app_id,
                    AppTool.is_delete == False
                )
            ).order_by(AppTool.priority.desc())
        )
        return list(result.scalars().all())
    
    async def get_enabled_app_tools(self, app_id: int) -> List[AppTool]:
        """获取应用启用的工具关联"""
        result = await self.db.execute(
            select(AppTool).where(
                and_(
                    AppTool.app_id == app_id,
                    AppTool.is_enabled == True,
                    AppTool.is_delete == False
                )
            ).order_by(AppTool.priority.desc())
        )
        return list(result.scalars().all())
    
    async def add_tool_to_app(
        self,
        app_id: int,
        tool_id: int,
        config_override: dict = None,
        priority: int = 0
    ) -> AppTool:
        """为应用添加工具"""
        app_tool = AppTool(
            app_id=app_id,
            tool_id=tool_id,
            config_override=config_override or {},
            is_enabled=True,
            priority=priority
        )
        self.db.add(app_tool)
        await self.db.flush()
        return app_tool
    
    async def remove_tool_from_app(self, app_id: int, tool_id: int) -> bool:
        """从应用移除工具"""
        result = await self.db.execute(
            select(AppTool).where(
                and_(
                    AppTool.app_id == app_id,
                    AppTool.tool_id == tool_id,
                    AppTool.is_delete == False
                )
            )
        )
        app_tool = result.scalar_one_or_none()
        
        if app_tool:
            app_tool.is_delete = True
            await self.db.flush()
            return True
        return False
    
    async def update_tool_config(
        self,
        app_id: int,
        tool_id: int,
        config_override: dict
    ) -> Optional[AppTool]:
        """更新工具配置"""
        result = await self.db.execute(
            select(AppTool).where(
                and_(
                    AppTool.app_id == app_id,
                    AppTool.tool_id == tool_id,
                    AppTool.is_delete == False
                )
            )
        )
        app_tool = result.scalar_one_or_none()
        
        if app_tool:
            app_tool.config_override = config_override
            await self.db.flush()
            return app_tool
        return None
    
    async def batch_set_app_tools(
        self,
        app_id: int,
        tool_ids: List[int]
    ) -> List[AppTool]:
        """批量设置应用的工具（覆盖现有配置）"""
        # 先删除现有关联
        existing = await self.get_app_tools(app_id)
        for app_tool in existing:
            app_tool.is_delete = True
        
        # 添加新关联
        new_app_tools = []
        for priority, tool_id in enumerate(tool_ids):
            app_tool = await self.add_tool_to_app(
                app_id=app_id,
                tool_id=tool_id,
                priority=len(tool_ids) - priority  # 倒序优先级
            )
            new_app_tools.append(app_tool)
        
        await self.db.flush()
        return new_app_tools

