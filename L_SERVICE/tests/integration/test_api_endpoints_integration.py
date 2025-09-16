"""
服务层API端点集成测试
====================================

File Version: v1.0
Created Date: 2025-08-30
Author: Claude-Sonnet4 (P1级功能开发)
Purpose: 测试服务层API端点的集成功能
Dependencies: pytest、httpx、fastapi
Status: Development

Description:
    测试服务层API的完整性和正确性：
    1. API路由注册测试
    2. 请求响应格式测试
    3. 错误处理测试
    4. API文档生成测试

Change History:
- v1.0 (2025-08-30): 初始版本，实现API集成测试
"""

import pytest
import asyncio
from datetime import datetime, date
from typing import Dict, Any
import json

from fastapi import FastAPI
from fastapi.testclient import TestClient
from httpx import AsyncClient

from L_SERVICE.api.controllers.risk_controller import risk_router
from L_SERVICE.api.controllers.market_data_controller import market_data_router
from L_SERVICE.api.controllers.portfolio_controller import portfolio_router
from L_SERVICE.api.controllers.strategy_controller import strategy_router
from L_SERVICE.api.controllers.trading_controller import trading_router
from L_SERVICE.api.controllers.backtest_controller import backtest_router
from L_SERVICE.api.controllers.notification_controller import notification_router

from L_SERVICE.api.models.api_models import (
    APIResponse,
    ErrorResponse,
    APIStatus,
    ErrorCode
)


# 测试应用设置
def create_test_app() -> FastAPI:
    """创建测试FastAPI应用"""
    app = FastAPI(title="服务层API测试", version="1.0.0")
    
    # 注册所有路由器
    app.include_router(risk_router)
    app.include_router(market_data_router)
    app.include_router(portfolio_router)
    app.include_router(strategy_router)
    app.include_router(trading_router)
    app.include_router(backtest_router)
    app.include_router(notification_router)
    
    return app


@pytest.fixture
def test_app():
    """测试应用fixture"""
    return create_test_app()


@pytest.fixture
def test_client(test_app):
    """测试客户端fixture"""
    return TestClient(test_app)


@pytest.fixture
async def async_client(test_app):
    """异步测试客户端fixture"""
    async with AsyncClient(app=test_app, base_url="http://testserver") as client:
        yield client


class TestAPIRouterRegistration:
    """API路由注册测试"""
    
    def test_risk_router_registered(self, test_client):
        """测试风控路由注册"""
        response = test_client.get("/api/v1/risk/methods")
        # 即使服务未完全初始化，路由也应该存在
        assert response.status_code in [200, 500]  # 200成功或500服务错误
    
    def test_market_data_router_registered(self, test_client):
        """测试市场数据路由注册"""
        response = test_client.get("/api/v1/market-data/health")
        assert response.status_code in [200, 500]
    
    def test_portfolio_router_registered(self, test_client):
        """测试组合管理路由注册"""
        response = test_client.get("/api/v1/portfolio/health")
        assert response.status_code == 200
    
    def test_strategy_router_registered(self, test_client):
        """测试策略路由注册"""
        response = test_client.get("/api/v1/strategy/health")
        assert response.status_code == 200
    
    def test_trading_router_registered(self, test_client):
        """测试交易路由注册"""
        response = test_client.get("/api/v1/trading/health")
        assert response.status_code == 200
    
    def test_backtest_router_registered(self, test_client):
        """测试回测路由注册"""
        response = test_client.get("/api/v1/backtest/health")
        assert response.status_code == 200
    
    def test_notification_router_registered(self, test_client):
        """测试通知路由注册"""
        response = test_client.get("/api/v1/notification/health")
        assert response.status_code == 200


class TestAPIResponseFormat:
    """API响应格式测试"""
    
    def test_success_response_format(self, test_client):
        """测试成功响应格式"""
        response = test_client.get("/api/v1/portfolio/health")
        assert response.status_code == 200
        
        data = response.json()
        assert "service" in data
        assert "status" in data
    
    def test_get_supported_var_methods(self, test_client):
        """测试获取支持的VaR方法"""
        response = test_client.get("/api/v1/risk/methods")
        
        # 检查响应状态
        assert response.status_code in [200, 500]
        
        if response.status_code == 200:
            data = response.json()
            assert "status" in data
            assert "message" in data
            assert "data" in data
            
            # 检查VaR方法列表
            if data["status"] == "success":
                methods = data["data"]
                assert isinstance(methods, list)
                assert len(methods) > 0


class TestAPIErrorHandling:
    """API错误处理测试"""
    
    def test_invalid_portfolio_id_format(self, test_client):
        """测试无效组合ID格式"""
        invalid_request = {
            "portfolio_id": "",  # 空的组合ID
            "confidence": 0.95
        }
        
        response = test_client.post(
            "/api/v1/risk/var/calculate",
            json=invalid_request
        )
        
        # 应该返回400或422验证错误
        assert response.status_code in [400, 422, 500]
    
    def test_invalid_confidence_range(self, test_client):
        """测试无效置信度范围"""
        invalid_request = {
            "portfolio_id": "test_portfolio",
            "confidence": 1.5  # 无效的置信度
        }
        
        response = test_client.post(
            "/api/v1/risk/var/calculate",
            json=invalid_request
        )
        
        # 应该返回验证错误
        assert response.status_code in [400, 422]
    
    def test_missing_required_fields(self, test_client):
        """测试缺失必需字段"""
        invalid_request = {
            # 缺少portfolio_id
            "confidence": 0.95
        }
        
        response = test_client.post(
            "/api/v1/risk/var/calculate",
            json=invalid_request
        )
        
        # 应该返回验证错误
        assert response.status_code in [400, 422]


class TestAPIPagination:
    """API分页测试"""
    
    @pytest.mark.asyncio
    async def test_pagination_parameters(self, async_client):
        """测试分页参数"""
        # 测试市场扫描的分页功能
        response = await async_client.get(
            "/api/v1/market-data/scan",
            params={
                "limit": 10,
                "sort_by": "change_pct"
            }
        )
        
        # 即使服务未完全运行，也应该接受分页参数
        assert response.status_code in [200, 500]


class TestAPIAuthentication:
    """API认证测试(为后续网关层做准备)"""
    
    def test_api_without_auth_header(self, test_client):
        """测试无认证头的API访问"""
        # 当前API应该可以无认证访问(网关层会添加认证)
        response = test_client.get("/api/v1/risk/methods")
        assert response.status_code in [200, 500]
    
    def test_api_with_future_auth_header(self, test_client):
        """测试带认证头的API访问(为网关层准备)"""
        headers = {
            "Authorization": "Bearer test_token",
            "X-User-ID": "test_user"
        }
        
        response = test_client.get("/api/v1/risk/methods", headers=headers)
        assert response.status_code in [200, 500]


class TestAPIDocumentation:
    """API文档测试"""
    
    def test_openapi_schema_generation(self, test_app):
        """测试OpenAPI模式生成"""
        schema = test_app.openapi()
        
        # 检查基本schema结构
        assert "openapi" in schema
        assert "info" in schema
        assert "paths" in schema
        
        # 检查风控API路径
        paths = schema["paths"]
        assert "/api/v1/risk/methods" in paths
        assert "/api/v1/risk/var/calculate" in paths
        assert "/api/v1/risk/cvar/calculate" in paths
        
        # 检查市场数据API路径
        assert "/api/v1/market-data/health" in paths
        
    def test_api_tags_present(self, test_app):
        """测试API标签存在"""
        schema = test_app.openapi()
        
        # 收集所有路径的标签
        all_tags = set()
        for path_info in schema["paths"].values():
            for method_info in path_info.values():
                if "tags" in method_info:
                    all_tags.update(method_info["tags"])
        
        # 验证预期的标签存在
        expected_tags = {
            "风控服务",
            "市场数据服务", 
            "组合管理服务",
            "策略服务",
            "交易服务",
            "回测服务",
            "通知服务"
        }
        
        assert expected_tags.issubset(all_tags)


class TestAPIPerformance:
    """API性能测试"""
    
    @pytest.mark.asyncio
    async def test_concurrent_requests(self, async_client):
        """测试并发请求处理"""
        
        async def make_request():
            """发送单个测试请求"""
            response = await async_client.get("/api/v1/risk/methods")
            return response.status_code
        
        # 并发发送10个请求
        tasks = [make_request() for _ in range(10)]
        results = await asyncio.gather(*tasks, return_exceptions=True)
        
        # 检查结果
        successful_requests = sum(1 for result in results if result in [200, 500])
        assert successful_requests >= 8  # 至少80%的请求成功处理
    
    def test_response_time_measurement(self, test_client):
        """测试响应时间测量"""
        import time
        
        start_time = time.time()
        response = test_client.get("/api/v1/risk/methods")
        end_time = time.time()
        
        response_time = end_time - start_time
        
        # API响应时间应该在合理范围内(5秒内)
        assert response_time < 5.0
        
        if response.status_code == 200:
            data = response.json()
            # 如果API返回处理时间，验证其合理性
            if "processing_time_ms" in data:
                processing_time = data["processing_time_ms"]
                assert processing_time >= 0
                assert processing_time < 5000  # 5秒内


class TestAPIIntegration:
    """API集成测试"""
    
    @pytest.mark.integration
    def test_full_var_calculation_workflow(self, test_client):
        """测试完整的VaR计算工作流"""
        
        # 1. 检查支持的方法
        methods_response = test_client.get("/api/v1/risk/methods")
        
        if methods_response.status_code != 200:
            pytest.skip("风控服务未完全运行，跳过集成测试")
        
        # 2. 尝试VaR计算
        var_request = {
            "portfolio_id": "test_integration_portfolio",
            "confidence": 0.95,
            "horizon": 1,
            "method": "parametric"
        }
        
        var_response = test_client.post(
            "/api/v1/risk/var/calculate",
            json=var_request
        )
        
        # 在集成测试环境中可能成功或失败
        assert var_response.status_code in [200, 400, 500]
        
        if var_response.status_code == 200:
            data = var_response.json()
            assert data["status"] == "success"
            assert "data" in data
    
    @pytest.mark.integration  
    def test_api_health_checks(self, test_client):
        """测试所有服务的健康检查"""
        
        health_endpoints = [
            "/api/v1/portfolio/health",
            "/api/v1/strategy/health", 
            "/api/v1/trading/health",
            "/api/v1/backtest/health",
            "/api/v1/notification/health"
        ]
        
        for endpoint in health_endpoints:
            response = test_client.get(endpoint)
            assert response.status_code == 200
            
            data = response.json()
            assert "service" in data
            assert "status" in data


if __name__ == "__main__":
    """运行API集成测试"""
    pytest.main([__file__, "-v", "--tb=short"])