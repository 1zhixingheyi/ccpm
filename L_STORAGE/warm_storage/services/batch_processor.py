#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
File Version: v1.0
Created Date: 2025-08-28
Last Modified: 2025-08-28
Author: Claude-02 (WARM存储层专用开发者)
Purpose: ClickHouse批量处理服务
Dependencies: clickhouse-driver, asyncio, pandas
Status: Development

Description:
    ClickHouse批量数据处理服务，支持大规模数据批量插入、ETL处理、
    数据聚合和清理任务，目标处理性能>1M rows/sec。

Change History:
- v1.0 (2025-08-28): 初始版本，实现批量处理核心功能
"""

import asyncio
import logging
import time
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from datetime import datetime, timedelta
from enum import Enum
from typing import Any, AsyncIterator, Callable, Dict, List, Optional

import numpy as np
import pandas as pd

from L_STORAGE.exceptions.clickhouse_exceptions import ClickHouseBatchInsertError
from L_STORAGE.warm_storage.interfaces.batch_interface import IBatchProcessor
from L_STORAGE.warm_storage.models.aggregation_models import (
    AggregationStrategy,
    DailyAggregation,
    WeeklyAggregation,
)
from L_STORAGE.warm_storage.models.clickhouse_models import (
    ClickHouseBaseModel,
    MarketDataModel,
)
from L_STORAGE.warm_storage.services.clickhouse_service import ClickHouseService
from L_STORAGE.warm_storage.utils.clickhouse_utils import (
    optimize_query,
    validate_schema,
)
from L_STORAGE.warm_storage.utils.sql_generator import generate_insert_sql

logger = logging.getLogger(__name__)


class BatchStatusEnum(str, Enum):
    """批处理状态枚举"""

    PENDING = "pending"  # 等待处理
    RUNNING = "running"  # 正在处理
    COMPLETED = "completed"  # 处理完成
    FAILED = "failed"  # 处理失败
    CANCELLED = "cancelled"  # 已取消


@dataclass
class BatchJob:
    """批处理任务定义"""

    job_id: str
    job_type: str
    table_name: str
    data_source: str
    batch_size: int
    total_records: int
    status: BatchStatusEnum
    created_at: datetime
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None
    error_message: Optional[str] = None
    progress_percent: float = 0.0
    processed_records: int = 0


class BatchProcessor(IBatchProcessor):
    """
    ClickHouse批量数据处理器

    核心功能：
    - 大规模数据批量插入 (>1M rows/sec)
    - ETL数据转换和清洗
    - 定时聚合任务调度
    - 数据质量检查和修复
    - 并行处理和性能优化
    """

    def __init__(
        self,
        clickhouse_service: ClickHouseService,
        max_workers: int = 4,
        batch_size: int = 100000,
    ):
        """初始化批处理器"""
        self.ch_service = clickhouse_service
        self.max_workers = max_workers
        self.default_batch_size = batch_size
        self.executor = ThreadPoolExecutor(max_workers=max_workers)

        # 任务队列和状态
        self.job_queue: List[BatchJob] = []
        self.running_jobs: Dict[str, BatchJob] = {}
        self.completed_jobs: List[BatchJob] = []

        # 性能指标
        self.metrics = {
            "total_batches_processed": 0,
            "total_records_processed": 0,
            "avg_processing_rate": 0.0,  # records/second
            "failed_batches": 0,
            "avg_batch_time": 0.0,
            "peak_memory_usage": 0,
            "last_optimization": None,
        }

        # 调度器状态
        self._scheduler_running = False
        self._scheduler_task: Optional[asyncio.Task] = None

    async def initialize(self):
        """初始化批处理服务"""
        # 启动任务调度器
        await self.start_scheduler()
        logger.info("批量处理服务初始化成功")

    async def start_scheduler(self):
        """启动批处理任务调度器"""
        if self._scheduler_running:
            return

        self._scheduler_running = True
        self._scheduler_task = asyncio.create_task(self._job_scheduler())
        logger.info("批处理调度器已启动")

    async def stop_scheduler(self):
        """停止批处理调度器"""
        self._scheduler_running = False
        if self._scheduler_task:
            self._scheduler_task.cancel()
            try:
                await self._scheduler_task
            except asyncio.CancelledError:
                pass
        logger.info("批处理调度器已停止")

    async def _job_scheduler(self):
        """任务调度器主循环"""
        while self._scheduler_running:
            try:
                # 处理队列中的任务
                await self._process_pending_jobs()

                # 检查运行中任务状态
                await self._check_running_jobs()

                # 定时聚合任务
                await self._schedule_aggregation_jobs()

                # 等待下次调度
                await asyncio.sleep(10)

            except Exception as e:
                logger.error(f"任务调度器错误: {e}")
                await asyncio.sleep(30)

    # ===== IBatchProcessor接口实现 =====

    async def submit_batch_job(self, job_config: Dict[str, Any]) -> str:
        """提交批处理任务"""
        job_id = (
            f"batch_{datetime.now().strftime('%Y%m%d_%H%M%S')}_{len(self.job_queue)}"
        )

        job = BatchJob(
            job_id=job_id,
            job_type=job_config.get("type", "data_insert"),
            table_name=job_config.get("table", "market_data"),
            data_source=job_config.get("data_source", "unknown"),
            batch_size=job_config.get("batch_size", self.default_batch_size),
            total_records=job_config.get("total_records", 0),
            status=BatchStatusEnum.PENDING,
            created_at=datetime.now(),
        )

        self.job_queue.append(job)
        logger.info(f"批处理任务已提交: {job_id}")

        return job_id

    async def get_job_status(self, job_id: str) -> Optional[Dict[str, Any]]:
        """获取任务状态"""
        # 查找运行中的任务
        if job_id in self.running_jobs:
            job = self.running_jobs[job_id]
            return self._job_to_dict(job)

        # 查找队列中的任务
        for job in self.job_queue:
            if job.job_id == job_id:
                return self._job_to_dict(job)

        # 查找已完成的任务
        for job in self.completed_jobs:
            if job.job_id == job_id:
                return self._job_to_dict(job)

        return None

    async def cancel_job(self, job_id: str) -> bool:
        """取消批处理任务"""
        # 从队列中移除
        self.job_queue = [job for job in self.job_queue if job.job_id != job_id]

        # 取消运行中的任务
        if job_id in self.running_jobs:
            job = self.running_jobs[job_id]
            job.status = BatchStatusEnum.CANCELLED
            job.completed_at = datetime.now()

            # 移动到完成列表
            self.completed_jobs.append(job)
            del self.running_jobs[job_id]

            logger.info(f"批处理任务已取消: {job_id}")
            return True

        return False

    # ===== 批量插入功能 =====

    async def batch_insert_dataframe(
        self, df: pd.DataFrame, table_name: str, chunk_size: int = None
    ) -> Dict[str, Any]:
        """批量插入DataFrame数据"""
        chunk_size = chunk_size or self.default_batch_size
        start_time = time.time()

        try:
            total_records = len(df)
            processed_records = 0
            failed_records = 0

            # 分块处理
            for start_idx in range(0, total_records, chunk_size):
                end_idx = min(start_idx + chunk_size, total_records)
                chunk_df = df.iloc[start_idx:end_idx]

                try:
                    # 转换为字典列表
                    chunk_data = chunk_df.to_dict("records")

                    # 数据清理和验证
                    cleaned_data = self._clean_data(chunk_data)

                    # 生成插入SQL
                    insert_sql = generate_insert_sql(table_name, cleaned_data)

                    # 执行插入
                    await self.ch_service.async_client.execute(insert_sql)

                    processed_records += len(cleaned_data)

                    logger.debug(f"批量插入进度: {processed_records}/{total_records}")

                except Exception as e:
                    logger.error(f"批量插入块失败: {e}")
                    failed_records += len(chunk_df)

            # 更新性能指标
            operation_time = time.time() - start_time
            processing_rate = (
                processed_records / operation_time if operation_time > 0 else 0
            )

            self.metrics["total_batches_processed"] += 1
            self.metrics["total_records_processed"] += processed_records
            self.metrics["avg_processing_rate"] = (
                self.metrics["avg_processing_rate"] * 0.9 + processing_rate * 0.1
            )
            self.metrics["avg_batch_time"] = (
                self.metrics["avg_batch_time"] * 0.9 + operation_time * 0.1
            )

            return {
                "success": True,
                "total_records": total_records,
                "processed_records": processed_records,
                "failed_records": failed_records,
                "processing_time": operation_time,
                "processing_rate": processing_rate,
            }

        except Exception as e:
            logger.error(f"批量插入DataFrame失败: {e}")
            self.metrics["failed_batches"] += 1
            raise ClickHouseBatchInsertError(f"DataFrame插入失败: {e}") from e

    async def batch_insert_from_file(
        self, file_path: str, table_name: str, file_format: str = "csv"
    ) -> Dict[str, Any]:
        """从文件批量插入数据"""
        try:
            # 读取文件
            if file_format.lower() == "csv":
                df = pd.read_csv(file_path)
            elif file_format.lower() == "parquet":
                df = pd.read_parquet(file_path)
            elif file_format.lower() == "json":
                df = pd.read_json(file_path)
            else:
                raise ValueError(f"不支持的文件格式: {file_format}")

            return await self.batch_insert_dataframe(df, table_name)

        except Exception as e:
            logger.error(f"从文件批量插入失败: {e}")
            raise ClickHouseBatchInsertError(f"文件插入失败: {e}") from e

    # ===== ETL数据处理 =====

    async def etl_market_data(self, source_config: Dict[str, Any]) -> Dict[str, Any]:
        """ETL处理市场数据"""
        try:
            # Extract - 从源系统提取数据
            raw_data = await self._extract_data(source_config)

            # Transform - 数据转换和清理
            transformed_data = await self._transform_market_data(raw_data)

            # Load - 加载到ClickHouse
            load_result = await self._load_data(transformed_data, "market_data")

            return {
                "success": True,
                "extracted_records": len(raw_data),
                "transformed_records": len(transformed_data),
                "loaded_records": load_result.get("processed_records", 0),
                "processing_time": load_result.get("processing_time", 0),
            }

        except Exception as e:
            logger.error(f"ETL处理失败: {e}")
            raise ClickHouseBatchInsertError(f"ETL失败: {e}") from e

    async def _extract_data(self, config: Dict[str, Any]) -> List[Dict[str, Any]]:
        """数据提取"""
        source_type = config.get("source_type")

        if source_type == "database":
            # 从其他数据库提取
            return await self._extract_from_database(config)
        elif source_type == "api":
            # 从API提取
            return await self._extract_from_api(config)
        elif source_type == "file":
            # 从文件提取
            return await self._extract_from_file(config)
        else:
            raise ValueError(f"不支持的数据源类型: {source_type}")

    async def _transform_market_data(
        self, raw_data: List[Dict[str, Any]]
    ) -> List[Dict[str, Any]]:
        """转换市场数据"""
        transformed = []

        for record in raw_data:
            try:
                # 数据清理和验证
                cleaned_record = self._clean_market_record(record)

                # 计算衍生字段
                enhanced_record = self._enhance_market_record(cleaned_record)

                transformed.append(enhanced_record)

            except Exception as e:
                logger.warning(f"记录转换失败: {e}, 跳过记录: {record}")
                continue

        return transformed

    async def _load_data(
        self, data: List[Dict[str, Any]], table_name: str
    ) -> Dict[str, Any]:
        """加载数据到ClickHouse"""
        return await self.batch_insert_dataframe(pd.DataFrame(data), table_name)

    # ===== 聚合任务处理 =====

    async def create_daily_aggregations(
        self, target_date: datetime = None
    ) -> Dict[str, Any]:
        """创建日级聚合数据"""
        target_date = target_date or datetime.now() - timedelta(days=1)

        try:
            sql = f"""
            INSERT INTO daily_aggregation
            SELECT 
                symbol,
                toDate(timestamp) as trade_date,
                argMin(open_price, timestamp) as open_price,
                max(high_price) as high_price,
                min(low_price) as low_price,
                argMax(close_price, timestamp) as close_price,
                sum(volume) as volume,
                sum(amount) as amount,
                count() as trade_count,
                avg(close_price * volume) / avg(volume) as vwap,
                (argMax(close_price, timestamp) - argMin(open_price, timestamp)) / argMin(open_price, timestamp) * 100 as price_change_pct,
                sum(volume) / avg(sum(volume)) OVER (PARTITION BY symbol ORDER BY toDate(timestamp) ROWS 19 PRECEDING) as volume_ratio,
                now() as created_at,
                now() as updated_at
            FROM market_data
            WHERE toDate(timestamp) = '{target_date.date()}'
            GROUP BY symbol, toDate(timestamp)
            """

            await self.ch_service.async_client.execute(sql)

            # 统计结果
            count_sql = f"""
            SELECT count() as aggregated_count
            FROM daily_aggregation
            WHERE trade_date = '{target_date.date()}'
            """

            count_result = await self.ch_service.analytics_query(count_sql)
            aggregated_count = (
                count_result[0]["aggregated_count"] if count_result else 0
            )

            logger.info(
                f"日级聚合完成: {target_date.date()}, 聚合记录数: {aggregated_count}"
            )

            return {
                "success": True,
                "target_date": target_date.date().isoformat(),
                "aggregated_records": aggregated_count,
                "processing_time": time.time(),
            }

        except Exception as e:
            logger.error(f"日级聚合失败: {e}")
            raise ClickHouseBatchInsertError(f"日级聚合失败: {e}") from e

    async def create_weekly_aggregations(
        self, target_week: datetime = None
    ) -> Dict[str, Any]:
        """创建周级聚合数据"""
        target_week = target_week or datetime.now() - timedelta(weeks=1)

        try:
            sql = f"""
            INSERT INTO weekly_aggregation
            SELECT
                symbol,
                toStartOfWeek(trade_date) as week_start,
                addDays(toStartOfWeek(trade_date), 6) as week_end,
                toYear(trade_date) as year,
                toWeek(trade_date) as week_number,
                argMin(open_price, trade_date) as week_open,
                max(high_price) as week_high,
                min(low_price) as week_low,
                argMax(close_price, trade_date) as week_close,
                sum(volume) as total_volume,
                sum(amount) as total_amount,
                avg(volume) as avg_daily_volume,
                count(DISTINCT trade_date) as trading_days,
                (argMax(close_price, trade_date) - argMin(open_price, trade_date)) / argMin(open_price, trade_date) * 100 as week_return,
                stddev((close_price - lag(close_price) OVER (PARTITION BY symbol ORDER BY trade_date)) / lag(close_price) OVER (PARTITION BY symbol ORDER BY trade_date)) as week_volatility,
                now() as created_at,
                now() as updated_at
            FROM daily_aggregation
            WHERE toStartOfWeek(trade_date) = toStartOfWeek('{target_week.date()}')
            GROUP BY symbol, toStartOfWeek(trade_date)
            """

            await self.ch_service.async_client.execute(sql)

            return {
                "success": True,
                "target_week": target_week.date().isoformat(),
                "processing_time": time.time(),
            }

        except Exception as e:
            logger.error(f"周级聚合失败: {e}")
            raise ClickHouseBatchInsertError(f"周级聚合失败: {e}") from e

    async def create_monthly_aggregations(
        self, target_month: datetime = None
    ) -> Dict[str, Any]:
        """创建月级聚合数据"""
        target_month = target_month or datetime.now().replace(day=1) - timedelta(days=1)

        try:
            sql = f"""
            INSERT INTO monthly_aggregation
            SELECT
                symbol,
                toYear(trade_date) as year,
                toMonth(trade_date) as month,
                toStartOfMonth(trade_date) as month_start,
                toLastDayOfMonth(toStartOfMonth(trade_date)) as month_end,
                argMin(week_open, week_start) as month_open,
                max(week_high) as month_high,
                min(week_low) as month_low,
                argMax(week_close, week_end) as month_close,
                sum(total_volume) as total_volume,
                sum(total_amount) as total_amount,
                avg(avg_daily_volume) as avg_daily_volume,
                sum(trading_days) as trading_days,
                (argMax(week_close, week_end) - argMin(week_open, week_start)) / argMin(week_open, week_start) * 100 as month_return,
                avg(week_volatility) as month_volatility,
                now() as created_at,
                now() as updated_at
            FROM weekly_aggregation
            WHERE toStartOfMonth(week_start) = '{target_month.replace(day=1).date()}'
            GROUP BY symbol, toYear(trade_date), toMonth(trade_date)
            """

            await self.ch_service.async_client.execute(sql)

            return {
                "success": True,
                "target_month": target_month.strftime("%Y-%m"),
                "processing_time": time.time(),
            }

        except Exception as e:
            logger.error(f"月级聚合失败: {e}")
            raise ClickHouseBatchInsertError(f"月级聚合失败: {e}") from e

    # ===== 数据质量管理 =====

    async def validate_data_quality(
        self, table_name: str, check_date: datetime = None
    ) -> Dict[str, Any]:
        """验证数据质量"""
        check_date = check_date or datetime.now()

        try:
            # 数据完整性检查
            completeness_sql = f"""
            SELECT 
                symbol,
                count() as total_records,
                count(CASE WHEN close_price IS NULL THEN 1 END) as null_price_count,
                count(CASE WHEN volume IS NULL OR volume = 0 THEN 1 END) as null_volume_count,
                min(timestamp) as first_record,
                max(timestamp) as last_record
            FROM {table_name}
            WHERE toDate(timestamp) = '{check_date.date()}'
            GROUP BY symbol
            """

            completeness_result = await self.ch_service.analytics_query(
                completeness_sql
            )

            # 数据异常检查
            anomaly_sql = f"""
            SELECT 
                symbol,
                count(CASE WHEN (high_price - low_price) / low_price > 0.2 THEN 1 END) as high_volatility_count,
                count(CASE WHEN volume > avg(volume) * 10 THEN 1 END) as volume_spike_count,
                count(CASE WHEN close_price / lag(close_price) OVER (PARTITION BY symbol ORDER BY timestamp) > 1.11 OR 
                                 close_price / lag(close_price) OVER (PARTITION BY symbol ORDER BY timestamp) < 0.89 THEN 1 END) as price_jump_count
            FROM {table_name}
            WHERE toDate(timestamp) = '{check_date.date()}'
            GROUP BY symbol
            """

            anomaly_result = await self.ch_service.analytics_query(anomaly_sql)

            # 汇总质量报告
            quality_report = {
                "check_date": check_date.date().isoformat(),
                "table_name": table_name,
                "completeness_issues": [],
                "anomaly_issues": [],
                "overall_quality_score": 0.0,
            }

            # 分析完整性问题
            for record in completeness_result:
                if record["null_price_count"] > 0 or record["null_volume_count"] > 0:
                    quality_report["completeness_issues"].append(
                        {
                            "symbol": record["symbol"],
                            "null_prices": record["null_price_count"],
                            "null_volumes": record["null_volume_count"],
                        }
                    )

            # 分析异常问题
            for record in anomaly_result:
                if (
                    record["high_volatility_count"] > 0
                    or record["volume_spike_count"] > 0
                ):
                    quality_report["anomaly_issues"].append(
                        {
                            "symbol": record["symbol"],
                            "volatility_spikes": record["high_volatility_count"],
                            "volume_spikes": record["volume_spike_count"],
                            "price_jumps": record["price_jump_count"],
                        }
                    )

            # 计算总体质量评分
            total_issues = len(quality_report["completeness_issues"]) + len(
                quality_report["anomaly_issues"]
            )
            total_stocks = len(completeness_result)
            quality_score = max(0, 100 - (total_issues / max(total_stocks, 1)) * 100)
            quality_report["overall_quality_score"] = quality_score

            return quality_report

        except Exception as e:
            logger.error(f"数据质量检查失败: {e}")
            raise ClickHouseQueryError(f"质量检查失败: {e}") from e

    async def repair_data_anomalies(
        self, table_name: str, repair_config: Dict[str, Any]
    ) -> Dict[str, Any]:
        """修复数据异常"""
        try:
            # 识别需要修复的异常
            anomalies = await self._identify_anomalies(table_name, repair_config)

            # 修复异常数据
            repaired_count = 0
            for anomaly in anomalies:
                try:
                    await self._fix_single_anomaly(table_name, anomaly)
                    repaired_count += 1
                except Exception as e:
                    logger.warning(f"修复异常失败: {e}")

            return {
                "success": True,
                "total_anomalies": len(anomalies),
                "repaired_count": repaired_count,
                "repair_rate": repaired_count / max(len(anomalies), 1),
            }

        except Exception as e:
            logger.error(f"数据修复失败: {e}")
            raise ClickHouseBatchInsertError(f"数据修复失败: {e}") from e

    # ===== 内部工具方法 =====

    async def _process_pending_jobs(self):
        """处理待处理任务"""
        while self.job_queue and len(self.running_jobs) < self.max_workers:
            job = self.job_queue.pop(0)
            job.status = BatchStatusEnum.RUNNING
            job.started_at = datetime.now()

            self.running_jobs[job.job_id] = job

            # 异步执行任务
            asyncio.create_task(self._execute_job(job))

    async def _execute_job(self, job: BatchJob):
        """执行批处理任务"""
        try:
            if job.job_type == "data_insert":
                await self._execute_insert_job(job)
            elif job.job_type == "aggregation":
                await self._execute_aggregation_job(job)
            elif job.job_type == "data_cleanup":
                await self._execute_cleanup_job(job)
            else:
                raise ValueError(f"未知任务类型: {job.job_type}")

            job.status = BatchStatusEnum.COMPLETED
            job.completed_at = datetime.now()

        except Exception as e:
            job.status = BatchStatusEnum.FAILED
            job.error_message = str(e)
            job.completed_at = datetime.now()
            logger.error(f"任务执行失败 {job.job_id}: {e}")

        finally:
            # 移动到完成列表
            self.completed_jobs.append(job)
            if job.job_id in self.running_jobs:
                del self.running_jobs[job.job_id]

    async def _check_running_jobs(self):
        """检查运行中任务状态"""
        for job_id, job in list(self.running_jobs.items()):
            # 检查任务是否超时
            if job.started_at:
                runtime = datetime.now() - job.started_at
                if runtime.total_seconds() > 3600:  # 1小时超时
                    job.status = BatchStatusEnum.FAILED
                    job.error_message = "任务执行超时"
                    job.completed_at = datetime.now()

                    self.completed_jobs.append(job)
                    del self.running_jobs[job_id]

                    logger.warning(f"任务超时: {job_id}")

    async def _schedule_aggregation_jobs(self):
        """调度聚合任务"""
        now = datetime.now()

        # 每天2点执行日级聚合
        if now.hour == 2 and now.minute < 10:
            job_id = await self.submit_batch_job(
                {
                    "type": "aggregation",
                    "subtype": "daily",
                    "table": "daily_aggregation",
                }
            )
            logger.info(f"调度日级聚合任务: {job_id}")

        # 每周一4点执行周级聚合
        if now.weekday() == 0 and now.hour == 4 and now.minute < 10:
            job_id = await self.submit_batch_job(
                {
                    "type": "aggregation",
                    "subtype": "weekly",
                    "table": "weekly_aggregation",
                }
            )
            logger.info(f"调度周级聚合任务: {job_id}")

    def _clean_data(self, data: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """清理数据"""
        cleaned = []

        for record in data:
            try:
                # 移除空值和无效数据
                cleaned_record = {k: v for k, v in record.items() if v is not None}

                # 数据类型转换
                if "close_price" in cleaned_record:
                    cleaned_record["close_price"] = float(cleaned_record["close_price"])

                # 数据验证
                if self._validate_record(cleaned_record):
                    cleaned.append(cleaned_record)

            except Exception as e:
                logger.warning(f"数据清理失败: {e}")
                continue

        return cleaned

    def _validate_record(self, record: Dict[str, Any]) -> bool:
        """验证单条记录"""
        # 必需字段检查
        required_fields = ["symbol", "close_price", "timestamp"]
        for field in required_fields:
            if field not in record:
                return False

        # 价格合理性检查
        price = record.get("close_price", 0)
        if price <= 0 or price > 10000:  # 价格范围检查
            return False

        return True

    def _clean_market_record(self, record: Dict[str, Any]) -> Dict[str, Any]:
        """清理市场数据记录"""
        # 标准化股票代码
        if "symbol" in record:
            symbol = record["symbol"].upper()
            if len(symbol) == 6:  # 补充后缀
                symbol += ".SH" if symbol.startswith(("6", "9")) else ".SZ"
            record["symbol"] = symbol

        # 价格数据处理
        price_fields = ["open_price", "high_price", "low_price", "close_price"]
        for field in price_fields:
            if field in record and record[field] is not None:
                record[field] = round(float(record[field]), 3)

        return record

    def _enhance_market_record(self, record: Dict[str, Any]) -> Dict[str, Any]:
        """增强市场数据记录"""
        # 计算涨跌幅
        if "close_price" in record and "pre_close" in record:
            close_price = record["close_price"]
            pre_close = record.get("pre_close") or record.get("open_price")

            if pre_close and pre_close > 0:
                record["change_amount"] = close_price - pre_close
                record["change_rate"] = (close_price - pre_close) / pre_close * 100

        # 计算振幅
        if all(field in record for field in ["high_price", "low_price", "pre_close"]):
            high = record["high_price"]
            low = record["low_price"]
            pre_close = record["pre_close"]

            if pre_close > 0:
                record["amplitude"] = (high - low) / pre_close * 100

        # 添加分区键
        if "timestamp" in record:
            timestamp = record["timestamp"]
            if isinstance(timestamp, str):
                timestamp = datetime.fromisoformat(timestamp)
            record["partition_key"] = timestamp.strftime("%Y-%m")
            record["order_key"] = (
                f"{record['symbol']}_{timestamp.strftime('%Y%m%d_%H%M%S')}"
            )

        return record

    def _job_to_dict(self, job: BatchJob) -> Dict[str, Any]:
        """将任务转换为字典"""
        return {
            "job_id": job.job_id,
            "job_type": job.job_type,
            "status": job.status.value,
            "progress_percent": job.progress_percent,
            "processed_records": job.processed_records,
            "total_records": job.total_records,
            "created_at": job.created_at.isoformat(),
            "started_at": job.started_at.isoformat() if job.started_at else None,
            "completed_at": job.completed_at.isoformat() if job.completed_at else None,
            "error_message": job.error_message,
        }

    async def _execute_insert_job(self, job: BatchJob):
        """执行插入任务"""
        # 实现具体的插入逻辑
        logger.info(f"执行插入任务: {job.job_id}")

    async def _execute_aggregation_job(self, job: BatchJob):
        """执行聚合任务"""
        # 实现具体的聚合逻辑
        logger.info(f"执行聚合任务: {job.job_id}")

    async def _execute_cleanup_job(self, job: BatchJob):
        """执行清理任务"""
        # 实现具体的清理逻辑
        logger.info(f"执行清理任务: {job.job_id}")

    async def _identify_anomalies(
        self, table_name: str, config: Dict[str, Any]
    ) -> List[Dict[str, Any]]:
        """识别数据异常"""
        # 实现异常识别逻辑
        return []

    async def _fix_single_anomaly(self, table_name: str, anomaly: Dict[str, Any]):
        """修复单个异常"""
        try:
            anomaly_type = anomaly.get("type", "unknown")
            anomaly_data = anomaly.get("data", {})

            if anomaly_type == "duplicate_record":
                # 处理重复记录异常
                await self._fix_duplicate_record(table_name, anomaly_data)
            elif anomaly_type == "data_type_mismatch":
                # 处理数据类型不匹配异常
                await self._fix_data_type_mismatch(table_name, anomaly_data)
            elif anomaly_type == "missing_required_field":
                # 处理必需字段缺失异常
                await self._fix_missing_field(table_name, anomaly_data)
            elif anomaly_type == "constraint_violation":
                # 处理约束违反异常
                await self._fix_constraint_violation(table_name, anomaly_data)
            else:
                logger.warning(f"未知异常类型: {anomaly_type}, 表: {table_name}")

        except Exception as e:
            logger.error(f"修复异常失败: {e}, 表: {table_name}, 异常: {anomaly}")
            raise BatchProcessingError(f"异常修复失败: {e}") from e

    async def _fix_duplicate_record(self, table_name: str, data: Dict[str, Any]):
        """修复重复记录"""
        try:
            # 查找重复记录的主键
            primary_keys = data.get("primary_keys", [])
            if primary_keys:
                # 删除旧记录，保留最新的
                delete_sql = f"ALTER TABLE {table_name} DELETE WHERE "
                conditions = [f"{key} = '{data.get(key)}'" for key in primary_keys]
                delete_sql += " AND ".join(conditions)
                delete_sql += f" AND _timestamp < '{data.get('latest_timestamp')}'"

                await self.clickhouse_service.execute(delete_sql)
                logger.info(f"已修复重复记录: 表 {table_name}")
        except Exception as e:
            logger.error(f"修复重复记录失败: {e}")
            raise

    async def _fix_data_type_mismatch(self, table_name: str, data: Dict[str, Any]):
        """修复数据类型不匹配"""
        try:
            field_name = data.get("field_name")
            expected_type = data.get("expected_type")
            actual_value = data.get("actual_value")

            # 尝试类型转换
            if expected_type == "Float64" and isinstance(actual_value, str):
                converted_value = (
                    float(actual_value)
                    if actual_value.replace(".", "").isdigit()
                    else 0.0
                )
            elif expected_type == "Int64" and isinstance(actual_value, str):
                converted_value = (
                    int(float(actual_value))
                    if actual_value.replace(".", "").isdigit()
                    else 0
                )
            elif expected_type == "String":
                converted_value = str(actual_value)
            else:
                converted_value = actual_value

            # 更新记录
            update_sql = f"ALTER TABLE {table_name} UPDATE {field_name} = '{converted_value}' WHERE "
            conditions = [
                f"{key} = '{data.get(key)}'" for key in data.get("where_conditions", [])
            ]
            if conditions:
                update_sql += " AND ".join(conditions)
                await self.clickhouse_service.execute(update_sql)
                logger.info(f"已修复数据类型不匹配: 表 {table_name}, 字段 {field_name}")
        except Exception as e:
            logger.error(f"修复数据类型不匹配失败: {e}")
            raise

    async def _fix_missing_field(self, table_name: str, data: Dict[str, Any]):
        """修复缺失必需字段"""
        try:
            field_name = data.get("field_name")
            default_value = data.get("default_value", "")

            # 为缺失字段设置默认值
            update_sql = f"ALTER TABLE {table_name} UPDATE {field_name} = '{default_value}' WHERE {field_name} = '' OR {field_name} IS NULL"
            await self.clickhouse_service.execute(update_sql)
            logger.info(f"已修复缺失字段: 表 {table_name}, 字段 {field_name}")
        except Exception as e:
            logger.error(f"修复缺失字段失败: {e}")
            raise

    async def _fix_constraint_violation(self, table_name: str, data: Dict[str, Any]):
        """修复约束违反"""
        try:
            constraint_type = data.get("constraint_type")
            if constraint_type == "range_check":
                # 修复范围检查约束违反
                field_name = data.get("field_name")
                min_value = data.get("min_value", 0)
                max_value = data.get("max_value", float("inf"))

                # 将超出范围的值调整到合理范围内
                update_sql = f"""
                ALTER TABLE {table_name} UPDATE {field_name} = 
                    CASE 
                        WHEN {field_name} < {min_value} THEN {min_value}
                        WHEN {field_name} > {max_value} THEN {max_value}
                        ELSE {field_name}
                    END
                WHERE {field_name} < {min_value} OR {field_name} > {max_value}
                """
                await self.clickhouse_service.execute(update_sql)
                logger.info(f"已修复范围约束违反: 表 {table_name}, 字段 {field_name}")
        except Exception as e:
            logger.error(f"修复约束违反失败: {e}")
            raise

    async def _extract_from_database(
        self, config: Dict[str, Any]
    ) -> List[Dict[str, Any]]:
        """从数据库提取数据"""
        # 实现数据库提取逻辑
        return []

    async def _extract_from_api(self, config: Dict[str, Any]) -> List[Dict[str, Any]]:
        """从API提取数据"""
        # 实现API提取逻辑
        return []

    async def _extract_from_file(self, config: Dict[str, Any]) -> List[Dict[str, Any]]:
        """从文件提取数据"""
        file_path = config.get("file_path")
        if not file_path:
            raise ValueError("文件路径不能为空")

        # 根据文件类型读取
        if file_path.endswith(".csv"):
            df = pd.read_csv(file_path)
        elif file_path.endswith(".parquet"):
            df = pd.read_parquet(file_path)
        else:
            raise ValueError(f"不支持的文件格式: {file_path}")

        return df.to_dict("records")

    def get_processor_metrics(self) -> Dict[str, Any]:
        """获取批处理器性能指标"""
        return {
            **self.metrics,
            "queue_size": len(self.job_queue),
            "running_jobs": len(self.running_jobs),
            "completed_jobs": len(self.completed_jobs),
            "scheduler_running": self._scheduler_running,
            "service_type": "ClickHouse Batch Processor",
            "version": "1.0.0",
        }


__all__ = ["BatchProcessor"]
