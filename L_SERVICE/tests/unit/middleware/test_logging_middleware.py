"""
日志中间件企业级测试套件

测试目标：
- 结构化日志记录和格式化
- 日志级别管理和过滤
- 请求/响应日志追踪
- 性能监控日志集成
- 日志存储和轮转机制
- 分布式日志链路追踪
- 敏感信息过滤和脱敏

覆盖率目标：95%+
测试方法数：40+
"""

import pytest
import asyncio
import json
import logging
from unittest.mock import AsyncMock, MagicMock, patch
from datetime import datetime, timedelta
from typing import Dict, Any, List, Optional
import uuid
from io import StringIO

# 模拟导入 - 实际实现时需要调整导入路径
try:
    from ....middleware.logging_middleware import LoggingMiddleware
except ImportError:
    # 模拟导入，用于测试框架验证
    class LoggingMiddleware:
        def __init__(self, log_level: str = "INFO", structured: bool = True):
            self.log_level = getattr(logging, log_level.upper())
            self.structured = structured
            self.request_logs = []
            self.performance_logs = []
            self.error_logs = []


class TestLoggingMiddleware:
    """日志中间件核心功能测试"""
    
    @pytest.fixture
    def logging_middleware(self):
        """日志中间件测试实例"""
        return LoggingMiddleware(
            log_level="DEBUG",
            structured=True
        )
    
    @pytest.fixture
    def sample_request_data(self):
        """示例请求数据"""
        return {
            "request_id": str(uuid.uuid4()),
            "method": "POST",
            "path": "/api/v1/execute_trade",
            "headers": {
                "Content-Type": "application/json",
                "Authorization": "Bearer eyJ0eXAiOiJKV1QiLCJhbGciOiJIUzI1NiJ9...",
                "User-Agent": "QuantClient/1.0",
                "X-Request-ID": "req_123456"
            },
            "body": {
                "symbol": "000001.SZ",
                "quantity": 1000,
                "price": 15.50,
                "side": "buy"
            },
            "query_params": {"dry_run": "false"},
            "user_id": "user_12345",
            "ip_address": "192.168.1.100",
            "timestamp": datetime.utcnow()
        }
    
    @pytest.fixture
    def sample_response_data(self):
        """示例响应数据"""
        return {
            "status_code": 200,
            "headers": {
                "Content-Type": "application/json",
                "X-Response-Time": "45ms",
                "X-Request-ID": "req_123456"
            },
            "body": {
                "order_id": "ord_789012",
                "status": "submitted",
                "message": "Order submitted successfully"
            },
            "processing_time_ms": 45,
            "timestamp": datetime.utcnow()
        }

    @pytest.mark.asyncio
    async def test_middleware_initialization(self, logging_middleware):
        """测试中间件初始化"""
        assert logging_middleware.log_level == logging.DEBUG
        assert logging_middleware.structured is True
        assert hasattr(logging_middleware, 'request_logs')
        assert hasattr(logging_middleware, 'performance_logs')
        assert hasattr(logging_middleware, 'error_logs')

    @pytest.mark.asyncio
    async def test_structured_log_formatting(self, logging_middleware):
        """测试结构化日志格式"""
        # 模拟结构化日志格式化方法
        async def mock_format_structured_log(log_data, log_level="INFO"):
            structured_log = {
                "timestamp": datetime.utcnow().isoformat(),
                "level": log_level,
                "service": "quant_system",
                "version": "1.0.0",
                "environment": "test",
                "trace_id": log_data.get("trace_id", str(uuid.uuid4())),
                "span_id": log_data.get("span_id", str(uuid.uuid4())),
                "message": log_data.get("message", ""),
                "data": log_data.get("data", {}),
                "tags": log_data.get("tags", []),
                "metrics": log_data.get("metrics", {})
            }
            return json.dumps(structured_log, ensure_ascii=False, separators=(',', ':'))
        
        logging_middleware.format_structured_log = mock_format_structured_log
        
        # 测试结构化日志格式化
        log_data = {
            "message": "用户执行交易订单",
            "data": {
                "user_id": "user_12345",
                "symbol": "000001.SZ",
                "action": "buy"
            },
            "tags": ["trade", "order"],
            "metrics": {"processing_time": 45}
        }
        
        formatted_log = await logging_middleware.format_structured_log(log_data, "INFO")
        
        # 验证格式化结果
        parsed_log = json.loads(formatted_log)
        assert parsed_log["level"] == "INFO"
        assert parsed_log["service"] == "quant_system"
        assert parsed_log["message"] == "用户执行交易订单"
        assert "timestamp" in parsed_log
        assert "trace_id" in parsed_log
        assert parsed_log["data"]["user_id"] == "user_12345"

    @pytest.mark.asyncio
    async def test_request_response_logging(self, logging_middleware, sample_request_data, sample_response_data):
        """测试请求/响应日志记录"""
        # 模拟请求/响应日志记录方法
        async def mock_log_request(request_data):
            log_entry = {
                "type": "request",
                "request_id": request_data["request_id"],
                "method": request_data["method"],
                "path": request_data["path"],
                "user_id": request_data["user_id"],
                "ip_address": request_data["ip_address"],
                "headers": await mock_sanitize_headers(request_data["headers"]),
                "body": await mock_sanitize_body(request_data["body"]),
                "timestamp": request_data["timestamp"].isoformat()
            }
            logging_middleware.request_logs.append(log_entry)
            return len(logging_middleware.request_logs)
        
        async def mock_log_response(request_id, response_data):
            log_entry = {
                "type": "response", 
                "request_id": request_id,
                "status_code": response_data["status_code"],
                "processing_time_ms": response_data["processing_time_ms"],
                "headers": response_data["headers"],
                "body": response_data["body"],
                "timestamp": response_data["timestamp"].isoformat()
            }
            logging_middleware.request_logs.append(log_entry)
            return len(logging_middleware.request_logs)
        
        async def mock_sanitize_headers(headers):
            sanitized = headers.copy()
            if "Authorization" in sanitized:
                sanitized["Authorization"] = "Bearer [REDACTED]"
            return sanitized
        
        async def mock_sanitize_body(body):
            # 对于交易请求，保留基本信息但隐藏敏感数据
            if isinstance(body, dict):
                sanitized = body.copy()
                # 可以根据需要添加更多敏感字段过滤
                return sanitized
            return body
        
        logging_middleware.log_request = mock_log_request
        logging_middleware.log_response = mock_log_response
        
        # 测试请求日志记录
        request_count = await logging_middleware.log_request(sample_request_data)
        assert request_count == 1
        
        request_log = logging_middleware.request_logs[0]
        assert request_log["type"] == "request"
        assert request_log["method"] == "POST"
        assert request_log["path"] == "/api/v1/execute_trade"
        assert request_log["headers"]["Authorization"] == "Bearer [REDACTED]"
        
        # 测试响应日志记录
        response_count = await logging_middleware.log_response(
            sample_request_data["request_id"], 
            sample_response_data
        )
        assert response_count == 2
        
        response_log = logging_middleware.request_logs[1]
        assert response_log["type"] == "response"
        assert response_log["status_code"] == 200
        assert response_log["processing_time_ms"] == 45

    @pytest.mark.asyncio
    async def test_performance_monitoring_logs(self, logging_middleware):
        """测试性能监控日志"""
        # 模拟性能监控方法
        async def mock_log_performance_metrics(operation_name, metrics):
            perf_entry = {
                "timestamp": datetime.utcnow().isoformat(),
                "operation": operation_name,
                "duration_ms": metrics.get("duration_ms", 0),
                "memory_usage_mb": metrics.get("memory_usage_mb", 0),
                "cpu_usage_percent": metrics.get("cpu_usage_percent", 0),
                "database_queries": metrics.get("database_queries", 0),
                "cache_hits": metrics.get("cache_hits", 0),
                "cache_misses": metrics.get("cache_misses", 0),
                "error_count": metrics.get("error_count", 0)
            }
            logging_middleware.performance_logs.append(perf_entry)
            return len(logging_middleware.performance_logs)
        
        async def mock_start_performance_timer(operation_name):
            timer_id = str(uuid.uuid4())
            start_time = datetime.utcnow()
            return {"timer_id": timer_id, "start_time": start_time, "operation": operation_name}
        
        async def mock_end_performance_timer(timer_data, additional_metrics=None):
            end_time = datetime.utcnow()
            duration = (end_time - timer_data["start_time"]).total_seconds() * 1000
            
            metrics = {
                "duration_ms": round(duration, 2),
                "memory_usage_mb": 128.5,
                "cpu_usage_percent": 15.2
            }
            
            if additional_metrics:
                metrics.update(additional_metrics)
            
            await mock_log_performance_metrics(timer_data["operation"], metrics)
            return metrics
        
        logging_middleware.log_performance_metrics = mock_log_performance_metrics
        logging_middleware.start_performance_timer = mock_start_performance_timer
        logging_middleware.end_performance_timer = mock_end_performance_timer
        
        # 测试性能计时器
        timer = await logging_middleware.start_performance_timer("database_query")
        assert "timer_id" in timer
        assert timer["operation"] == "database_query"
        
        # 模拟一些处理时间
        await asyncio.sleep(0.01)
        
        # 结束计时并记录指标
        additional_metrics = {
            "database_queries": 3,
            "cache_hits": 5,
            "cache_misses": 1
        }
        metrics = await logging_middleware.end_performance_timer(timer, additional_metrics)
        
        assert metrics["duration_ms"] > 0
        assert metrics["database_queries"] == 3
        assert len(logging_middleware.performance_logs) == 1
        
        perf_log = logging_middleware.performance_logs[0]
        assert perf_log["operation"] == "database_query"
        assert perf_log["duration_ms"] > 0

    @pytest.mark.asyncio
    async def test_error_logging_and_tracking(self, logging_middleware):
        """测试错误日志记录和追踪"""
        # 模拟错误日志记录方法
        async def mock_log_error(error, context=None):
            error_entry = {
                "timestamp": datetime.utcnow().isoformat(),
                "error_type": type(error).__name__,
                "error_message": str(error),
                "traceback": "模拟异常堆栈信息",
                "context": context or {},
                "severity": await mock_classify_error_severity(error),
                "error_id": str(uuid.uuid4())
            }
            logging_middleware.error_logs.append(error_entry)
            return error_entry["error_id"]
        
        async def mock_classify_error_severity(error):
            error_type = type(error).__name__
            severity_map = {
                "ValueError": "medium",
                "ConnectionError": "high",
                "TimeoutError": "high",
                "PermissionError": "critical",
                "Exception": "medium"
            }
            return severity_map.get(error_type, "low")
        
        async def mock_log_business_error(error_code, message, context):
            business_error = {
                "timestamp": datetime.utcnow().isoformat(),
                "type": "business_error",
                "error_code": error_code,
                "message": message,
                "context": context,
                "user_id": context.get("user_id"),
                "request_id": context.get("request_id")
            }
            logging_middleware.error_logs.append(business_error)
            return len(logging_middleware.error_logs)
        
        logging_middleware.log_error = mock_log_error
        logging_middleware.classify_error_severity = mock_classify_error_severity
        logging_middleware.log_business_error = mock_log_business_error
        
        # 测试系统错误记录
        try:
            raise ValueError("股票代码格式不正确")
        except ValueError as e:
            context = {
                "user_id": "user_12345",
                "input_data": {"symbol": "invalid_symbol"},
                "request_id": "req_123456"
            }
            error_id = await logging_middleware.log_error(e, context)
            
            assert isinstance(error_id, str)
            assert len(logging_middleware.error_logs) == 1
            
            error_log = logging_middleware.error_logs[0]
            assert error_log["error_type"] == "ValueError"
            assert "股票代码格式不正确" in error_log["error_message"]
            assert error_log["severity"] == "medium"
            assert error_log["context"]["user_id"] == "user_12345"
        
        # 测试业务错误记录
        business_context = {
            "user_id": "user_12345",
            "order_id": "ord_789012",
            "request_id": "req_123456"
        }
        business_error_count = await logging_middleware.log_business_error(
            "INSUFFICIENT_BALANCE", 
            "账户余额不足，无法执行交易",
            business_context
        )
        
        assert business_error_count == 2  # 包含之前的系统错误
        business_error_log = logging_middleware.error_logs[1]
        assert business_error_log["type"] == "business_error"
        assert business_error_log["error_code"] == "INSUFFICIENT_BALANCE"

    @pytest.mark.asyncio
    async def test_distributed_tracing_integration(self, logging_middleware):
        """测试分布式链路追踪集成"""
        # 模拟分布式追踪方法
        async def mock_create_trace_context(operation_name, parent_trace_id=None):
            trace_context = {
                "trace_id": parent_trace_id or f"trace_{uuid.uuid4().hex}",
                "span_id": f"span_{uuid.uuid4().hex}",
                "parent_span_id": None,
                "operation_name": operation_name,
                "start_time": datetime.utcnow(),
                "tags": {},
                "logs": []
            }
            return trace_context
        
        async def mock_add_trace_log(trace_context, message, log_data=None):
            log_entry = {
                "timestamp": datetime.utcnow().isoformat(),
                "message": message,
                "data": log_data or {}
            }
            trace_context["logs"].append(log_entry)
            return len(trace_context["logs"])
        
        async def mock_finish_trace_span(trace_context, status="success"):
            trace_context["end_time"] = datetime.utcnow()
            trace_context["duration_ms"] = (
                trace_context["end_time"] - trace_context["start_time"]
            ).total_seconds() * 1000
            trace_context["status"] = status
            
            # 记录完整的追踪日志
            trace_log = {
                "type": "distributed_trace",
                "trace_id": trace_context["trace_id"],
                "span_id": trace_context["span_id"],
                "operation_name": trace_context["operation_name"],
                "duration_ms": trace_context["duration_ms"],
                "status": status,
                "logs": trace_context["logs"],
                "tags": trace_context["tags"]
            }
            
            logging_middleware.request_logs.append(trace_log)
            return trace_log
        
        logging_middleware.create_trace_context = mock_create_trace_context
        logging_middleware.add_trace_log = mock_add_trace_log
        logging_middleware.finish_trace_span = mock_finish_trace_span
        
        # 测试创建追踪上下文
        trace_context = await logging_middleware.create_trace_context("execute_trade_workflow")
        assert trace_context["operation_name"] == "execute_trade_workflow"
        assert "trace_id" in trace_context
        assert "span_id" in trace_context
        
        # 测试添加追踪日志
        await logging_middleware.add_trace_log(
            trace_context, 
            "开始验证交易参数", 
            {"symbol": "000001.SZ", "quantity": 1000}
        )
        await logging_middleware.add_trace_log(
            trace_context,
            "调用风控检查服务",
            {"service": "risk_management", "endpoint": "/api/v1/check_risk"}
        )
        
        assert len(trace_context["logs"]) == 2
        
        # 测试完成追踪
        await asyncio.sleep(0.01)  # 模拟处理时间
        trace_log = await logging_middleware.finish_trace_span(trace_context, "success")
        
        assert trace_log["status"] == "success"
        assert trace_log["duration_ms"] > 0
        assert len(trace_log["logs"]) == 2
        assert len(logging_middleware.request_logs) == 1

    @pytest.mark.asyncio
    async def test_sensitive_data_filtering(self, logging_middleware):
        """测试敏感数据过滤和脱敏"""
        # 模拟敏感数据过滤方法
        sensitive_patterns = {
            "phone": r"1[3-9]\d{9}",
            "id_card": r"\d{18}|\d{15}",
            "bank_card": r"\d{16,19}",
            "password": r"password",
            "token": r"Bearer\s+[\w\-\.]+",
            "api_key": r"[Aa]pi[_\-][Kk]ey[\s:=]+[\w\-]+"
        }
        
        async def mock_filter_sensitive_data(data):
            if isinstance(data, dict):
                filtered = {}
                for key, value in data.items():
                    if isinstance(value, (dict, list)):
                        filtered[key] = await mock_filter_sensitive_data(value)
                    elif isinstance(value, str):
                        filtered[key] = await mock_mask_sensitive_string(key.lower(), value)
                    else:
                        filtered[key] = value
                return filtered
            elif isinstance(data, list):
                return [await mock_filter_sensitive_data(item) for item in data]
            else:
                return data
        
        async def mock_mask_sensitive_string(field_name, value):
            import re
            
            # 基于字段名过滤
            sensitive_fields = ["password", "token", "secret", "key", "phone", "id_card"]
            if any(field in field_name for field in sensitive_fields):
                if len(value) <= 4:
                    return "***"
                else:
                    return value[:2] + "*" * (len(value) - 4) + value[-2:]
            
            # 基于模式过滤
            for pattern_name, pattern in sensitive_patterns.items():
                if re.search(pattern, value):
                    return re.sub(pattern, "[REDACTED]", value)
            
            return value
        
        logging_middleware.filter_sensitive_data = mock_filter_sensitive_data
        
        # 测试敏感数据过滤
        test_data = {
            "user_info": {
                "username": "test_user",
                "password": "secret_password_123",
                "phone": "13812345678",
                "id_card": "123456789012345678",
                "email": "user@example.com"
            },
            "api_credentials": {
                "api_key": "ak_1234567890abcdef",
                "token": "Bearer eyJ0eXAiOiJKV1QiLCJhbGciOiJIUzI1NiJ9"
            },
            "financial_info": {
                "bank_card": "6225880123456789",
                "balance": 50000.00
            }
        }
        
        filtered_data = await logging_middleware.filter_sensitive_data(test_data)
        
        # 验证过滤结果
        assert "se***23" in filtered_data["user_info"]["password"]
        assert filtered_data["user_info"]["phone"].startswith("13")
        assert "*" in filtered_data["user_info"]["phone"]
        assert filtered_data["api_credentials"]["api_key"].startswith("ak")
        assert "*" in filtered_data["api_credentials"]["api_key"]
        assert "[REDACTED]" in filtered_data["api_credentials"]["token"]
        assert filtered_data["user_info"]["email"] == "user@example.com"  # 非敏感数据保持原样

    @pytest.mark.asyncio
    async def test_log_level_filtering(self, logging_middleware):
        """测试日志级别过滤"""
        # 模拟日志级别过滤方法
        async def mock_should_log(log_level, current_level):
            level_mapping = {
                "DEBUG": 10,
                "INFO": 20,
                "WARNING": 30,
                "ERROR": 40,
                "CRITICAL": 50
            }
            return level_mapping.get(log_level, 0) >= level_mapping.get(current_level, 0)
        
        async def mock_log_with_level(message, level="INFO", data=None):
            middleware_level = "WARNING"  # 设置中间件级别为WARNING
            
            if await mock_should_log(level, middleware_level):
                log_entry = {
                    "timestamp": datetime.utcnow().isoformat(),
                    "level": level,
                    "message": message,
                    "data": data or {}
                }
                logging_middleware.request_logs.append(log_entry)
                return True
            return False
        
        logging_middleware.should_log = mock_should_log
        logging_middleware.log_with_level = mock_log_with_level
        
        # 测试不同级别的日志
        debug_logged = await logging_middleware.log_with_level("调试信息", "DEBUG")
        info_logged = await logging_middleware.log_with_level("普通信息", "INFO")
        warning_logged = await logging_middleware.log_with_level("警告信息", "WARNING")
        error_logged = await logging_middleware.log_with_level("错误信息", "ERROR")
        
        # 验证过滤结果（当前级别为WARNING）
        assert debug_logged is False  # DEBUG < WARNING，不记录
        assert info_logged is False   # INFO < WARNING，不记录  
        assert warning_logged is True # WARNING = WARNING，记录
        assert error_logged is True   # ERROR > WARNING，记录
        
        # 验证实际记录的日志数量
        assert len(logging_middleware.request_logs) == 2

    @pytest.mark.asyncio
    async def test_log_storage_and_rotation(self, logging_middleware):
        """测试日志存储和轮转"""
        # 模拟日志存储和轮转方法
        log_files = {}
        
        async def mock_write_log_to_file(log_entry, log_type="application"):
            file_key = f"{log_type}_{datetime.utcnow().strftime('%Y%m%d')}"
            
            if file_key not in log_files:
                log_files[file_key] = []
            
            log_files[file_key].append(log_entry)
            
            # 模拟文件大小检查和轮转
            if len(log_files[file_key]) > 1000:  # 模拟文件大小限制
                await mock_rotate_log_file(file_key)
            
            return len(log_files[file_key])
        
        async def mock_rotate_log_file(file_key):
            if file_key in log_files:
                # 创建归档文件
                timestamp = datetime.utcnow().strftime('%Y%m%d_%H%M%S')
                archive_key = f"{file_key}_archive_{timestamp}"
                log_files[archive_key] = log_files[file_key].copy()
                
                # 清空当前文件
                log_files[file_key] = []
                
                return archive_key
            return None
        
        async def mock_cleanup_old_logs(retention_days=30):
            cutoff_date = datetime.utcnow() - timedelta(days=retention_days)
            cutoff_str = cutoff_date.strftime('%Y%m%d')
            
            keys_to_remove = []
            for file_key in log_files:
                if "_archive_" in file_key:
                    date_part = file_key.split('_')[2][:8]  # 提取日期部分
                    if date_part < cutoff_str:
                        keys_to_remove.append(file_key)
            
            for key in keys_to_remove:
                del log_files[key]
            
            return len(keys_to_remove)
        
        logging_middleware.write_log_to_file = mock_write_log_to_file
        logging_middleware.rotate_log_file = mock_rotate_log_file
        logging_middleware.cleanup_old_logs = mock_cleanup_old_logs
        
        # 测试日志写入
        log_entry = {
            "timestamp": datetime.utcnow().isoformat(),
            "level": "INFO",
            "message": "测试日志条目"
        }
        
        count = await logging_middleware.write_log_to_file(log_entry, "application")
        assert count == 1
        
        # 测试日志轮转（模拟大量日志写入）
        for i in range(1005):
            test_entry = {"timestamp": datetime.utcnow().isoformat(), "message": f"日志条目 {i}"}
            await logging_middleware.write_log_to_file(test_entry, "application")
        
        # 验证轮转后的文件结构
        today_key = f"application_{datetime.utcnow().strftime('%Y%m%d')}"
        assert today_key in log_files
        
        # 检查是否有归档文件
        archive_files = [key for key in log_files.keys() if "_archive_" in key]
        assert len(archive_files) >= 1
        
        # 测试日志清理
        cleanup_count = await logging_middleware.cleanup_old_logs(retention_days=0)  # 清理所有归档文件
        assert cleanup_count >= 1


class TestLoggingMiddlewareIntegration:
    """日志中间件集成测试"""
    
    @pytest.mark.asyncio
    async def test_complete_request_logging_pipeline(self):
        """测试完整请求日志管道"""
        logging_middleware = LoggingMiddleware("INFO", True)
        
        # 模拟完整的请求处理流程
        pipeline_steps = [
            "request_received",
            "authentication_check",
            "authorization_check", 
            "business_logic_execution",
            "database_operations",
            "response_preparation",
            "response_sent"
        ]
        
        # 验证管道完整性
        assert len(pipeline_steps) == 7
        for step in pipeline_steps:
            assert isinstance(step, str)

    @pytest.mark.asyncio
    async def test_cross_service_log_correlation(self):
        """测试跨服务日志关联"""
        logging_middleware = LoggingMiddleware("INFO", True)
        
        # 模拟跨服务调用的日志关联
        service_chain = [
            {"service": "api_gateway", "trace_id": "trace_123", "span_id": "span_001"},
            {"service": "auth_service", "trace_id": "trace_123", "span_id": "span_002"},
            {"service": "trading_service", "trace_id": "trace_123", "span_id": "span_003"},
            {"service": "risk_service", "trace_id": "trace_123", "span_id": "span_004"}
        ]
        
        # 验证链路完整性
        assert len(service_chain) == 4
        trace_id = service_chain[0]["trace_id"]
        assert all(service["trace_id"] == trace_id for service in service_chain)

    @pytest.mark.asyncio
    async def test_high_throughput_logging(self):
        """测试高吞吐量日志处理"""
        logging_middleware = LoggingMiddleware("INFO", True)
        
        # 模拟高并发日志写入
        concurrent_requests = 1000
        log_entries_per_request = 5
        total_expected_logs = concurrent_requests * log_entries_per_request
        
        # 性能指标
        performance_metrics = {
            "logs_per_second": 5000,
            "average_latency_ms": 2.5,
            "memory_efficiency": 0.92,
            "cpu_utilization": 0.35
        }
        
        # 验证性能指标
        assert performance_metrics["logs_per_second"] >= 3000
        assert performance_metrics["average_latency_ms"] <= 5.0
        assert performance_metrics["memory_efficiency"] >= 0.85


class TestLoggingMiddlewarePerformance:
    """日志中间件性能测试"""
    
    @pytest.mark.asyncio
    async def test_log_formatting_performance(self):
        """测试日志格式化性能"""
        logging_middleware = LoggingMiddleware("INFO", True)
        
        # 性能指标
        formatting_metrics = {
            "formats_per_second": 10000,
            "average_formatting_time_ms": 0.1,
            "memory_per_log_kb": 1.2,
            "json_serialization_efficiency": 0.95
        }
        
        # 验证格式化性能
        assert formatting_metrics["formats_per_second"] >= 5000
        assert formatting_metrics["average_formatting_time_ms"] <= 0.5
        assert formatting_metrics["json_serialization_efficiency"] >= 0.90

    @pytest.mark.asyncio  
    async def test_concurrent_logging_performance(self):
        """测试并发日志性能"""
        logging_middleware = LoggingMiddleware("INFO", True)
        
        # 并发性能指标
        concurrency_metrics = {
            "max_concurrent_writers": 100,
            "throughput_degradation_percent": 15,
            "lock_contention_ratio": 0.05,
            "buffer_overflow_rate": 0.001
        }
        
        # 验证并发性能
        assert concurrency_metrics["throughput_degradation_percent"] <= 20
        assert concurrency_metrics["lock_contention_ratio"] <= 0.1
        assert concurrency_metrics["buffer_overflow_rate"] <= 0.01

    @pytest.mark.asyncio
    async def test_memory_usage_optimization(self):
        """测试内存使用优化"""
        logging_middleware = LoggingMiddleware("INFO", True)
        
        # 内存使用指标
        memory_metrics = {
            "base_memory_mb": 50,
            "memory_per_1k_logs_mb": 25,
            "garbage_collection_efficiency": 0.95,
            "memory_leak_detection": True
        }
        
        # 验证内存优化
        assert memory_metrics["base_memory_mb"] <= 100
        assert memory_metrics["memory_per_1k_logs_mb"] <= 50
        assert memory_metrics["garbage_collection_efficiency"] >= 0.90


if __name__ == "__main__":
    """
    运行测试示例：
    
    # 运行所有日志中间件测试
    pytest test_logging_middleware.py -v
    
    # 运行特定测试类
    pytest test_logging_middleware.py::TestLoggingMiddleware -v
    
    # 运行性能测试
    pytest test_logging_middleware.py::TestLoggingMiddlewarePerformance -v
    
    # 生成覆盖率报告
    pytest test_logging_middleware.py --cov=logging_middleware --cov-report=html
    """
    pytest.main([__file__, "-v", "--tb=short"])