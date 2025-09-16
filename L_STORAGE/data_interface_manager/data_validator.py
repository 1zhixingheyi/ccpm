"""
数据验证器
对从各数据源下载的数据进行质量验证和完整性检查
确保存储的数据符合业务规则和数据质量标准
"""

import logging
import time
from datetime import date, datetime
from typing import Any, Dict, List, Optional, Tuple

import numpy as np
import pandas as pd


class DataValidator:
    """
    数据验证器
    对下载的数据进行多维度质量验证
    """

    def __init__(self):
        self.logger = logging.getLogger(__name__)

        # 验证规则配置
        self.validation_rules = self._init_validation_rules()

        # 数据质量阈值
        self.quality_thresholds = {
            "completeness_min": 0.85,  # 完整性最低85%
            "accuracy_min": 0.90,  # 准确性最低90%
            "consistency_min": 0.95,  # 一致性最低95%
            "timeliness_max_delay": 3600,  # 时效性最大延迟1小时
        }

    def _init_validation_rules(self) -> Dict[str, Dict[str, Any]]:
        """初始化验证规则"""
        return {
            # 股票K线数据验证规则
            "kline_data": {
                "required_fields": [
                    "trade_date",
                    "ts_code",
                    "open",
                    "high",
                    "low",
                    "close",
                    "volume",
                ],
                "field_types": {
                    "trade_date": [date, str],
                    "ts_code": str,
                    "open": [int, float],
                    "high": [int, float],
                    "low": [int, float],
                    "close": [int, float],
                    "volume": [int, float],
                },
                "business_rules": {
                    "high_gte_open": True,  # 最高价 >= 开盘价
                    "high_gte_close": True,  # 最高价 >= 收盘价
                    "low_lte_open": True,  # 最低价 <= 开盘价
                    "low_lte_close": True,  # 最低价 <= 收盘价
                    "high_gte_low": True,  # 最高价 >= 最低价
                    "volume_positive": True,  # 成交量 > 0
                    "price_positive": True,  # 价格 > 0
                },
                "value_ranges": {
                    "pct_chg": (-20.0, 20.0),  # 涨跌幅范围
                    "volume": (0, 1e12),  # 成交量范围
                    "turnover_rate": (0, 100),  # 换手率范围
                },
            },
            # 财务数据验证规则
            "financial_data": {
                "required_fields": ["ts_code", "end_date", "ann_date"],
                "field_types": {
                    "ts_code": str,
                    "end_date": [date, str],
                    "ann_date": [date, str],
                    "total_revenue": [int, float, type(None)],
                    "net_profit": [int, float, type(None)],
                    "total_assets": [int, float, type(None)],
                },
                "business_rules": {
                    "ann_date_after_end_date": True,  # 公告日期 >= 报告期
                    "positive_assets": False,  # 资产可以为负(特殊情况)
                    "reasonable_ratios": True,  # 财务比率合理性
                },
                "value_ranges": {
                    "roe": (-100, 100),  # ROE范围
                    "debt_to_assets": (0, 10),  # 资产负债率
                    "current_ratio": (0, 100),  # 流动比率
                },
            },
            # 实时行情验证规则
            "realtime_quote": {
                "required_fields": ["ts_code", "last_price", "quote_time"],
                "field_types": {
                    "ts_code": str,
                    "last_price": [int, float],
                    "quote_time": [datetime, str],
                    "volume": [int, float],
                    "bid1": [int, float, type(None)],
                    "ask1": [int, float, type(None)],
                },
                "business_rules": {
                    "price_positive": True,  # 价格 > 0
                    "bid_less_ask": True,  # 买1 <= 卖1
                    "recent_quote_time": True,  # 行情时间合理
                    "volume_non_negative": True,  # 成交量 >= 0
                },
                "value_ranges": {
                    "last_price": (0.01, 10000),  # 股价范围
                    "pct_chg": (-20, 20),  # 涨跌幅
                    "volume": (0, 1e12),  # 成交量
                },
            },
            # 基础信息验证规则
            "basic_info": {
                "required_fields": ["ts_code"],
                "field_types": {
                    "ts_code": str,
                    "symbol": str,
                    "name": str,
                    "list_date": [date, str, type(None)],
                },
                "business_rules": {
                    "valid_stock_code": True,  # 有效股票代码
                    "reasonable_list_date": True,  # 合理上市日期
                    "name_not_empty": True,  # 名称不为空
                },
                "value_ranges": {},
            },
            # 宏观数据验证规则
            "macro_data": {
                "required_fields": ["indicator_name", "pub_date", "value"],
                "field_types": {
                    "indicator_name": str,
                    "pub_date": [date, str],
                    "value": [int, float],
                    "period": str,
                },
                "business_rules": {
                    "reasonable_pub_date": True,  # 发布日期合理
                    "indicator_value_range": True,  # 指标值范围合理
                },
                "value_ranges": {
                    "gdp_yoy": (-50, 50),  # GDP同比增长率
                    "cpi_yoy": (-10, 30),  # CPI同比增长率
                    "pmi": (0, 100),  # PMI指数
                },
            },
        }

    async def validate_data(
        self,
        interface_name: str,
        data: List[Dict[str, Any]],
        metadata: Dict[str, Any] = None,
    ) -> Dict[str, Any]:
        """
        验证数据质量

        Args:
            interface_name: 接口名称
            data: 数据列表
            metadata: 元数据

        Returns:
            验证结果
        """
        validation_start = datetime.now()

        if not data:
            return {
                "is_valid": False,
                "quality_score": 0.0,
                "error_count": 0,
                "warning_count": 0,
                "errors": ["数据为空"],
                "warnings": [],
                "validation_time": (datetime.now() - validation_start).total_seconds(),
            }

        # 确定数据类型
        data_type = self._determine_data_type(interface_name, data)

        # 获取验证规则
        rules = self.validation_rules.get(
            data_type, self.validation_rules["basic_info"]
        )

        # 执行验证
        validation_results = {
            "completeness": await self._validate_completeness(data, rules),
            "accuracy": await self._validate_accuracy(data, rules),
            "consistency": await self._validate_consistency(data, rules),
            "timeliness": await self._validate_timeliness(data, rules, metadata),
            "business_rules": await self._validate_business_rules(data, rules),
        }

        # 计算综合质量分数
        quality_score = self._calculate_quality_score(validation_results)

        # 收集错误和警告
        errors, warnings = self._collect_issues(validation_results)

        # 判断是否通过验证
        is_valid = (
            quality_score >= 0.80  # 综合分数 >= 80%
            and validation_results["completeness"]["score"]
            >= self.quality_thresholds["completeness_min"]
            and validation_results["accuracy"]["score"]
            >= self.quality_thresholds["accuracy_min"]
        )

        # 记录验证日志
        await self._log_validation_result(
            interface_name, data_type, quality_score, len(errors), len(warnings)
        )

        return {
            "is_valid": is_valid,
            "data_type": data_type,
            "quality_score": quality_score,
            "record_count": len(data),
            "error_count": len(errors),
            "warning_count": len(warnings),
            "errors": errors,
            "warnings": warnings,
            "validation_details": validation_results,
            "validation_time": (datetime.now() - validation_start).total_seconds(),
        }

    def _determine_data_type(
        self, interface_name: str, data: List[Dict[str, Any]]
    ) -> str:
        """确定数据类型"""
        sample = data[0] if data else {}

        # 基于接口名称判断
        if any(keyword in interface_name for keyword in ["hist", "kline", "min_em"]):
            return "kline_data"
        elif any(keyword in interface_name for keyword in ["spot", "tick", "quote"]):
            return "realtime_quote"
        elif any(
            keyword in interface_name
            for keyword in ["income", "balance", "cashflow", "indicator"]
        ):
            return "financial_data"
        elif any(keyword in interface_name for keyword in ["basic", "info"]):
            return "basic_info"
        elif any(
            keyword in interface_name for keyword in ["gdp", "cpi", "pmi", "macro"]
        ):
            return "macro_data"

        # 基于数据字段判断
        if all(field in sample for field in ["open", "high", "low", "close"]):
            return "kline_data"
        elif "last_price" in sample and ("bid1" in sample or "ask1" in sample):
            return "realtime_quote"
        elif any(
            field in sample for field in ["total_revenue", "net_profit", "total_assets"]
        ):
            return "financial_data"
        elif "indicator_name" in sample and "value" in sample:
            return "macro_data"

        return "basic_info"  # 默认类型

    async def _validate_completeness(
        self, data: List[Dict[str, Any]], rules: Dict[str, Any]
    ) -> Dict[str, Any]:
        """验证数据完整性"""
        required_fields = rules.get("required_fields", [])
        total_records = len(data)
        total_required_fields = len(required_fields) * total_records

        missing_count = 0
        missing_details = []

        for i, record in enumerate(data):
            for field in required_fields:
                if field not in record or record[field] is None or record[field] == "":
                    missing_count += 1
                    missing_details.append(f"记录{i}: 缺少字段 '{field}'")

        completeness_score = (
            1.0 - (missing_count / total_required_fields)
            if total_required_fields > 0
            else 1.0
        )

        return {
            "score": completeness_score,
            "missing_count": missing_count,
            "missing_details": missing_details[:10],  # 最多显示10个
            "is_pass": completeness_score
            >= self.quality_thresholds["completeness_min"],
        }

    async def _validate_accuracy(
        self, data: List[Dict[str, Any]], rules: Dict[str, Any]
    ) -> Dict[str, Any]:
        """验证数据准确性"""
        field_types = rules.get("field_types", {})
        value_ranges = rules.get("value_ranges", {})

        total_validations = 0
        error_count = 0
        error_details = []

        for i, record in enumerate(data):
            # 类型验证
            for field, expected_types in field_types.items():
                if field in record and record[field] is not None:
                    total_validations += 1
                    if not isinstance(expected_types, list):
                        expected_types = [expected_types]

                    if not any(isinstance(record[field], t) for t in expected_types):
                        error_count += 1
                        error_details.append(f"记录{i}: 字段 '{field}' 类型错误")

            # 值范围验证
            for field, (min_val, max_val) in value_ranges.items():
                if field in record and record[field] is not None:
                    total_validations += 1
                    try:
                        value = float(record[field])
                        if not (min_val <= value <= max_val):
                            error_count += 1
                            error_details.append(
                                f"记录{i}: 字段 '{field}' 值 {value} 超出范围 [{min_val}, {max_val}]"
                            )
                    except (ValueError, TypeError):
                        error_count += 1
                        error_details.append(f"记录{i}: 字段 '{field}' 无法转换为数值")

        accuracy_score = (
            1.0 - (error_count / total_validations) if total_validations > 0 else 1.0
        )

        return {
            "score": accuracy_score,
            "error_count": error_count,
            "error_details": error_details[:10],
            "is_pass": accuracy_score >= self.quality_thresholds["accuracy_min"],
        }

    async def _validate_consistency(
        self, data: List[Dict[str, Any]], rules: Dict[str, Any]
    ) -> Dict[str, Any]:
        """验证数据一致性"""
        consistency_errors = []
        total_checks = 0
        error_count = 0

        for i, record in enumerate(data):
            # 股票代码一致性
            if "ts_code" in record and "symbol" in record:
                total_checks += 1
                ts_code = record["ts_code"]
                symbol = record["symbol"]
                if ts_code and symbol and not ts_code.startswith(symbol):
                    error_count += 1
                    consistency_errors.append(
                        f"记录{i}: ts_code '{ts_code}' 与 symbol '{symbol}' 不一致"
                    )

            # 日期一致性
            if "trade_date" in record:
                total_checks += 1
                trade_date = record["trade_date"]
                if trade_date:
                    try:
                        if isinstance(trade_date, str):
                            parsed_date = pd.to_datetime(trade_date).date()
                        else:
                            parsed_date = trade_date

                        # 检查是否为未来日期
                        if parsed_date > datetime.now().date():
                            error_count += 1
                            consistency_errors.append(
                                f"记录{i}: 交易日期 {parsed_date} 是未来日期"
                            )
                    except Exception:
                        error_count += 1
                        consistency_errors.append(f"记录{i}: 无效的交易日期格式")

            # 数值逻辑一致性
            if all(field in record for field in ["open", "high", "low", "close"]):
                total_checks += 4
                try:
                    open_price = float(record["open"])
                    high_price = float(record["high"])
                    low_price = float(record["low"])
                    close_price = float(record["close"])

                    if high_price < max(open_price, close_price):
                        error_count += 1
                        consistency_errors.append(
                            f"记录{i}: 最高价 {high_price} 小于开盘价或收盘价"
                        )

                    if low_price > min(open_price, close_price):
                        error_count += 1
                        consistency_errors.append(
                            f"记录{i}: 最低价 {low_price} 大于开盘价或收盘价"
                        )

                    if high_price < low_price:
                        error_count += 1
                        consistency_errors.append(
                            f"记录{i}: 最高价 {high_price} 小于最低价 {low_price}"
                        )

                except (ValueError, TypeError):
                    error_count += 1
                    consistency_errors.append(f"记录{i}: 价格数据类型错误")

        consistency_score = (
            1.0 - (error_count / total_checks) if total_checks > 0 else 1.0
        )

        return {
            "score": consistency_score,
            "error_count": error_count,
            "error_details": consistency_errors[:10],
            "is_pass": consistency_score >= self.quality_thresholds["consistency_min"],
        }

    async def _validate_timeliness(
        self,
        data: List[Dict[str, Any]],
        rules: Dict[str, Any],
        metadata: Dict[str, Any] = None,
    ) -> Dict[str, Any]:
        """验证数据时效性"""
        timeliness_issues = []
        current_time = datetime.now()

        # 检查数据获取时间
        data_timestamp = metadata.get("timestamp") if metadata else current_time
        if isinstance(data_timestamp, str):
            data_timestamp = pd.to_datetime(data_timestamp)

        acquisition_delay = (current_time - data_timestamp).total_seconds()
        is_timely = acquisition_delay <= self.quality_thresholds["timeliness_max_delay"]

        if not is_timely:
            timeliness_issues.append(
                f"数据获取延迟 {acquisition_delay:.0f} 秒，超过阈值 {self.quality_thresholds['timeliness_max_delay']} 秒"
            )

        # 检查数据时间戳合理性
        for i, record in enumerate(data):
            if "trade_date" in record:
                try:
                    trade_date = pd.to_datetime(record["trade_date"]).date()
                    days_diff = (current_time.date() - trade_date).days

                    # 交易日期不应超过当前时间太久(除非是历史数据)
                    if days_diff > 7 and "hist" not in (
                        metadata.get("interface_name", "") if metadata else ""
                    ):
                        timeliness_issues.append(
                            f"记录{i}: 交易日期 {trade_date} 过于陈旧"
                        )
                except Exception:
                    timeliness_issues.append(f"记录{i}: 无效的交易日期")

        timeliness_score = 0.8 if timeliness_issues else 1.0  # 有时效性问题则降为0.8分

        return {
            "score": timeliness_score,
            "acquisition_delay_seconds": acquisition_delay,
            "is_timely": is_timely,
            "issues": timeliness_issues[:5],
            "is_pass": is_timely,
        }

    async def _validate_business_rules(
        self, data: List[Dict[str, Any]], rules: Dict[str, Any]
    ) -> Dict[str, Any]:
        """验证业务规则"""
        business_rules = rules.get("business_rules", {})
        rule_violations = []
        total_rule_checks = 0
        violation_count = 0

        for i, record in enumerate(data):
            # 价格正数规则
            if business_rules.get("price_positive", False):
                for price_field in ["open", "high", "low", "close", "last_price"]:
                    if price_field in record and record[price_field] is not None:
                        total_rule_checks += 1
                        try:
                            if float(record[price_field]) <= 0:
                                violation_count += 1
                                rule_violations.append(
                                    f"记录{i}: {price_field} 应为正数，当前值: {record[price_field]}"
                                )
                        except (ValueError, TypeError):
                            pass

            # 成交量非负规则
            if business_rules.get("volume_non_negative", False) and "volume" in record:
                total_rule_checks += 1
                try:
                    if float(record["volume"]) < 0:
                        violation_count += 1
                        rule_violations.append(
                            f"记录{i}: 成交量不能为负数，当前值: {record['volume']}"
                        )
                except (ValueError, TypeError):
                    pass

            # 买卖价格合理性
            if business_rules.get("bid_less_ask", False):
                if "bid1" in record and "ask1" in record:
                    total_rule_checks += 1
                    try:
                        bid1 = (
                            float(record["bid1"]) if record["bid1"] is not None else 0
                        )
                        ask1 = (
                            float(record["ask1"])
                            if record["ask1"] is not None
                            else float("inf")
                        )
                        if bid1 > ask1 and bid1 > 0 and ask1 > 0:
                            violation_count += 1
                            rule_violations.append(
                                f"记录{i}: 买1价 {bid1} 大于卖1价 {ask1}"
                            )
                    except (ValueError, TypeError):
                        pass

            # 公告日期晚于报告期
            if business_rules.get("ann_date_after_end_date", False):
                if "ann_date" in record and "end_date" in record:
                    total_rule_checks += 1
                    try:
                        ann_date = pd.to_datetime(record["ann_date"]).date()
                        end_date = pd.to_datetime(record["end_date"]).date()
                        if ann_date < end_date:
                            violation_count += 1
                            rule_violations.append(
                                f"记录{i}: 公告日期 {ann_date} 早于报告期 {end_date}"
                            )
                    except Exception:
                        pass

        business_score = (
            1.0 - (violation_count / total_rule_checks)
            if total_rule_checks > 0
            else 1.0
        )

        return {
            "score": business_score,
            "violation_count": violation_count,
            "violations": rule_violations[:10],
            "is_pass": business_score >= 0.90,
        }

    def _calculate_quality_score(self, validation_results: Dict[str, Any]) -> float:
        """计算综合质量分数"""
        weights = {
            "completeness": 0.30,  # 完整性权重30%
            "accuracy": 0.30,  # 准确性权重30%
            "consistency": 0.25,  # 一致性权重25%
            "timeliness": 0.10,  # 时效性权重10%
            "business_rules": 0.05,  # 业务规则权重5%
        }

        total_score = 0.0
        for dimension, weight in weights.items():
            if dimension in validation_results:
                total_score += validation_results[dimension]["score"] * weight

        return round(total_score, 4)

    def _collect_issues(
        self, validation_results: Dict[str, Any]
    ) -> Tuple[List[str], List[str]]:
        """收集错误和警告信息"""
        errors = []
        warnings = []

        for dimension, result in validation_results.items():
            if not result.get("is_pass", True):
                # 严重问题记为错误
                if dimension in ["completeness", "accuracy"]:
                    errors.extend(result.get("error_details", []))
                    errors.extend(result.get("missing_details", []))
                # 其他问题记为警告
                else:
                    warnings.extend(result.get("error_details", []))
                    warnings.extend(result.get("violations", []))
                    warnings.extend(result.get("issues", []))

        return errors[:20], warnings[:20]  # 最多返回20个错误和警告

    async def _log_validation_result(
        self,
        interface_name: str,
        data_type: str,
        quality_score: float,
        error_count: int,
        warning_count: int,
    ):
        """记录验证结果到数据库"""
        try:
            from L_STORAGE.data_interface_manager.cool_storage.services.mysql_service import (
                MySQLService,
            )

            mysql_service = MySQLService()

            mysql_service.execute_update(
                """INSERT INTO mysql_data_quality_log 
                   (interface_name, data_source, check_time, check_type, check_result, quality_score, record_count) 
                   VALUES (%s, %s, %s, %s, %s, %s, %s)""",
                (
                    interface_name,
                    "validation",
                    datetime.now(),
                    data_type,
                    (
                        "pass"
                        if quality_score >= 0.80
                        else "warning" if quality_score >= 0.60 else "failed"
                    ),
                    quality_score * 100,  # 转换为百分制
                    error_count + warning_count,
                ),
            )
        except Exception as e:
            self.logger.warning(f"记录验证日志失败: {e}")

    def get_validation_summary(self, validation_result: Dict[str, Any]) -> str:
        """获取验证结果摘要"""
        if validation_result["is_valid"]:
            return (
                f"✅ 数据验证通过 (质量分数: {validation_result['quality_score']:.2%})"
            )
        else:
            return f"❌ 数据验证失败 (质量分数: {validation_result['quality_score']:.2%}, 错误: {validation_result['error_count']}, 警告: {validation_result['warning_count']})"
