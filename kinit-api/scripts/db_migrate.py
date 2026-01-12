#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
数据库迁移脚本 - Kinit v2.0

功能：
1. 自动执行数据库迁移
2. 支持备份和恢复
3. 支持版本管理
4. 详细的日志输出

使用方法：
    python scripts/db_migrate.py migrate  # 执行迁移
    python scripts/db_migrate.py rollback  # 回滚
    python scripts/db_migrate.py status    # 查看状态
    python scripts/db_migrate.py backup    # 备份数据库
"""

import os
import sys
import asyncio
import argparse
from datetime import datetime
from pathlib import Path

# 添加项目根目录到 Python 路径
sys.path.insert(0, str(Path(__file__).parent.parent))

from sqlalchemy import text, inspect
from sqlalchemy.ext.asyncio import create_async_engine
from core.config import settings
from utils.logger import logger


class DatabaseMigration:
    """数据库迁移管理器"""
    
    def __init__(self):
        self.engine = create_async_engine(
            settings.SQLALCHEMY_DATABASE_URI,
            echo=False
        )
        self.migration_dir = Path(__file__).parent.parent / "migrations"
        self.backup_dir = Path(__file__).parent.parent / "backups"
        
        # 确保目录存在
        self.migration_dir.mkdir(exist_ok=True)
        self.backup_dir.mkdir(exist_ok=True)
    
    async def execute_sql_file(self, sql_file: Path):
        """执行 SQL 文件"""
        logger.info(f"📄 执行 SQL 文件: {sql_file.name}")
        
        with open(sql_file, 'r', encoding='utf-8') as f:
            sql_content = f.read()
        
        # 按分号分割 SQL 语句
        statements = [s.strip() for s in sql_content.split(';') if s.strip()]
        
        async with self.engine.begin() as conn:
            for idx, statement in enumerate(statements, 1):
                # 跳过注释
                if statement.startswith('--') or statement.startswith('/*'):
                    continue
                
                try:
                    logger.debug(f"  执行语句 {idx}/{len(statements)}")
                    await conn.execute(text(statement))
                except Exception as e:
                    logger.error(f"❌ 执行失败: {statement[:100]}...")
                    raise e
        
        logger.info(f"✅ SQL 文件执行成功: {sql_file.name}")
    
    async def backup_database(self):
        """备份数据库"""
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        backup_file = self.backup_dir / f"kinit_backup_{timestamp}.sql"
        
        logger.info(f"💾 开始备份数据库...")
        
        # 使用 mysqldump 备份（需要 MySQL 客户端）
        db_config = {
            'host': settings.MYSQL_HOST,
            'port': settings.MYSQL_PORT,
            'user': settings.MYSQL_USER,
            'password': settings.MYSQL_PASSWORD,
            'database': settings.MYSQL_DATABASE
        }
        
        cmd = (
            f"mysqldump -h {db_config['host']} -P {db_config['port']} "
            f"-u {db_config['user']} -p{db_config['password']} "
            f"{db_config['database']} > {backup_file}"
        )
        
        try:
            os.system(cmd)
            logger.info(f"✅ 数据库备份完成: {backup_file}")
            return backup_file
        except Exception as e:
            logger.error(f"❌ 数据库备份失败: {e}")
            raise
    
    async def check_table_exists(self, table_name: str) -> bool:
        """检查表是否存在"""
        async with self.engine.connect() as conn:
            result = await conn.execute(text(
                f"SELECT COUNT(*) FROM information_schema.tables "
                f"WHERE table_schema = '{settings.MYSQL_DATABASE}' "
                f"AND table_name = '{table_name}'"
            ))
            count = result.scalar()
            return count > 0
    
    async def check_column_exists(self, table_name: str, column_name: str) -> bool:
        """检查列是否存在"""
        async with self.engine.connect() as conn:
            result = await conn.execute(text(
                f"SELECT COUNT(*) FROM information_schema.columns "
                f"WHERE table_schema = '{settings.MYSQL_DATABASE}' "
                f"AND table_name = '{table_name}' "
                f"AND column_name = '{column_name}'"
            ))
            count = result.scalar()
            return count > 0
    
    async def get_migration_status(self):
        """获取迁移状态"""
        logger.info("📊 检查数据库迁移状态...")
        
        # 检查关键表和字段
        checks = [
            # v2.0 新表
            ("message_agent_thoughts", None, "Agent 思考链表"),
            ("message_files", None, "消息文件表"),
            ("message_annotations", None, "消息注释表"),
            ("message_annotation_hit_histories", None, "注释命中历史表"),
            
            # v2.0 新字段
            ("conversations", "uuid", "对话 UUID"),
            ("conversations", "dialogue_count", "对话轮次"),
            ("messages", "uuid", "消息 UUID"),
            ("messages", "feedback_rating", "消息反馈评分"),
            ("messages", "agent_based", "是否基于 Agent"),
        ]
        
        status = []
        all_ok = True
        
        for check in checks:
            table_name = check[0]
            column_name = check[1]
            description = check[2]
            
            if column_name is None:
                # 检查表
                exists = await self.check_table_exists(table_name)
                status.append({
                    "item": f"表: {table_name}",
                    "description": description,
                    "exists": exists
                })
                if not exists:
                    all_ok = False
            else:
                # 检查字段
                exists = await self.check_column_exists(table_name, column_name)
                status.append({
                    "item": f"字段: {table_name}.{column_name}",
                    "description": description,
                    "exists": exists
                })
                if not exists:
                    all_ok = False
        
        return status, all_ok
    
    async def migrate(self):
        """执行数据库迁移"""
        logger.info("🚀 开始执行数据库迁移（v2.0）")
        logger.info("=" * 60)
        
        # 1. 检查当前状态
        logger.info("📊 步骤 1: 检查当前数据库状态")
        status, all_ok = await self.get_migration_status()
        
        if all_ok:
            logger.info("✅ 数据库已经是最新版本，无需迁移")
            return
        
        # 显示缺失的项
        missing_items = [s for s in status if not s['exists']]
        logger.warning(f"⚠️ 发现 {len(missing_items)} 个缺失项需要迁移:")
        for item in missing_items:
            logger.warning(f"  - {item['item']}: {item['description']}")
        
        # 2. 备份数据库
        logger.info("\n💾 步骤 2: 备份数据库")
        backup_file = await self.backup_database()
        
        # 3. 执行迁移脚本
        logger.info("\n📝 步骤 3: 执行迁移脚本")
        
        # 迁移脚本路径
        migration_scripts = [
            self.migration_dir / "v2.0_conversations.sql",
            self.migration_dir / "v2.0_messages.sql",
            self.migration_dir / "v2.0_new_tables.sql",
        ]
        
        # 如果迁移脚本不存在，使用完整脚本
        if not all(f.exists() for f in migration_scripts):
            logger.warning("⚠️ 未找到分步迁移脚本，尝试使用完整迁移脚本")
            complete_script = Path(__file__).parent.parent.parent / "kinit-docs" / "docs" / "03-SQL脚本" / "对话系统数据库迁移脚本.sql"
            
            if complete_script.exists():
                migration_scripts = [complete_script]
            else:
                logger.error("❌ 未找到迁移脚本，请检查文件路径")
                return
        
        try:
            for script in migration_scripts:
                if script.exists():
                    await self.execute_sql_file(script)
                else:
                    logger.warning(f"⚠️ 脚本不存在，跳过: {script.name}")
            
            # 4. 验证迁移
            logger.info("\n✅ 步骤 4: 验证迁移结果")
            status_after, all_ok_after = await self.get_migration_status()
            
            if all_ok_after:
                logger.info("🎉 数据库迁移成功！")
                logger.info(f"📦 备份文件: {backup_file}")
            else:
                missing_after = [s for s in status_after if not s['exists']]
                logger.error(f"❌ 迁移后仍有 {len(missing_after)} 个缺失项:")
                for item in missing_after:
                    logger.error(f"  - {item['item']}")
                logger.error("请检查迁移脚本或手动执行 SQL")
        
        except Exception as e:
            logger.error(f"❌ 迁移失败: {e}")
            logger.error(f"💡 你可以使用备份恢复: {backup_file}")
            raise
        
        logger.info("=" * 60)
    
    async def show_status(self):
        """显示迁移状态"""
        logger.info("📊 数据库迁移状态")
        logger.info("=" * 60)
        
        status, all_ok = await self.get_migration_status()
        
        for item in status:
            status_icon = "✅" if item['exists'] else "❌"
            logger.info(f"{status_icon} {item['item']:50s} {item['description']}")
        
        logger.info("=" * 60)
        
        if all_ok:
            logger.info("✅ 数据库版本: v2.0 (最新)")
        else:
            missing_count = len([s for s in status if not s['exists']])
            logger.warning(f"⚠️ 缺失 {missing_count} 个项，建议执行迁移")
    
    async def close(self):
        """关闭连接"""
        await self.engine.dispose()


async def main():
    """主函数"""
    parser = argparse.ArgumentParser(description="Kinit 数据库迁移工具")
    parser.add_argument(
        'action',
        choices=['migrate', 'status', 'backup', 'rollback'],
        help='操作类型'
    )
    
    args = parser.parse_args()
    
    migration = DatabaseMigration()
    
    try:
        if args.action == 'migrate':
            await migration.migrate()
        elif args.action == 'status':
            await migration.show_status()
        elif args.action == 'backup':
            await migration.backup_database()
        elif args.action == 'rollback':
            logger.warning("⚠️ 回滚功能需要手动从备份恢复")
            logger.info("请使用以下命令:")
            logger.info("mysql -u root -p kinit < backups/kinit_backup_YYYYMMDD_HHMMSS.sql")
    finally:
        await migration.close()


if __name__ == "__main__":
    asyncio.run(main())

