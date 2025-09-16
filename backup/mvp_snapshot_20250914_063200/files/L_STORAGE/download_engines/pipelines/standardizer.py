#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
数据标准化管道 - AI友好的数据处理组件

设计目标:
- 将不同数据源的数据格式统一为标准格式
- 处理数据质量问题(缺失值、异常值、重复值)
- 支持数据类型转换和字段映射
- 便于AI理解和维护的管道式处理

核心职责:
✅ 字段名标准化 (不同数据源字段名映射)
✅ 数据类型转换 (日期、数值、字符串格式统一)
✅ 数据质量处理 (清洗、验证、修复)
✅ 业务逻辑应用 (计算衍生字段、业务规则)
"""

import logging
import time
from dataclasses import dataclass
from datetime import date, datetime
from enum import Enum
from typing import Any, Callable, Dict, List, Optional, Union

import numpy as np
import pandas as pd

logger = logging.getLogger(__name__)


class DataQualityLevel(Enum):
    """数据质量等级"""

    EXCELLENT = "excellent"  # 优秀 (>95%完整性)
    GOOD = "good"  # 良好 (85-95%完整性)
    FAIR = "fair"  # 一般 (70-85%完整性)
    POOR = "poor"  # 较差 (<70%完整性)


@dataclass
class StandardizationRule:
    """标准化规则"""

    source_field: str  # 源字段名
    target_field: str  # 目标字段名
    data_type: str  # 数据类型 ('string', 'int', 'float', 'date', 'datetime')
    transform_func: Optional[Callable] = None  # 转换函数
    default_value: Any = None  # 默认值
    required: bool = False  # 是否必需
    validation_rules: List[str] = None  # 验证规则


@dataclass
class QualityReport:
    """数据质量报告"""

    total_records: int  # 总记录数
    valid_records: int  # 有效记录数
    quality_level: DataQualityLevel  # 质量等级
    issues: List[str]  # 问题列表
    suggestions: List[str]  # 改进建议
    processing_time: float  # 处理时间
    metadata: Dict[str, Any]  # 元数据


class DataStandardizer:
    """
    数据标准化器 - AI友好的数据处理管道

    支持链式处理，每个步骤职责明确:
    1. 字段映射和重命名
    2. 数据类型转换
    3. 数据质量检查和清洗
    4. 业务规则应用
    5. 质量报告生成

    设计特点:
    - 管道式处理，步骤清晰
    - 可配置的处理规则
    - 完整的质量监控
    - 支持回滚和调试
    """

    def __init__(self, data_source: str = "unknown"):
        """
        初始化数据标准化器

        Args:
            data_source: 数据源名称
        """
        self.data_source = data_source
        self.logger = logging.getLogger(f"{__name__}.{data_source}")

        # 标准化规则配置
        self.standardization_rules: Dict[str, List[StandardizationRule]] = {}
        self._load_default_rules()

        # 质量检查配置
        self.quality_thresholds = {
            "min_completeness": 0.7,  # 最小完整性阈值
            "max_duplicate_rate": 0.05,  # 最大重复率
            "max_outlier_rate": 0.1,  # 最大异常值比率
        }

        # 处理历史记录
        self.processing_history: List[Dict[str, Any]] = []

    def _load_default_rules(self):
        """加载默认标准化规则"""

        # 股票基础信息标准化规则
        self.standardization_rules["stock_basic"] = [
            StandardizationRule("ts_code", "symbol", "string", required=True),
            StandardizationRule("symbol", "symbol", "string", required=True),
            StandardizationRule("name", "name", "string", required=True),
            StandardizationRule("area", "area", "string", default_value="未知"),
            StandardizationRule("industry", "industry", "string", default_value="其他"),
            StandardizationRule("list_date", "list_date", "date"),
            StandardizationRule("market", "market", "string", default_value="主板"),
        ]

        # 股票日线数据标准化规则
        self.standardization_rules["stock_daily"] = [
            StandardizationRule("ts_code", "symbol", "string", required=True),
            StandardizationRule("symbol", "symbol", "string", required=True),
            StandardizationRule("trade_date", "date", "date", required=True),
            StandardizationRule("date", "date", "date", required=True),
            StandardizationRule("open", "open_price", "float", required=True),
            StandardizationRule("high", "high_price", "float", required=True),
            StandardizationRule("low", "low_price", "float", required=True),
            StandardizationRule("close", "close_price", "float", required=True),
            StandardizationRule("vol", "volume", "float", default_value=0),
            StandardizationRule("volume", "volume", "float", default_value=0),
            StandardizationRule("amount", "amount", "float", default_value=0),
        ]

        # 实时行情数据标准化规则
        self.standardization_rules["stock_realtime"] = [
            StandardizationRule("symbol", "symbol", "string", required=True),
            StandardizationRule("name", "name", "string", required=True),
            StandardizationRule("price", "current_price", "float", required=True),
            StandardizationRule("change", "change_amount", "float", default_value=0),
            StandardizationRule("pct_chg", "change_percent", "float", default_value=0),
            StandardizationRule("volume", "volume", "float", default_value=0),
            StandardizationRule("amount", "amount", "float", default_value=0),
            StandardizationRule("timestamp", "update_time", "datetime"),
        ]

        # 交易日历数据标准化规则（最小可用）
        self.standardization_rules["trade_calendar"] = [
            StandardizationRule("date", "date", "date", required=True),
            StandardizationRule("is_open", "is_open", "int", default_value=1),
            # 常见变体字段
            StandardizationRule("cal_date", "date", "date"),
            StandardizationRule("open", "is_open", "int"),
        ]

        # 行业信息标准化规则（最小可用）
        self.standardization_rules["stock_industry"] = [
            StandardizationRule("ts_code", "symbol", "string"),
            StandardizationRule("symbol", "symbol", "string"),
            StandardizationRule("name", "name", "string"),
            StandardizationRule("industry", "industry", "string"),
            StandardizationRule("level", "level", "string"),
            StandardizationRule("update_time", "update_time", "datetime"),
        ]

    async def standardize_data(
        self,
        data: pd.DataFrame,
        interface_name: str,
        custom_rules: Optional[List[StandardizationRule]] = None,
    ) -> tuple[pd.DataFrame, QualityReport]:
        """
        标准化数据 - 主要处理入口

        Args:
            data: 原始数据
            interface_name: 接口名称
            custom_rules: 自定义规则

        Returns:
            tuple: (标准化后的数据, 质量报告)
        """
        start_time = datetime.now()

        try:
            self.logger.info(f"开始标准化数据: {interface_name}, 记录数: {len(data)}")

            # 1. 选择标准化规则
            rules = custom_rules or self.standardization_rules.get(interface_name, [])
            if not rules:
                self.logger.warning(
                    f"接口 {interface_name} 没有找到标准化规则，使用通用规则"
                )
                rules = self._generate_generic_rules(data)

            # 2. 字段映射和重命名
            mapped_data = self._apply_field_mapping(data, rules)

            # 3. 数据类型转换
            typed_data = self._apply_type_conversion(mapped_data, rules)

            # 4. 数据质量清洗
            cleaned_data = self._apply_data_cleaning(typed_data, rules)

            # 5. 业务规则应用
            final_data = self._apply_business_rules(cleaned_data, interface_name)

            # 6. 生成质量报告
            processing_time = (datetime.now() - start_time).total_seconds()
            quality_report = self._generate_quality_report(
                data, final_data, processing_time
            )

            # 7. 记录处理历史
            self._record_processing_history(
                interface_name, len(data), len(final_data), quality_report
            )

            self.logger.info(
                f"数据标准化完成: {interface_name}, "
                f"原始记录: {len(data)}, 最终记录: {len(final_data)}, "
                f"质量等级: {quality_report.quality_level.value}"
            )

            return final_data, quality_report

        except Exception as e:
            self.logger.error(f"数据标准化失败: {e}")
            # 返回原始数据和错误报告
            error_report = QualityReport(
                total_records=len(data),
                valid_records=0,
                quality_level=DataQualityLevel.POOR,
                issues=[f"标准化处理失败: {str(e)}"],
                suggestions=["检查数据格式和标准化规则"],
                processing_time=(datetime.now() - start_time).total_seconds(),
                metadata={"error": True, "interface_name": interface_name},
            )
            return data, error_report

    def _apply_field_mapping(
        self, data: pd.DataFrame, rules: List[StandardizationRule]
    ) -> pd.DataFrame:
        """应用字段映射"""
        try:
            mapped_data = data.copy()

            # 创建字段映射字典
            field_mapping = {}
            for rule in rules:
                if rule.source_field in data.columns:
                    field_mapping[rule.source_field] = rule.target_field

            # 重命名字段
            if field_mapping:
                mapped_data = mapped_data.rename(columns=field_mapping)
                self.logger.debug(f"字段映射完成: {field_mapping}")

            return mapped_data

        except Exception as e:
            self.logger.error(f"字段映射失败: {e}")
            return data

    def _apply_type_conversion(
        self, data: pd.DataFrame, rules: List[StandardizationRule]
    ) -> pd.DataFrame:
        """应用数据类型转换"""
        try:
            converted_data = data.copy()

            for rule in rules:
                if rule.target_field not in converted_data.columns:
                    continue

                try:
                    if rule.data_type == "float":
                        converted_data[rule.target_field] = pd.to_numeric(
                            converted_data[rule.target_field], errors="coerce"
                        )
                    elif rule.data_type == "int":
                        converted_data[rule.target_field] = pd.to_numeric(
                            converted_data[rule.target_field],
                            errors="coerce",
                            downcast="integer",
                        )
                    elif rule.data_type == "date":
                        converted_data[rule.target_field] = pd.to_datetime(
                            converted_data[rule.target_field], errors="coerce"
                        ).dt.date
                    elif rule.data_type == "datetime":
                        converted_data[rule.target_field] = pd.to_datetime(
                            converted_data[rule.target_field], errors="coerce"
                        )
                    elif rule.data_type == "string":
                        converted_data[rule.target_field] = converted_data[
                            rule.target_field
                        ].astype(str)

                except Exception as e:
                    self.logger.warning(f"字段 {rule.target_field} 类型转换失败: {e}")

            return converted_data

        except Exception as e:
            self.logger.error(f"数据类型转换失败: {e}")
            return data

    def _apply_data_cleaning(
        self, data: pd.DataFrame, rules: List[StandardizationRule]
    ) -> pd.DataFrame:
        """应用数据清洗"""
        try:
            cleaned_data = data.copy()

            # 处理缺失值
            for rule in rules:
                if rule.target_field not in cleaned_data.columns:
                    continue

                # 应用默认值
                if rule.default_value is not None:
                    cleaned_data[rule.target_field] = cleaned_data[
                        rule.target_field
                    ].fillna(rule.default_value)

                # 删除必需字段为空的行
                if rule.required:
                    cleaned_data = cleaned_data.dropna(subset=[rule.target_field])

            # 去除重复行
            original_count = len(cleaned_data)
            cleaned_data = cleaned_data.drop_duplicates()
            duplicate_count = original_count - len(cleaned_data)

            if duplicate_count > 0:
                self.logger.info(f"去除重复行: {duplicate_count} 条")

            return cleaned_data

        except Exception as e:
            self.logger.error(f"数据清洗失败: {e}")
            return data

    def _apply_business_rules(
        self, data: pd.DataFrame, interface_name: str
    ) -> pd.DataFrame:
        """应用业务规则"""
        try:
            processed_data = data.copy()

            # 根据接口类型应用特定业务规则
            if interface_name == "stock_daily":
                # 计算价格涨跌幅
                if all(
                    col in processed_data.columns
                    for col in ["open_price", "close_price"]
                ):
                    processed_data["daily_return"] = (
                        (processed_data["close_price"] - processed_data["open_price"])
                        / processed_data["open_price"]
                        * 100
                    ).round(2)

                # 计算价格波动幅度
                if all(
                    col in processed_data.columns
                    for col in ["high_price", "low_price", "open_price"]
                ):
                    processed_data["volatility"] = (
                        (processed_data["high_price"] - processed_data["low_price"])
                        / processed_data["open_price"]
                        * 100
                    ).round(2)

            elif interface_name == "stock_realtime":
                # 添加数据更新时间戳
                if "update_time" not in processed_data.columns:
                    processed_data["update_time"] = datetime.now()

                # 计算市值相关指标(如果有价格和股本数据)
                # 这里可以添加更多实时数据的业务逻辑
                pass

            return processed_data

        except Exception as e:
            self.logger.error(f"业务规则应用失败: {e}")
            return data

    def _generate_quality_report(
        self,
        original_data: pd.DataFrame,
        processed_data: pd.DataFrame,
        processing_time: float,
    ) -> QualityReport:
        """生成数据质量报告"""
        try:
            total_records = len(original_data)
            valid_records = len(processed_data)

            # 计算完整性
            completeness = valid_records / total_records if total_records > 0 else 0

            # 判断质量等级
            if completeness >= 0.95:
                quality_level = DataQualityLevel.EXCELLENT
            elif completeness >= 0.85:
                quality_level = DataQualityLevel.GOOD
            elif completeness >= 0.70:
                quality_level = DataQualityLevel.FAIR
            else:
                quality_level = DataQualityLevel.POOR

            # 收集问题和建议
            issues = []
            suggestions = []

            data_loss_rate = (
                (total_records - valid_records) / total_records
                if total_records > 0
                else 0
            )
            if data_loss_rate > 0.1:
                issues.append(f"数据丢失率过高: {data_loss_rate:.1%}")
                suggestions.append("检查数据源质量和标准化规则")

            if processing_time > 10:
                issues.append(f"处理时间过长: {processing_time:.2f}秒")
                suggestions.append("优化数据处理算法或增加并发处理")

            # 检查关键字段缺失
            missing_data_info = processed_data.isnull().sum()
            high_missing_fields = missing_data_info[
                missing_data_info > len(processed_data) * 0.3
            ].index.tolist()
            if high_missing_fields:
                issues.append(f"关键字段缺失过多: {high_missing_fields}")
                suggestions.append("检查数据源接口或增加数据补全逻辑")

            return QualityReport(
                total_records=total_records,
                valid_records=valid_records,
                quality_level=quality_level,
                issues=issues,
                suggestions=suggestions,
                processing_time=processing_time,
                metadata={
                    "completeness": completeness,
                    "data_loss_rate": data_loss_rate,
                    "processing_timestamp": datetime.now().isoformat(),
                },
            )

        except Exception as e:
            self.logger.error(f"生成质量报告失败: {e}")
            return QualityReport(
                total_records=len(original_data),
                valid_records=0,
                quality_level=DataQualityLevel.POOR,
                issues=[f"质量报告生成失败: {str(e)}"],
                suggestions=["检查数据处理流程"],
                processing_time=processing_time,
                metadata={"error": True},
            )

    def _generate_generic_rules(self, data: pd.DataFrame) -> List[StandardizationRule]:
        """生成通用标准化规则"""
        rules = []

        for column in data.columns:
            # 根据列名和数据类型推断规则
            if column.lower() in ["symbol", "code", "ts_code"]:
                rules.append(
                    StandardizationRule(column, "symbol", "string", required=True)
                )
            elif column.lower() in ["name", "stock_name"]:
                rules.append(StandardizationRule(column, "name", "string"))
            elif "date" in column.lower():
                rules.append(StandardizationRule(column, column.lower(), "date"))
            elif "time" in column.lower():
                rules.append(StandardizationRule(column, column.lower(), "datetime"))
            elif data[column].dtype in ["float64", "int64"]:
                rules.append(StandardizationRule(column, column.lower(), "float"))
            else:
                rules.append(StandardizationRule(column, column.lower(), "string"))

        return rules

    def _record_processing_history(
        self,
        interface_name: str,
        original_count: int,
        final_count: int,
        quality_report: QualityReport,
    ):
        """记录处理历史"""
        history_record = {
            "timestamp": datetime.now().isoformat(),
            "interface_name": interface_name,
            "data_source": self.data_source,
            "original_count": original_count,
            "final_count": final_count,
            "quality_level": quality_report.quality_level.value,
            "processing_time": quality_report.processing_time,
            "issues_count": len(quality_report.issues),
        }

        self.processing_history.append(history_record)

        # 保持历史记录在合理范围内
        if len(self.processing_history) > 100:
            self.processing_history = self.processing_history[-50:]

    def get_processing_statistics(self) -> Dict[str, Any]:
        """获取处理统计信息"""
        if not self.processing_history:
            return {"message": "暂无处理历史记录"}

        recent_records = self.processing_history[-10:]  # 最近10条记录

        return {
            "total_processed": len(self.processing_history),
            "recent_average_time": np.mean(
                [r["processing_time"] for r in recent_records]
            ),
            "recent_average_completeness": np.mean(
                [
                    (
                        r["final_count"] / r["original_count"]
                        if r["original_count"] > 0
                        else 0
                    )
                    for r in recent_records
                ]
            ),
            "quality_distribution": {
                level.value: sum(
                    1 for r in recent_records if r["quality_level"] == level.value
                )
                for level in DataQualityLevel
            },
            "most_processed_interfaces": {},  # 可以添加更多统计信息
        }


# AI友好的便捷函数
async def standardize_stock_data(
    data: pd.DataFrame, interface_name: str, data_source: str = "unknown"
) -> tuple[pd.DataFrame, QualityReport]:
    """
    标准化股票数据 - AI便捷使用函数

    Args:
        data: 原始股票数据
        interface_name: 接口名称
        data_source: 数据源名称

    Returns:
        tuple: (标准化数据, 质量报告)
    """
    standardizer = DataStandardizer(data_source)
    return await standardizer.standardize_data(data, interface_name)


def create_custom_rule(
    source_field: str, target_field: str, data_type: str, **kwargs
) -> StandardizationRule:
    """
    创建自定义标准化规则 - AI便捷函数

    Args:
        source_field: 源字段名
        target_field: 目标字段名
        data_type: 数据类型
        **kwargs: 其他参数

    Returns:
        StandardizationRule: 标准化规则
    """
    return StandardizationRule(
        source_field=source_field,
        target_field=target_field,
        data_type=data_type,
        **kwargs,
    )


# AI使用指南
"""
🤖 AI使用指南:

1. 标准化数据:
   >>> standardizer = DataStandardizer("akshare")
   >>> clean_data, report = await standardizer.standardize_data(raw_data, "stock_basic")
   >>> print(f"质量等级: {report.quality_level.value}")

2. 使用便捷函数:
   >>> clean_data, report = await standardize_stock_data(raw_data, "stock_daily", "tushare")
   >>> print(f"处理完成: {report.valid_records}/{report.total_records} 条记录")

3. 自定义规则:
   >>> rule = create_custom_rule("old_name", "new_name", "float", required=True)
   >>> clean_data, report = await standardizer.standardize_data(raw_data, "custom", [rule])

4. 查看处理统计:
   >>> stats = standardizer.get_processing_statistics()
   >>> print(f"平均处理时间: {stats['recent_average_time']:.2f}秒")

设计优势:
- 管道式处理: 步骤清晰，便于理解和调试
- 质量监控: 完整的数据质量评估和报告
- 配置灵活: 支持自定义规则和业务逻辑
- 错误处理: 完善的异常处理和降级策略
- 性能统计: 详细的处理历史和性能分析
"""
