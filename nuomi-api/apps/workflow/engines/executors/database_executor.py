#!/usr/bin/python
# -*- coding: utf-8 -*-
# @version        : 1.0
# @Create Time    : 2026/01/18
# @File           : database_executor.py
# @IDE            : PyCharm
# @desc           : 数据库节点执行器

from typing import Dict, Any, List
from loguru import logger
from ..node_executor import BaseNodeExecutor, NodeExecutionResult, NodeExecutorFactory
import json


@NodeExecutorFactory.register("database")
class DatabaseNodeExecutor(BaseNodeExecutor):
    """
    数据库节点执行器
    
    支持多种数据库操作：
    - query: 查询数据
    - insert: 插入数据
    - update: 更新数据
    - delete: 删除数据
    - execute: 执行原始SQL
    """
    
    node_type = "database"
    
    async def execute(self) -> NodeExecutionResult:
        """执行数据库操作"""
        try:
            # 获取数据库配置
            db_config = self.node_config.get("database", {})
            db_type = db_config.get("type", "mysql")  # mysql, postgresql, sqlite
            connection_id = db_config.get("connection_id")  # 预配置的连接ID
            
            # 获取操作配置
            operation = self.node_config.get("operation", "query")
            table = self.resolve_variable(self.node_config.get("table", ""))
            
            # 获取SQL配置
            sql_config = self.node_config.get("sql", {})
            raw_sql = self.resolve_variable(sql_config.get("raw", ""))
            
            # 获取条件配置
            conditions = self.node_config.get("conditions", [])
            resolved_conditions = []
            for cond in conditions:
                resolved_conditions.append({
                    "field": cond.get("field", ""),
                    "operator": cond.get("operator", "="),
                    "value": self.resolve_variable(cond.get("value", ""))
                })
            
            # 获取字段配置（用于insert/update）
            fields = self.node_config.get("fields", {})
            resolved_fields = {}
            for key, value in fields.items():
                resolved_fields[key] = self.resolve_variable(value)
            
            # 发送开始事件
            await self.emit_event("node_running", {
                "message": f"正在执行数据库操作: {operation}..."
            })
            
            # 执行数据库操作
            result = await self._execute_db_operation(
                operation=operation,
                db_type=db_type,
                connection_id=connection_id,
                table=table,
                raw_sql=raw_sql,
                conditions=resolved_conditions,
                fields=resolved_fields
            )
            
            return NodeExecutionResult(
                success=True,
                outputs={
                    "data": result.get("data", []),
                    "affected_rows": result.get("affected_rows", 0),
                    "last_insert_id": result.get("last_insert_id"),
                    "row_count": len(result.get("data", []))
                },
                metadata={
                    "operation": operation,
                    "table": table
                }
            )
            
        except Exception as e:
            logger.error(f"数据库节点执行失败: {str(e)}")
            return NodeExecutionResult(
                success=False,
                outputs={},
                error=str(e)
            )
    
    async def _execute_db_operation(
        self,
        operation: str,
        db_type: str,
        connection_id: str,
        table: str,
        raw_sql: str,
        conditions: List[Dict],
        fields: Dict
    ) -> Dict[str, Any]:
        """
        执行数据库操作
        
        这里使用系统数据库连接或预配置的外部数据库
        """
        # 获取数据库会话
        db = self.variable_pool.get_system_var("db")
        
        if not db:
            # 如果没有数据库会话，返回模拟结果
            logger.warning("没有数据库会话，返回模拟结果")
            return {
                "data": [{"id": 1, "message": "[模拟数据] 无数据库连接"}],
                "affected_rows": 0
            }
        
        try:
            from sqlalchemy import text
            from sqlalchemy.ext.asyncio import AsyncSession
            
            if operation == "execute" and raw_sql:
                # 执行原始SQL
                result = await db.execute(text(raw_sql))
                
                # 判断是查询还是修改
                if raw_sql.strip().upper().startswith("SELECT"):
                    rows = result.fetchall()
                    columns = result.keys()
                    data = [dict(zip(columns, row)) for row in rows]
                    return {"data": data, "affected_rows": 0}
                else:
                    await db.commit()
                    return {"data": [], "affected_rows": result.rowcount}
            
            elif operation == "query":
                # 构建查询SQL
                sql = f"SELECT * FROM {table}"
                if conditions:
                    where_clauses = []
                    for cond in conditions:
                        op = cond["operator"]
                        if op == "like":
                            where_clauses.append(f"{cond['field']} LIKE :val_{cond['field']}")
                        elif op == "in":
                            where_clauses.append(f"{cond['field']} IN :val_{cond['field']}")
                        else:
                            where_clauses.append(f"{cond['field']} {op} :val_{cond['field']}")
                    sql += " WHERE " + " AND ".join(where_clauses)
                
                # 构建参数
                params = {}
                for cond in conditions:
                    params[f"val_{cond['field']}"] = cond["value"]
                
                result = await db.execute(text(sql), params)
                rows = result.fetchall()
                columns = result.keys()
                data = [dict(zip(columns, row)) for row in rows]
                return {"data": data, "affected_rows": 0}
            
            elif operation == "insert":
                # 构建插入SQL
                columns = ", ".join(fields.keys())
                placeholders = ", ".join([f":{k}" for k in fields.keys()])
                sql = f"INSERT INTO {table} ({columns}) VALUES ({placeholders})"
                
                result = await db.execute(text(sql), fields)
                await db.commit()
                
                return {
                    "data": [],
                    "affected_rows": result.rowcount,
                    "last_insert_id": result.lastrowid
                }
            
            elif operation == "update":
                # 构建更新SQL
                set_clauses = [f"{k} = :{k}" for k in fields.keys()]
                sql = f"UPDATE {table} SET {', '.join(set_clauses)}"
                
                params = dict(fields)
                if conditions:
                    where_clauses = []
                    for cond in conditions:
                        where_clauses.append(f"{cond['field']} = :cond_{cond['field']}")
                        params[f"cond_{cond['field']}"] = cond["value"]
                    sql += " WHERE " + " AND ".join(where_clauses)
                
                result = await db.execute(text(sql), params)
                await db.commit()
                
                return {"data": [], "affected_rows": result.rowcount}
            
            elif operation == "delete":
                # 构建删除SQL
                sql = f"DELETE FROM {table}"
                
                params = {}
                if conditions:
                    where_clauses = []
                    for cond in conditions:
                        where_clauses.append(f"{cond['field']} = :val_{cond['field']}")
                        params[f"val_{cond['field']}"] = cond["value"]
                    sql += " WHERE " + " AND ".join(where_clauses)
                
                result = await db.execute(text(sql), params)
                await db.commit()
                
                return {"data": [], "affected_rows": result.rowcount}
            
            else:
                return {"data": [], "affected_rows": 0, "error": f"不支持的操作: {operation}"}
                
        except Exception as e:
            logger.error(f"数据库操作执行失败: {str(e)}")
            raise

