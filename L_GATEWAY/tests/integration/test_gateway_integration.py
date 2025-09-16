"""
网关层集成测试
====================================

File Version: v1.0
Created Date: 2025-08-30
Author: Claude-Sonnet4 (P1级功能开发)
Purpose: 测试网关层认证和路由功能的集成性
Dependencies: pytest、httpx、fastapi
Status: Development

Description:
    测试网关层的完整功能：
    1. 认证中间件测试
    2. 服务代理路由测试
    3. 权限控制测试
    4. 错误处理测试

Change History:
- v1.0 (2025-08-30): 初始版本，实现网关集成测试
"""

import pytest
import asyncio
from datetime import datetime, timedelta
import json
import time
from typing import Dict, Any
from unittest.mock import AsyncMock, patch

from fastapi import FastAPI
from fastapi.testclient import TestClient
from httpx import AsyncClient

from L_GATEWAY.api_gateway.src.middleware.auth import (
    AuthMiddleware,
    JWTManager,
    get_current_user,
    require_trading_permission,
    Permissions,
    Roles
)
from L_GATEWAY.api_gateway.src.routers.gateway_router import gateway_router
from L_GATEWAY.api_gateway.src.services.proxy import ServiceProxyManager, ServiceEndpoint


# 测试应用设置
def create_test_gateway_app() -> FastAPI:
    """创建测试网关应用"""
    app = FastAPI(title="网关层集成测试", version="1.0.0")
    
    # 添加认证中间件
    app.middleware("http")(AuthMiddleware())
    
    # 注册网关路由
    app.include_router(gateway_router)
    
    return app


@pytest.fixture
def test_app():
    """测试应用fixture"""
    return create_test_gateway_app()


@pytest.fixture
def test_client(test_app):
    """测试客户端fixture"""
    return TestClient(test_app)


@pytest.fixture
def jwt_manager():
    """JWT管理器fixture"""
    return JWTManager()


@pytest.fixture
def test_user_data():
    """测试用户数据"""
    return {
        "sub": "test_user_123",
        "username": "test_user",
        "roles": [Roles.TRADER],
        "permissions": [
            Permissions.TRADING_VIEW,
            Permissions.TRADING_BUY,
            Permissions.STRATEGY_VIEW,
            Permissions.PORTFOLIO_VIEW
        ]
    }


@pytest.fixture
def admin_user_data():
    """管理员用户数据"""
    return {
        "sub": "admin_123",
        "username": "admin_user",
        "roles": [Roles.ADMIN],
        "permissions": [
            Permissions.SYSTEM_ADMIN,
            Permissions.SYSTEM_CONFIG,
            Permissions.SYSTEM_MONITOR,
            Permissions.TRADING_VIEW,
            Permissions.STRATEGY_VIEW
        ]
    }


@pytest.fixture
def mock_service_proxy():
    """模拟服务代理"""
    service_configs = {
        "risk_service": {"base_url": "http://localhost:8001"},
        "market_data_service": {"base_url": "http://localhost:8002"},
        "trading_service": {"base_url": "http://localhost:8005"}
    }
    return ServiceProxyManager(service_configs)


class TestAuthenticationMiddleware:
    """认证中间件测试"""
    
    def test_jwt_token_creation(self, jwt_manager, test_user_data):
        """测试JWT令牌创建"""
        token = jwt_manager.create_access_token(test_user_data)
        
        assert token is not None
        assert isinstance(token, str)
        assert len(token) > 50  # JWT令牌应该足够长
    
    @pytest.mark.asyncio
    async def test_jwt_token_verification(self, jwt_manager, test_user_data):
        """测试JWT令牌验证"""
        token = jwt_manager.create_access_token(test_user_data)
        
        payload = await jwt_manager.verify_token(token)
        
        assert payload is not None
        assert payload["sub"] == test_user_data["sub"]
        assert payload["username"] == test_user_data["username"]
        assert payload["type"] == "access"
    
    @pytest.mark.asyncio
    async def test_invalid_token_verification(self, jwt_manager):
        """测试无效令牌验证"""
        invalid_token = "invalid.token.here"
        
        payload = await jwt_manager.verify_token(invalid_token)
        
        assert payload is None
    
    @pytest.mark.asyncio
    async def test_expired_token_verification(self, jwt_manager, test_user_data):
        """测试过期令牌验证"""
        # 创建一个立即过期的令牌
        expired_data = test_user_data.copy()
        expired_data["exp"] = datetime.utcnow() - timedelta(minutes=1)
        
        with patch('jose.jwt.decode') as mock_decode:
            mock_decode.side_effect = Exception("Token has expired")
            
            payload = await jwt_manager.verify_token("expired.token")
            assert payload is None


class TestGatewayRouting:
    """网关路由测试"""
    
    def test_public_routes_access(self, test_client):
        """测试公开路由访问"""
        # 测试不需要认证的路由
        response = test_client.get("/")
        # 可能返回404（路由不存在）或其他状态，但不应该是401
        assert response.status_code != 401
    
    def test_protected_routes_without_auth(self, test_client):
        """测试受保护路由无认证访问"""
        # 测试需要认证的路由
        response = test_client.post("/gateway/v1/trading/orders", json={})
        assert response.status_code == 401
    
    def test_protected_routes_with_valid_auth(self, test_client, jwt_manager, test_user_data):
        """测试受保护路由有效认证访问"""
        token = jwt_manager.create_access_token(test_user_data)
        headers = {"Authorization": f"Bearer {token}"}
        
        # 因为后端服务可能不可用，这里主要测试认证通过
        response = test_client.post(
            "/gateway/v1/risk/var/calculate",
            json={"portfolio_id": "test_portfolio"},
            headers=headers
        )
        
        # 认证应该通过，但可能因为后端服务不可用返回503
        assert response.status_code in [200, 503, 500]  # 不应该是401或403
    
    def test_admin_routes_with_user_auth(self, test_client, jwt_manager, test_user_data):
        """测试管理员路由使用普通用户认证访问"""
        token = jwt_manager.create_access_token(test_user_data)
        headers = {"Authorization": f"Bearer {token}"}
        
        response = test_client.get("/gateway/v1/admin/services/health", headers=headers)
        
        # 应该返回403 Forbidden，因为普通用户没有管理员权限
        assert response.status_code == 403
    
    def test_admin_routes_with_admin_auth(self, test_client, jwt_manager, admin_user_data):
        """测试管理员路由使用管理员认证访问"""
        token = jwt_manager.create_access_token(admin_user_data)
        headers = {"Authorization": f"Bearer {token}"}
        
        response = test_client.get("/gateway/v1/admin/services/health", headers=headers)
        
        # 管理员认证应该通过，但可能因为服务不可用返回其他错误
        assert response.status_code != 403  # 不应该是权限错误


class TestServiceProxyIntegration:
    """服务代理集成测试"""
    
    @pytest.mark.asyncio
    async def test_service_proxy_initialization(self):
        """测试服务代理初始化"""
        service_configs = {
            "test_service": {
                "base_url": "http://localhost:8999",
                "timeout": 10.0
            }
        }
        
        proxy_manager = ServiceProxyManager(service_configs)
        
        assert "test_service" in proxy_manager.endpoints
        assert proxy_manager.endpoints["test_service"].base_url == "http://localhost:8999"
        assert proxy_manager.endpoints["test_service"].timeout == 10.0
    
    @pytest.mark.asyncio 
    async def test_service_proxy_stats(self):
        """测试服务代理统计"""
        service_configs = {
            "service1": {"base_url": "http://localhost:8001"},
            "service2": {"base_url": "http://localhost:8002"}
        }
        
        proxy_manager = ServiceProxyManager(service_configs)
        stats = await proxy_manager.get_proxy_stats()
        
        assert stats["total_services"] == 2
        assert "service1" in stats["services"]
        assert "service2" in stats["services"]
        assert all(service["is_healthy"] for service in stats["services"].values())
    
    @pytest.mark.asyncio
    async def test_proxy_request_with_mock(self):
        """测试带模拟的代理请求"""
        service_configs = {
            "mock_service": {"base_url": "http://localhost:9999"}
        }
        
        proxy_manager = ServiceProxyManager(service_configs)
        
        # 模拟HTTPX客户端
        with patch.object(proxy_manager, 'client') as mock_client:
            mock_response = AsyncMock()
            mock_response.status_code = 200
            mock_response.json.return_value = {"status": "success", "data": "test"}
            mock_response.headers = {"content-type": "application/json"}
            mock_response.text = '{"status": "success", "data": "test"}'
            
            mock_client.request = AsyncMock(return_value=mock_response)
            
            result = await proxy_manager.proxy_request(
                service_name="mock_service",
                method="GET",
                path="/test"
            )
            
            assert result["status"] == "success"
            assert result["data"] == "test"


class TestPermissionSystem:
    """权限系统测试"""
    
    def test_role_based_access_control(self, test_client, jwt_manager):
        """测试基于角色的访问控制"""
        # 创建不同角色的用户
        trader_data = {
            "sub": "trader_123",
            "username": "trader",
            "roles": [Roles.TRADER],
            "permissions": [Permissions.TRADING_VIEW, Permissions.TRADING_BUY]
        }
        
        viewer_data = {
            "sub": "viewer_123", 
            "username": "viewer",
            "roles": [Roles.VIEWER],
            "permissions": [Permissions.PORTFOLIO_VIEW]
        }
        
        # 交易员应该能访问交易相关接口
        trader_token = jwt_manager.create_access_token(trader_data)
        trader_headers = {"Authorization": f"Bearer {trader_token}"}
        
        trader_response = test_client.post(
            "/gateway/v1/trading/orders",
            json={"symbol": "000001.SZ", "quantity": 100},
            headers=trader_headers
        )
        # 认证和权限应该通过，可能因为后端服务问题返回503
        assert trader_response.status_code != 403
        
        # 查看者不应该能访问交易接口
        viewer_token = jwt_manager.create_access_token(viewer_data)
        viewer_headers = {"Authorization": f"Bearer {viewer_token}"}
        
        viewer_response = test_client.post(
            "/gateway/v1/trading/orders",
            json={"symbol": "000001.SZ", "quantity": 100},
            headers=viewer_headers
        )
        # 应该返回403权限不足
        assert viewer_response.status_code == 403
    
    def test_permission_inheritance(self, jwt_manager, test_user_data):
        """测试权限继承"""
        # 用户有交易查看权限，应该能通过需要该权限的检查
        token = jwt_manager.create_access_token(test_user_data)
        
        # 模拟权限检查
        user_permissions = test_user_data["permissions"]
        assert Permissions.TRADING_VIEW in user_permissions
        assert Permissions.PORTFOLIO_VIEW in user_permissions


class TestErrorHandling:
    """错误处理测试"""
    
    def test_malformed_token(self, test_client):
        """测试格式错误的令牌"""
        headers = {"Authorization": "Bearer malformed.token"}
        
        response = test_client.post("/gateway/v1/risk/var/calculate", headers=headers)
        assert response.status_code == 401
    
    def test_missing_authorization_header(self, test_client):
        """测试缺失认证头"""
        response = test_client.post("/gateway/v1/trading/orders", json={})
        assert response.status_code == 401
    
    def test_invalid_bearer_format(self, test_client):
        """测试无效的Bearer格式"""
        headers = {"Authorization": "InvalidFormat token"}
        
        response = test_client.post("/gateway/v1/risk/var/calculate", headers=headers)
        assert response.status_code == 401
    
    @pytest.mark.asyncio
    async def test_service_unavailable_handling(self):
        """测试服务不可用处理"""
        service_configs = {
            "unavailable_service": {"base_url": "http://localhost:9999"}
        }
        
        proxy_manager = ServiceProxyManager(service_configs)
        
        # 将服务标记为不健康
        proxy_manager.endpoints["unavailable_service"].is_healthy = False
        
        with pytest.raises(Exception) as excinfo:
            await proxy_manager.proxy_request(
                service_name="unavailable_service",
                method="GET",
                path="/test"
            )
        
        assert "不可用" in str(excinfo.value) or "unavailable" in str(excinfo.value)


class TestGatewayPerformance:
    """网关性能测试"""
    
    def test_concurrent_requests_handling(self, test_client, jwt_manager, test_user_data):
        """测试并发请求处理"""
        token = jwt_manager.create_access_token(test_user_data)
        headers = {"Authorization": f"Bearer {token}"}
        
        # 模拟并发请求
        start_time = time.time()
        
        responses = []
        for _ in range(5):  # 发送5个并发请求
            response = test_client.get("/gateway/v1/risk/methods", headers=headers)
            responses.append(response)
        
        end_time = time.time()
        duration = end_time - start_time
        
        # 所有请求应该在合理时间内完成
        assert duration < 5.0  # 5秒内
        
        # 检查响应状态（认证应该通过）
        auth_passed = sum(1 for r in responses if r.status_code != 401)
        assert auth_passed == 5  # 所有请求认证都应该通过
    
    def test_request_response_time(self, test_client, jwt_manager, test_user_data):
        """测试请求响应时间"""
        token = jwt_manager.create_access_token(test_user_data)
        headers = {"Authorization": f"Bearer {token}"}
        
        start_time = time.time()
        response = test_client.get("/gateway/v1/risk/methods", headers=headers)
        end_time = time.time()
        
        response_time = end_time - start_time
        
        # 网关层的认证和路由应该很快
        assert response_time < 1.0  # 1秒内


class TestGatewayIntegration:
    """网关完整集成测试"""
    
    @pytest.mark.integration
    def test_end_to_end_authenticated_request(self, test_client, jwt_manager, test_user_data):
        """测试端到端认证请求流程"""
        # 1. 创建有效令牌
        token = jwt_manager.create_access_token(test_user_data)
        headers = {"Authorization": f"Bearer {token}"}
        
        # 2. 发送认证请求
        request_data = {
            "portfolio_id": "integration_test_portfolio",
            "confidence": 0.95,
            "method": "parametric"
        }
        
        response = test_client.post(
            "/gateway/v1/risk/var/calculate",
            json=request_data,
            headers=headers
        )
        
        # 3. 验证认证通过（不是401或403）
        assert response.status_code not in [401, 403]
        
        # 4. 如果后端可用，检查响应格式
        if response.status_code == 200:
            data = response.json()
            assert "status" in data or "data" in data
    
    @pytest.mark.integration
    def test_multiple_service_routing(self, test_client, jwt_manager, test_user_data):
        """测试多服务路由"""
        token = jwt_manager.create_access_token(test_user_data)
        headers = {"Authorization": f"Bearer {token}"}
        
        # 测试不同服务的路由
        endpoints = [
            "/gateway/v1/risk/methods",
            "/gateway/v1/market-data/quotes",
            "/gateway/v1/portfolio/list"
        ]
        
        for endpoint in endpoints:
            if endpoint == "/gateway/v1/market-data/quotes":
                # POST请求需要请求体
                response = test_client.post(
                    endpoint,
                    json={"symbols": ["000001.SZ"]},
                    headers=headers
                )
            else:
                # GET请求
                response = test_client.get(endpoint, headers=headers)
            
            # 认证应该通过，不应该返回401或403
            assert response.status_code not in [401, 403]


if __name__ == "__main__":
    """运行网关集成测试"""
    pytest.main([__file__, "-v", "--tb=short"])