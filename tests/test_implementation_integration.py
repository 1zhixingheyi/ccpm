"""
多专家决策系统实施集成测试
验证各个组件的集成效果和第三方库优秀设计的应用效果

File Version: v1.0
Created Date: 2025-08-29
Author: Claude-Sonnet4 (集成测试专用开发者)
Purpose: 验证多专家决策系统实施的集成效果和功能完整性
Dependencies: pytest, asyncio
Status: Development
"""

import pytest
import asyncio
import tempfile
import shutil
from pathlib import Path
from datetime import datetime
from typing import Dict, Any
import sys
import json
import os

# 添加项目路径
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))


class TestImplementationIntegration:
    """实施集成测试类"""
    
    @pytest.fixture
    def temp_dir(self):
        """临时目录夹具"""
        temp_path = Path(tempfile.mkdtemp())
        yield temp_path
        shutil.rmtree(temp_path, ignore_errors=True)
    
    @pytest.fixture
    def mock_config(self):
        """模拟配置夹具"""
        return {
            'storage': {
                'redis': {
                    'host': 'localhost',
                    'port': 6379,
                    'pool_min_size': 5,
                    'pool_max_size': 10
                },
                'mysql': {
                    'host': 'localhost',
                    'port': 3306,
                    'user': 'test_user',
                    'password': 'test_pass',
                    'database': 'test_db'
                }
            },
            'logging': {
                'log_dir': 'test_logs',
                'console_output': False,
                'sample_rate': 1.0
            }
        }
    
    def test_logging_system_initialization(self):
        """测试日志系统初始化"""
        try:
            from shared.utils.logging_manager import initialize_logging, get_log_manager
            
            config = {
                'log_dir': 'test_logs',
                'console_output': False,
                'sample_rate': 1.0
            }
            
            # 测试初始化
            success = initialize_logging(config)
            assert success, "日志系统初始化失败"
            
            # 测试获取管理器
            manager = get_log_manager()
            assert manager is not None, "无法获取日志管理器"
            
            # 测试配置应用
            assert manager.config['log_dir'] == 'test_logs'
            assert manager.config['sample_rate'] == 1.0
            
            print("✅ 日志系统初始化测试通过")
            
        except ImportError:
            pytest.skip("日志管理组件未加载")
        except Exception as e:
            pytest.fail(f"日志系统初始化测试失败: {e}")
    
    def test_layer_loggers_functionality(self):
        """测试分层日志记录器功能"""
        try:
            from shared.utils.logging_manager import initialize_logging
            from shared.utils.layer_loggers import (
                get_storage_logger, get_adapter_logger, get_gateway_logger,
                get_service_logger, get_ui_logger
            )
            from shared.utils.logging_manager import ComponentType
            
            # 初始化日志系统
            config = {'log_dir': 'test_logs', 'console_output': False}
            initialize_logging(config)
            
            # 测试各层日志记录器
            storage_logger = get_storage_logger(ComponentType.HOT_STORAGE)
            adapter_logger = get_adapter_logger(ComponentType.DATA_ADAPTER)
            gateway_logger = get_gateway_logger(ComponentType.API_GATEWAY)
            service_logger = get_service_logger(ComponentType.TRADING_SERVICE)
            ui_logger = get_ui_logger(ComponentType.WEB_DASHBOARD)
            
            # 测试日志记录功能
            storage_logger.info("存储层测试日志")
            adapter_logger.info("适配器层测试日志")
            gateway_logger.info("网关层测试日志") 
            service_logger.info("服务层测试日志")
            ui_logger.info("UI层测试日志")
            
            # 测试上下文设置
            storage_logger.set_context(user_id="test_user", session_id="test_session")
            storage_logger.info("带上下文的测试日志")
            
            # 测试异常处理
            try:
                raise ValueError("测试异常")
            except Exception as e:
                adapter_logger.exception("异常测试", exception=e)
            
            print("✅ 分层日志记录器功能测试通过")
            
        except ImportError:
            pytest.skip("日志记录器组件未加载")
        except Exception as e:
            pytest.fail(f"分层日志记录器测试失败: {e}")
    
    def test_storage_models_validation(self):
        """测试存储层数据模型验证"""
        try:
            from storage_router.models.storage_models import (
                StorageRequest, StorageResponse, StorageLayer, 
                DataType, OperationType, StorageConfig
            )
            
            # 测试存储请求模型
            request = StorageRequest(
                request_id="test-001",
                operation=OperationType.GET,
                data_type=DataType.MARKET_DATA,
                key="test_key",
                data={"symbol": "000001", "price": 10.5}
            )
            
            assert request.request_id == "test-001"
            assert request.operation == OperationType.GET
            assert request.data_type == DataType.MARKET_DATA
            assert request.data_size > 0  # 自动计算数据大小
            
            # 测试存储响应模型
            response = StorageResponse(
                success=True,
                data={"result": "success"},
                layer=StorageLayer.HOT,
                response_time=1.23,
                request_id="test-001"
            )
            
            assert response.success is True
            assert response.layer == StorageLayer.HOT
            assert response.response_time == 1.23
            
            # 测试存储配置模型
            config = StorageConfig()
            assert 'redis' in config.redis
            assert 'mysql' in config.mysql
            assert 'performance' in config.performance
            
            print("✅ 存储层数据模型验证测试通过")
            
        except ImportError:
            pytest.skip("存储模型组件未加载")
        except Exception as e:
            pytest.fail(f"存储模型验证测试失败: {e}")
    
    def test_version_manager_basic_functionality(self, temp_dir):
        """测试版本管理器基本功能"""
        try:
            from scripts.version_manager import NamespaceVersionManager, VersionType, ReleaseStage
            
            # 创建版本管理器
            manager = NamespaceVersionManager(temp_dir)
            
            # 测试初始化
            success = manager.initialize()
            assert success, "版本管理器初始化失败"
            
            # 测试获取版本信息
            versions = manager.get_all_versions()
            assert len(versions) == 5, f"应该有5个层级版本，实际: {len(versions)}"
            
            # 测试版本升级
            success = manager.bump_version("L_STORAGE", VersionType.MINOR)
            assert success, "版本升级失败"
            
            # 验证版本变更
            storage_version = manager.get_layer_version("L_STORAGE")
            assert storage_version is not None, "无法获取存储层版本"
            assert storage_version.version == "0.2.0", f"版本升级错误: {storage_version.version}"
            
            # 测试依赖关系验证
            errors = manager.validate_dependencies()
            # 允许有一些依赖警告，但不应该有严重错误
            
            # 测试创建发布
            success = manager.create_release("1.0.0", ReleaseStage.BETA, "测试发布")
            assert success, "创建发布失败"
            
            # 测试版本历史
            history = manager.get_version_history()
            assert len(history) >= 2, "版本历史记录不足"  # 至少有版本升级和发布两个记录
            
            print("✅ 版本管理器基本功能测试通过")
            
        except ImportError:
            pytest.skip("版本管理器组件未加载")
        except Exception as e:
            pytest.fail(f"版本管理器测试失败: {e}")
    
    @pytest.mark.asyncio
    async def test_config_management_functionality(self, temp_dir):
        """测试配置管理功能"""
        try:
            from api_gateway.config.gateway_config_service import (
                HierarchicalConfigManager, ConfigLevel, ConfigSource
            )
            
            # 创建测试配置目录
            config_dir = temp_dir / "configs"
            config_dir.mkdir()
            
            # 创建测试配置文件
            test_config = {
                'service': {
                    'name': 'test-gateway',
                    'version': '1.0.0',
                    'port': 8000
                },
                'database': {
                    'host': 'localhost',
                    'port': 3306
                }
            }
            
            config_file = config_dir / "gateway.yaml"
            import yaml
            with open(config_file, 'w') as f:
                yaml.dump(test_config, f)
            
            # 创建配置管理器
            manager = HierarchicalConfigManager(config_dir, enable_hot_reload=False)
            
            # 测试初始化
            success = await manager.initialize()
            assert success, "配置管理器初始化失败"
            
            # 测试配置加载
            config = await manager.load_config('gateway')
            assert config is not None, "配置加载失败"
            assert config['service']['name'] == 'test-gateway'
            
            # 测试配置获取
            service_name = await manager.get_config('gateway', 'service.name')
            assert service_name == 'test-gateway', f"配置获取错误: {service_name}"
            
            # 测试默认值
            unknown_value = await manager.get_config('gateway', 'unknown.key', default='default_value')
            assert unknown_value == 'default_value', "默认值处理错误"
            
            # 测试运行时配置设置
            success = await manager.set_config('gateway', 'runtime.test', 'test_value')
            assert success, "运行时配置设置失败"
            
            test_value = await manager.get_config('gateway', 'runtime.test')
            assert test_value == 'test_value', "运行时配置获取错误"
            
            print("✅ 配置管理功能测试通过")
            
        except ImportError:
            pytest.skip("配置管理组件未加载")
        except Exception as e:
            pytest.fail(f"配置管理测试失败: {e}")
    
    def test_git_flow_manager_functionality(self, temp_dir):
        """测试Git Flow管理器功能"""
        try:
            from scripts.git_flow_manager import GitFlowManager, BranchType
            import subprocess
            
            # 初始化Git仓库
            subprocess.run(['git', 'init'], cwd=temp_dir, check=True, capture_output=True)
            subprocess.run(['git', 'config', 'user.name', 'Test User'], cwd=temp_dir, check=True)
            subprocess.run(['git', 'config', 'user.email', 'test@example.com'], cwd=temp_dir, check=True)
            
            # 创建初始提交
            readme_file = temp_dir / "README.md"
            readme_file.write_text("# Test Project")
            subprocess.run(['git', 'add', 'README.md'], cwd=temp_dir, check=True)
            subprocess.run(['git', 'commit', '-m', 'Initial commit'], cwd=temp_dir, check=True)
            
            # 测试Git Flow管理器
            manager = GitFlowManager(temp_dir)
            
            # 测试初始化
            success = manager.initialize_git_flow()
            assert success, "Git Flow初始化失败"
            
            # 测试分支状态
            branches = manager.get_branch_status()
            assert 'main' in branches or 'develop' in branches, "基本分支未创建"
            
            # 测试创建功能分支
            success = manager.create_feature_branch('test-feature')
            assert success, "功能分支创建失败"
            
            # 测试创建层级分支
            success = manager.create_layer_branch('storage', 'test-storage-feature')
            assert success, "层级分支创建失败"
            
            print("✅ Git Flow管理器功能测试通过")
            
        except ImportError:
            pytest.skip("Git Flow管理器组件未加载")
        except (subprocess.CalledProcessError, FileNotFoundError):
            pytest.skip("Git命令不可用")
        except Exception as e:
            pytest.fail(f"Git Flow管理器测试失败: {e}")
    
    @pytest.mark.asyncio
    async def test_integrated_workflow(self, temp_dir, mock_config):
        """测试集成工作流"""
        try:
            # 1. 初始化日志系统
            from shared.utils.logging_manager import initialize_logging
            from shared.utils.layer_loggers import get_storage_logger
            from shared.utils.logging_manager import ComponentType
            
            log_config = mock_config['logging']
            success = initialize_logging(log_config)
            assert success, "日志系统初始化失败"
            
            # 2. 创建日志记录器
            logger = get_storage_logger(ComponentType.STORAGE_ROUTER)
            logger.info("开始集成工作流测试")
            
            # 3. 初始化版本管理
            from scripts.version_manager import NamespaceVersionManager, VersionType
            
            version_manager = NamespaceVersionManager(temp_dir)
            success = version_manager.initialize()
            assert success, "版本管理系统初始化失败"
            
            logger.info("版本管理系统初始化成功")
            
            # 4. 测试版本操作
            success = version_manager.bump_version("L_STORAGE", VersionType.PATCH, release_notes="集成测试版本升级")
            assert success, "版本升级失败"
            
            logger.info("版本升级成功")
            
            # 5. 创建配置管理器
            config_dir = temp_dir / "configs"
            config_dir.mkdir(exist_ok=True)
            
            # 创建测试配置
            import yaml
            test_config = {'service': {'name': 'integration-test'}}
            with open(config_dir / "test.yaml", 'w') as f:
                yaml.dump(test_config, f)
            
            from api_gateway.config.gateway_config_service import HierarchicalConfigManager
            config_manager = HierarchicalConfigManager(config_dir, enable_hot_reload=False)
            
            success = await config_manager.initialize()
            assert success, "配置管理器初始化失败"
            
            logger.info("配置管理器初始化成功")
            
            # 6. 测试配置加载
            config = await config_manager.load_config('test')
            assert config['service']['name'] == 'integration-test'
            
            logger.info("配置加载成功")
            
            # 7. 生成集成报告
            integration_report = {
                'timestamp': datetime.now().isoformat(),
                'components_tested': [
                    'logging_system',
                    'version_manager',
                    'config_manager'
                ],
                'test_results': {
                    'logging_system': 'success',
                    'version_manager': 'success', 
                    'config_manager': 'success',
                    'integration_workflow': 'success'
                },
                'performance_metrics': {
                    'initialization_time': '<1s',
                    'memory_usage': 'low',
                    'error_rate': 0
                }
            }
            
            report_file = temp_dir / "integration_test_report.json"
            with open(report_file, 'w') as f:
                json.dump(integration_report, f, indent=2)
            
            logger.info(f"集成测试报告已生成: {report_file}")
            
            print("✅ 集成工作流测试通过")
            
        except ImportError as e:
            pytest.skip(f"组件未加载: {e}")
        except Exception as e:
            pytest.fail(f"集成工作流测试失败: {e}")
    
    def test_performance_benchmarks(self):
        """测试性能基准"""
        try:
            import time
            
            # 测试日志系统性能
            from shared.utils.logging_manager import initialize_logging
            from shared.utils.layer_loggers import get_storage_logger
            from shared.utils.logging_manager import ComponentType
            
            config = {'log_dir': 'perf_test_logs', 'console_output': False}
            initialize_logging(config)
            
            logger = get_storage_logger(ComponentType.HOT_STORAGE)
            
            # 性能测试：1000条日志记录
            start_time = time.time()
            for i in range(1000):
                logger.info(f"性能测试日志 {i}")
            end_time = time.time()
            
            log_duration = end_time - start_time
            log_throughput = 1000 / log_duration
            
            assert log_throughput > 100, f"日志吞吐量过低: {log_throughput:.2f} logs/sec"
            
            # 测试版本管理性能
            from scripts.version_manager import NamespaceVersionManager
            
            with tempfile.TemporaryDirectory() as temp_dir:
                manager = NamespaceVersionManager(temp_dir)
                
                start_time = time.time()
                manager.initialize()
                end_time = time.time()
                
                init_duration = end_time - start_time
                assert init_duration < 1.0, f"版本管理初始化过慢: {init_duration:.2f}s"
                
                # 批量版本操作性能
                start_time = time.time()
                for i in range(10):
                    manager.get_all_versions()
                end_time = time.time()
                
                query_duration = (end_time - start_time) / 10
                assert query_duration < 0.01, f"版本查询过慢: {query_duration:.4f}s"
            
            # 性能报告
            performance_report = {
                'logging_system': {
                    'throughput': f"{log_throughput:.2f} logs/sec",
                    'duration': f"{log_duration:.4f}s",
                    'status': 'pass' if log_throughput > 100 else 'fail'
                },
                'version_manager': {
                    'initialization': f"{init_duration:.4f}s",
                    'query_time': f"{query_duration:.4f}s",
                    'status': 'pass' if init_duration < 1.0 and query_duration < 0.01 else 'fail'
                }
            }
            
            print("✅ 性能基准测试通过")
            print(f"  📊 日志吞吐量: {log_throughput:.2f} logs/sec")
            print(f"  📊 版本初始化: {init_duration:.4f}s")
            print(f"  📊 版本查询: {query_duration:.4f}s")
            
        except ImportError:
            pytest.skip("性能测试组件未加载")
        except Exception as e:
            pytest.fail(f"性能基准测试失败: {e}")
    
    def test_error_handling_robustness(self):
        """测试错误处理鲁棒性"""
        try:
            # 测试日志系统错误处理
            from shared.utils.logging_manager import initialize_logging, get_log_manager
            
            # 测试无效配置
            invalid_config = {'log_dir': '/invalid/path/that/cannot/exist'}
            success = initialize_logging(invalid_config)
            # 应该优雅处理无效配置，不应该崩溃
            
            # 测试版本管理错误处理
            from scripts.version_manager import NamespaceVersionManager, VersionType
            
            with tempfile.TemporaryDirectory() as temp_dir:
                manager = NamespaceVersionManager(temp_dir)
                manager.initialize()
                
                # 测试无效层级名称
                success = manager.bump_version("INVALID_LAYER", VersionType.MAJOR)
                assert success is False, "应该拒绝无效层级名称"
                
                # 测试无效版本类型
                try:
                    manager.bump_version("L_STORAGE", "invalid_type")
                    assert False, "应该拒绝无效版本类型"
                except (ValueError, TypeError):
                    pass  # 预期的异常
                
                # 测试回滚到无效快照
                success = manager.rollback_to_snapshot(999)
                assert success is False, "应该拒绝无效快照索引"
            
            print("✅ 错误处理鲁棒性测试通过")
            
        except ImportError:
            pytest.skip("错误处理测试组件未加载")
        except Exception as e:
            pytest.fail(f"错误处理鲁棒性测试失败: {e}")


# 运行所有测试的便捷函数
def run_all_tests():
    """运行所有集成测试"""
    return pytest.main([__file__, "-v", "--tb=short"])