#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Requirements Discovery Storage - 简化独立版本

提供需求存储的核心功能，支持SQLite数据库和JSON文件存储。
"""

import asyncio
import json
import sqlite3
from pathlib import Path
from typing import List, Dict, Any, Optional
from datetime import datetime
import logging
import aiosqlite

logger = logging.getLogger(__name__)


class RequirementStorage:
    """简化的需求存储管理器"""

    def __init__(self, database_url: str = "sqlite:///requirements.db", json_base_path: str = "./json_storage", **kwargs):
        """
        初始化存储管理器

        Args:
            database_url: SQLite数据库URL
            json_base_path: JSON文件存储基础路径
            **kwargs: 其他配置参数
        """
        # 解析database_url
        if database_url.startswith("sqlite:///"):
            self.db_path = database_url[10:]  # 移除 "sqlite:///"
        else:
            self.db_path = "requirements.db"

        self.json_base_path = Path(json_base_path)
        self.json_base_path.mkdir(parents=True, exist_ok=True)

        self.config = kwargs
        self._initialized = False

    async def initialize(self):
        """初始化存储系统"""
        if not self._initialized:
            await self._create_tables()
            self._initialized = True

    async def _create_tables(self):
        """创建数据库表"""
        create_sql = """
        CREATE TABLE IF NOT EXISTS requirements (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL,
            description TEXT NOT NULL,
            source TEXT,
            source_file TEXT,
            confidence REAL DEFAULT 0.0,
            priority TEXT DEFAULT 'medium',
            category TEXT DEFAULT 'functional',
            status TEXT DEFAULT 'discovered',
            tags TEXT, -- JSON格式存储
            metadata TEXT, -- JSON格式存储
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        );

        CREATE INDEX IF NOT EXISTS idx_requirements_status ON requirements(status);
        CREATE INDEX IF NOT EXISTS idx_requirements_priority ON requirements(priority);
        CREATE INDEX IF NOT EXISTS idx_requirements_category ON requirements(category);
        CREATE INDEX IF NOT EXISTS idx_requirements_source ON requirements(source);
        """

        async with aiosqlite.connect(self.db_path) as db:
            await db.executescript(create_sql)
            await db.commit()

    async def store_requirement(self, requirement_data: Dict[str, Any], metadata: Dict[str, Any] = None) -> Dict[str, Any]:
        """
        存储单个需求

        Args:
            requirement_data: 需求数据
            metadata: 可选的元数据

        Returns:
            存储结果
        """
        await self._ensure_initialized()

        try:
            # 准备数据
            tags = json.dumps(requirement_data.get('tags', []))
            req_metadata = json.dumps(requirement_data.get('metadata', metadata or {}))

            insert_sql = """
            INSERT INTO requirements (
                title, description, source, source_file, confidence,
                priority, category, status, tags, metadata
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """

            values = (
                requirement_data.get('title', ''),
                requirement_data.get('description', ''),
                requirement_data.get('source', 'manual'),
                requirement_data.get('source_file', ''),
                requirement_data.get('confidence', 0.0),
                requirement_data.get('priority', 'medium'),
                requirement_data.get('category', 'functional'),
                requirement_data.get('status', 'discovered'),
                tags,
                req_metadata
            )

            async with aiosqlite.connect(self.db_path) as db:
                cursor = await db.execute(insert_sql, values)
                await db.commit()
                requirement_id = cursor.lastrowid

                # 同时保存JSON文件
                await self._save_json_backup(requirement_id, requirement_data)

                return {
                    "success": True,
                    "requirement_id": requirement_id,
                    "message": "需求存储成功"
                }

        except Exception as e:
            logger.error(f"存储需求失败: {e}")
            return {
                "success": False,
                "error": str(e),
                "message": "需求存储失败"
            }

    async def get_requirement(self, requirement_id: int) -> Optional[Dict[str, Any]]:
        """
        获取单个需求

        Args:
            requirement_id: 需求ID

        Returns:
            需求数据，如果不存在返回None
        """
        await self._ensure_initialized()

        try:
            async with aiosqlite.connect(self.db_path) as db:
                db.row_factory = aiosqlite.Row
                cursor = await db.execute(
                    "SELECT * FROM requirements WHERE id = ?",
                    (requirement_id,)
                )
                row = await cursor.fetchone()

                if row:
                    return self._row_to_dict(row)
                return None

        except Exception as e:
            logger.error(f"获取需求失败: {e}")
            return None

    async def get_requirements(self, filters: Dict[str, Any] = None, limit: int = 100, offset: int = 0) -> Dict[str, Any]:
        """
        获取需求列表

        Args:
            filters: 过滤条件
            limit: 限制数量
            offset: 偏移量

        Returns:
            包含需求列表和统计信息的结果
        """
        await self._ensure_initialized()

        try:
            where_conditions = []
            params = []

            if filters:
                if 'status' in filters:
                    where_conditions.append("status = ?")
                    params.append(filters['status'])
                if 'priority' in filters:
                    where_conditions.append("priority = ?")
                    params.append(filters['priority'])
                if 'category' in filters:
                    where_conditions.append("category = ?")
                    params.append(filters['category'])
                if 'source' in filters:
                    where_conditions.append("source = ?")
                    params.append(filters['source'])

            where_clause = " WHERE " + " AND ".join(where_conditions) if where_conditions else ""

            # 查询数据
            query_sql = f"""
            SELECT * FROM requirements
            {where_clause}
            ORDER BY created_at DESC
            LIMIT ? OFFSET ?
            """
            params.extend([limit, offset])

            # 统计总数
            count_sql = f"SELECT COUNT(*) FROM requirements{where_clause}"
            count_params = params[:-2]  # 除了limit和offset

            async with aiosqlite.connect(self.db_path) as db:
                db.row_factory = aiosqlite.Row

                # 获取数据
                cursor = await db.execute(query_sql, params)
                rows = await cursor.fetchall()
                requirements = [self._row_to_dict(row) for row in rows]

                # 获取总数
                cursor = await db.execute(count_sql, count_params)
                total = await cursor.fetchone()
                total_count = total[0] if total else 0

                return {
                    "success": True,
                    "data": requirements,
                    "total": total_count,
                    "limit": limit,
                    "offset": offset
                }

        except Exception as e:
            logger.error(f"获取需求列表失败: {e}")
            return {
                "success": False,
                "data": [],
                "error": str(e)
            }

    async def search_requirements(self, query: str, filters: Dict[str, Any] = None) -> Dict[str, Any]:
        """
        搜索需求

        Args:
            query: 搜索查询
            filters: 可选的过滤条件

        Returns:
            搜索结果
        """
        await self._ensure_initialized()

        try:
            search_sql = """
            SELECT * FROM requirements
            WHERE (title LIKE ? OR description LIKE ?)
            ORDER BY
                CASE
                    WHEN title LIKE ? THEN 1
                    WHEN description LIKE ? THEN 2
                    ELSE 3
                END,
                created_at DESC
            LIMIT 50
            """

            search_term = f"%{query}%"
            params = [search_term, search_term, search_term, search_term]

            async with aiosqlite.connect(self.db_path) as db:
                db.row_factory = aiosqlite.Row
                cursor = await db.execute(search_sql, params)
                rows = await cursor.fetchall()
                requirements = [self._row_to_dict(row) for row in rows]

                return {
                    "success": True,
                    "data": requirements,
                    "query": query,
                    "total": len(requirements)
                }

        except Exception as e:
            logger.error(f"搜索需求失败: {e}")
            return {
                "success": False,
                "data": [],
                "error": str(e)
            }

    async def get_statistics(self) -> Dict[str, Any]:
        """获取统计信息"""
        await self._ensure_initialized()

        try:
            stats_sql = """
            SELECT
                COUNT(*) as total_requirements,
                COUNT(CASE WHEN status = 'discovered' THEN 1 END) as discovered,
                COUNT(CASE WHEN status = 'pending' THEN 1 END) as pending,
                COUNT(CASE WHEN status = 'approved' THEN 1 END) as approved,
                COUNT(CASE WHEN status = 'completed' THEN 1 END) as completed,
                COUNT(CASE WHEN priority = 'critical' THEN 1 END) as critical,
                COUNT(CASE WHEN priority = 'high' THEN 1 END) as high,
                COUNT(CASE WHEN priority = 'medium' THEN 1 END) as medium,
                COUNT(CASE WHEN priority = 'low' THEN 1 END) as low
            FROM requirements
            """

            async with aiosqlite.connect(self.db_path) as db:
                db.row_factory = aiosqlite.Row
                cursor = await db.execute(stats_sql)
                row = await cursor.fetchone()

                if row:
                    stats = dict(row)
                    return {
                        "success": True,
                        "data": {
                            "total_requirements": stats["total_requirements"],
                            "by_status": {
                                "discovered": stats["discovered"],
                                "pending": stats["pending"],
                                "approved": stats["approved"],
                                "completed": stats["completed"]
                            },
                            "by_priority": {
                                "critical": stats["critical"],
                                "high": stats["high"],
                                "medium": stats["medium"],
                                "low": stats["low"]
                            }
                        }
                    }

        except Exception as e:
            logger.error(f"获取统计信息失败: {e}")

        return {
            "success": False,
            "data": {"total_requirements": 0}
        }

    async def _save_json_backup(self, requirement_id: int, requirement_data: Dict[str, Any]):
        """保存JSON备份文件"""
        try:
            backup_file = self.json_base_path / f"requirement_{requirement_id}.json"
            backup_data = {
                "id": requirement_id,
                "timestamp": datetime.now().isoformat(),
                **requirement_data
            }

            backup_file.write_text(
                json.dumps(backup_data, ensure_ascii=False, indent=2),
                encoding='utf-8'
            )
        except Exception as e:
            logger.warning(f"保存JSON备份失败: {e}")

    def _row_to_dict(self, row) -> Dict[str, Any]:
        """将数据库行转换为字典"""
        data = dict(row)

        # 解析JSON字段
        if data.get('tags'):
            try:
                data['tags'] = json.loads(data['tags'])
            except:
                data['tags'] = []

        if data.get('metadata'):
            try:
                data['metadata'] = json.loads(data['metadata'])
            except:
                data['metadata'] = {}

        return data

    async def _ensure_initialized(self):
        """确保管理器已初始化"""
        if not self._initialized:
            await self.initialize()

    async def close(self):
        """关闭存储管理器"""
        # SQLite连接会自动关闭，这里只是接口兼容
        pass