#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
File Version: v1.0
Created Date: 2025-08-28
Last Modified: 2025-08-28
Author: Claude-02 (WARM存储层专用开发者)
Purpose: ClickHouse批处理接口定义
Dependencies: abc, typing, pandas
Status: Development

Description:
    定义ClickHouse批处理服务的标准接口，包括批量插入、ETL处理、
    数据聚合、质量检查等功能接口。

Change History:
- v1.0 (2025-08-28): 初始版本，定义批处理接口
"""

from abc import ABC, abstractmethod
from datetime import datetime
from typing import Any, AsyncIterator, Dict, List, Optional

import pandas as pd


class IBatchProcessor(ABC):
    """
    ClickHouse批处理器接口

    定义WARM存储层批处理服务的标准接口：
    - 批量数据插入和处理
    - ETL数据转换和清洗
    - 定时聚合任务调度
    - 数据质量检查和修复
    """

    @abstractmethod
    async def initialize(self):
        """初始化批处理服务"""
        pass

    # ===== 任务管理接口 =====

    @abstractmethod
    async def submit_batch_job(self, job_config: Dict[str, Any]) -> str:
        """
        提交批处理任务

        Args:
            job_config: 任务配置
                - type: 任务类型 ('data_insert', 'aggregation', 'data_cleanup')
                - table: 目标表名
                - data_source: 数据源配置
                - batch_size: 批处理大小
                - priority: 任务优先级

        Returns:
            任务ID
        """
        pass

    @abstractmethod
    async def get_job_status(self, job_id: str) -> Optional[Dict[str, Any]]:
        """
        获取任务状态

        Args:
            job_id: 任务ID

        Returns:
            任务状态信息字典，包括进度、状态、错误信息等
        """
        pass

    @abstractmethod
    async def cancel_job(self, job_id: str) -> bool:
        """
        取消批处理任务

        Args:
            job_id: 任务ID

        Returns:
            取消是否成功
        """
        pass

    # ===== 批量插入接口 =====

    @abstractmethod
    async def batch_insert_dataframe(
        self, df: pd.DataFrame, table_name: str, chunk_size: int = None
    ) -> Dict[str, Any]:
        """
        批量插入DataFrame数据

        Args:
            df: pandas DataFrame数据
            table_name: 目标表名
            chunk_size: 分块大小

        Returns:
            插入结果统计信息
        """
        pass

    @abstractmethod
    async def batch_insert_from_file(
        self, file_path: str, table_name: str, file_format: str = "csv"
    ) -> Dict[str, Any]:
        """
        从文件批量插入数据

        Args:
            file_path: 文件路径
            table_name: 目标表名
            file_format: 文件格式 ('csv', 'parquet', 'json')

        Returns:
            插入结果统计信息
        """
        pass

    # ===== ETL处理接口 =====

    @abstractmethod
    async def etl_market_data(self, source_config: Dict[str, Any]) -> Dict[str, Any]:
        """
        ETL处理市场数据

        Args:
            source_config: 数据源配置
                - source_type: 数据源类型 ('database', 'api', 'file')
                - connection_config: 连接配置
                - extraction_config: 提取配置
                - transformation_rules: 转换规则

        Returns:
            ETL处理结果统计
        """
        pass

    # ===== 聚合处理接口 =====

    @abstractmethod
    async def create_daily_aggregations(
        self, target_date: datetime = None
    ) -> Dict[str, Any]:
        """
        创建日级聚合数据

        Args:
            target_date: 目标日期，默认昨天

        Returns:
            聚合处理结果
        """
        pass

    @abstractmethod
    async def create_weekly_aggregations(
        self, target_week: datetime = None
    ) -> Dict[str, Any]:
        """
        创建周级聚合数据

        Args:
            target_week: 目标周，默认上周

        Returns:
            聚合处理结果
        """
        pass

    @abstractmethod
    async def create_monthly_aggregations(
        self, target_month: datetime = None
    ) -> Dict[str, Any]:
        """
        创建月级聚合数据

        Args:
            target_month: 目标月份，默认上月

        Returns:
            聚合处理结果
        """
        pass

    # ===== 数据质量管理接口 =====

    @abstractmethod
    async def validate_data_quality(
        self, table_name: str, check_date: datetime = None
    ) -> Dict[str, Any]:
        """
        验证数据质量

        Args:
            table_name: 表名
            check_date: 检查日期

        Returns:
            数据质量报告
        """
        pass

    @abstractmethod
    async def repair_data_anomalies(
        self, table_name: str, repair_config: Dict[str, Any]
    ) -> Dict[str, Any]:
        """
        修复数据异常

        Args:
            table_name: 表名
            repair_config: 修复配置
                - anomaly_types: 异常类型列表
                - repair_strategy: 修复策略
                - backup_before_repair: 是否备份

        Returns:
            修复结果统计
        """
        pass

    # ===== 性能监控接口 =====

    @abstractmethod
    def get_processor_metrics(self) -> Dict[str, Any]:
        """
        获取批处理器性能指标

        Returns:
            性能指标字典，包括处理速度、成功率、资源使用等
        """
        pass


class IDataValidator(ABC):
    """数据验证接口"""

    @abstractmethod
    async def validate_schema_compliance(
        self, data: List[Dict[str, Any]], table_schema: Dict[str, Any]
    ) -> Dict[str, Any]:
        """验证数据模式合规性"""
        pass

    @abstractmethod
    async def detect_data_anomalies(
        self, table_name: str, detection_rules: List[Dict[str, Any]]
    ) -> List[Dict[str, Any]]:
        """检测数据异常"""
        pass

    @abstractmethod
    async def calculate_data_quality_score(
        self, table_name: str, check_config: Dict[str, Any]
    ) -> float:
        """计算数据质量分数"""
        pass


class IDataCleaner(ABC):
    """数据清理接口"""

    @abstractmethod
    async def remove_duplicates(
        self, table_name: str, dedup_config: Dict[str, Any]
    ) -> Dict[str, Any]:
        """移除重复数据"""
        pass

    @abstractmethod
    async def fill_missing_values(
        self, table_name: str, fill_config: Dict[str, Any]
    ) -> Dict[str, Any]:
        """填充缺失值"""
        pass

    @abstractmethod
    async def normalize_data_formats(
        self, table_name: str, normalization_rules: List[Dict[str, Any]]
    ) -> Dict[str, Any]:
        """标准化数据格式"""
        pass


class IAggregationScheduler(ABC):
    """聚合任务调度器接口"""

    @abstractmethod
    async def start_scheduler(self):
        """启动调度器"""
        pass

    @abstractmethod
    async def stop_scheduler(self):
        """停止调度器"""
        pass

    @abstractmethod
    async def add_scheduled_task(self, task_config: Dict[str, Any]) -> str:
        """
        添加定时任务

        Args:
            task_config: 任务配置
                - name: 任务名称
                - schedule: 调度表达式 (cron格式)
                - task_type: 任务类型
                - task_params: 任务参数

        Returns:
            任务ID
        """
        pass

    @abstractmethod
    async def remove_scheduled_task(self, task_id: str) -> bool:
        """移除定时任务"""
        pass

    @abstractmethod
    async def get_scheduled_tasks(self) -> List[Dict[str, Any]]:
        """获取所有定时任务"""
        pass


class IDataLifecycleManager(ABC):
    """数据生命周期管理接口"""

    @abstractmethod
    async def archive_old_data(
        self, table_name: str, retention_config: Dict[str, Any]
    ) -> Dict[str, Any]:
        """归档旧数据"""
        pass

    @abstractmethod
    async def delete_expired_data(
        self, table_name: str, expiry_rules: List[Dict[str, Any]]
    ) -> Dict[str, Any]:
        """删除过期数据"""
        pass

    @abstractmethod
    async def compress_data(
        self, table_name: str, compression_config: Dict[str, Any]
    ) -> Dict[str, Any]:
        """压缩数据"""
        pass

    @abstractmethod
    async def migrate_data_to_cold_storage(
        self, migration_config: Dict[str, Any]
    ) -> Dict[str, Any]:
        """迁移数据到冷存储"""
        pass


__all__ = [
    "IBatchProcessor",
    "IDataValidator",
    "IDataCleaner",
    "IAggregationScheduler",
    "IDataLifecycleManager",
]
