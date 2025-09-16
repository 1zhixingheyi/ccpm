#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
L_SERVICE层相对导入修复脚本
"""

import os
import re
from pathlib import Path

def fix_l_service_imports():
    """修复L_SERVICE层的相对导入"""
    base_path = Path("E:/AI/code_2/lianghua/lianghuakaifa_v2")
    
    # 基于grep结果的文件列表
    files_to_fix = [
        "L_SERVICE/trading_service/unified_trading_interface.py",
        "L_SERVICE/trading_service/services/trading_service.py", 
        "L_SERVICE/notification_service/services/notification_service.py",
        "L_SERVICE/trading_service/interfaces/trading_interfaces.py",
        "L_SERVICE/financial_data_service/services/financial_data_service.py",
        "L_SERVICE/financial_data_service/models/financial_models.py",
        "L_SERVICE/financial_data_service/interfaces/financial_interface.py",
        "L_SERVICE/backtest_service/services/backtest_service.py",
        "L_SERVICE/tests/e2e/test_fusion_system_e2e.py",
        "L_SERVICE/api/controllers/risk_controller.py",
        "L_SERVICE/market_data_service/engines/enhanced_tushare_engine.py",
        "L_SERVICE/market_data_service/engines/enhanced_engine_factory.py",
        "L_SERVICE/api/controllers/market_data_controller.py",
        "L_SERVICE/strategy_service/services/strategy_service.py",
        "L_SERVICE/tests/test_fusion_validation_suite.py",
        "L_SERVICE/market_data_service/core/enhanced_intelligent_router.py",
        "L_SERVICE/market_data_service/core/enhanced_data_manager.py",
        "L_SERVICE/market_data_service/services/realtime_kline_service.py",
        "L_SERVICE/market_data_service/quality/quality_monitoring_manager.py",
        "L_SERVICE/market_data_service/services/market_data_service.py",
        "L_SERVICE/market_data_service/quality/enhanced_quality_controller.py",
        "L_SERVICE/tests/performance/test_fusion_system_performance.py",
        "L_SERVICE/market_data_service/monitoring/enhanced_performance_monitor.py",
        "L_SERVICE/portfolio_service/services/portfolio_service.py",
        "L_SERVICE/tests/integration/test_api_endpoints_integration.py",
        "L_SERVICE/tests/integration/test_fusion_system_integration.py",
        "L_SERVICE/portfolio_service/adapters/storage_adapter.py",
        "L_SERVICE/portfolio_service/optimizers/risk_parity_optimizer.py",
        "L_SERVICE/risk_service/var_cvar_risk_engine.py",
        "L_SERVICE/portfolio_service/optimizers/risk_attributor.py"
    ]
    
    # 替换模式
    replacements = [
        # 基础服务相关导入
        (r"from \.\.\.base\.services\.base_service import", "from L_SERVICE.base.services.base_service import"),
        (r"from \.\.\.base\.interfaces\.service_interface import", "from L_SERVICE.base.interfaces.service_interface import"),
        (r"from \.\.\.base\.decorators\.service_decorators import", "from L_SERVICE.base.decorators.service_decorators import"),
        (r"from \.\.\.base\.decorators\.cache_decorators import", "from L_SERVICE.base.decorators.cache_decorators import"),
        (r"from \.\.\.base\.exceptions\.service_exceptions import", "from L_SERVICE.base.exceptions.service_exceptions import"),
        (r"from \.\.\.base\.event_bus import", "from L_SERVICE.base.event_bus import"),
        (r"from \.\.\.base\.services\.event_bus import", "from L_SERVICE.base.services.event_bus import"),
        
        # 模型相关导入
        (r"from \.\.\.base\.models\.service_models import", "from L_SERVICE.base.models.service_models import"),
        (r"from \.\.\.base\.models\.event_models import", "from L_SERVICE.base.models.event_models import"),
        
        # 服务间引用
        (r"from \.\.\.market_data_service\.services\.realtime_kline_service import", "from L_SERVICE.market_data_service.services.realtime_kline_service import"),
        (r"from \.\.\.market_data_service\.services\.high_value_analysis_engine import", "from L_SERVICE.market_data_service.services.high_value_analysis_engine import"),
        (r"from \.\.\.strategy_service\.services\.strategy_execution_engine import", "from L_SERVICE.strategy_service.services.strategy_execution_engine import"),
        (r"from \.\.\.market_data_service\.services\.market_data_service import", "from L_SERVICE.market_data_service.services.market_data_service import"),
        (r"from \.\.\.market_data_service\.models\.market_models import", "from L_SERVICE.market_data_service.models.market_models import"),
        (r"from \.\.\.base\.services\.service_registry import", "from L_SERVICE.base.services.service_registry import"),
        (r"from \.\.\.risk_service\.services\.var_calculator import", "from L_SERVICE.risk_service.services.var_calculator import"),
        (r"from \.\.\.risk_service\.models\.risk_models import", "from L_SERVICE.risk_service.models.risk_models import"),
        
        # 核心引擎和工厂
        (r"from \.\.\.market_data_service\.core\.", "from L_SERVICE.market_data_service.core."),
        (r"from \.\.\.market_data_service\.engines\.", "from L_SERVICE.market_data_service.engines."),
        (r"from \.\.\.market_data_service\.quality\.", "from L_SERVICE.market_data_service.quality."),
        (r"from \.\.\.market_data_service\.monitoring\.", "from L_SERVICE.market_data_service.monitoring."),
        
        # 控制器相关导入
        (r"from \.\.\.api\.controllers\.", "from L_SERVICE.api.controllers."),
        (r"from \.\.\.api\.models\.api_models import", "from L_SERVICE.api.models.api_models import"),
        
        # 回测和组合服务
        (r"from \.\.\.\.backtest_service\.models\.backtest_models import", "from L_SERVICE.backtest_service.models.backtest_models import"),
        (r"from \.\.\.\.portfolio_service\.models\.portfolio_models import", "from L_SERVICE.portfolio_service.models.portfolio_models import"),
        (r"from \.\.\.\.risk_service\.models\.risk_models import", "from L_SERVICE.risk_service.models.risk_models import"),
        (r"from \.\.\.\.base\.models\.service_models import", "from L_SERVICE.base.models.service_models import"),
        (r"from \.\.\.\.config\.service_config import", "from L_SERVICE.config.service_config import"),
        
        # 跨层引用修复
        (r"from \.\.\.\.L_ADAPTER\.", "from L_ADAPTER."),
        (r"from \.\.\.\.L_STORAGE\.", "from L_STORAGE."),
        (r"from \.\.\.\.config import", "from config.configuration_manager import"),
        
        # shared模块引用
        (r"from \.\.\.shared\.models\.base import", "from shared.models.base import"),
        (r"from \.\.\.shared\.models\.risk_models import", "from shared.models.risk_models import"),
        (r"from \.\.\.shared\.utils\.async_cache import", "from shared.utils.async_cache import"),
        (r"from \.\.\.shared\.utils\.performance import", "from shared.utils.performance import"),
    ]
    
    processed_count = 0
    for file_path in files_to_fix:
        full_path = base_path / file_path
        if not full_path.exists():
            print(f"文件不存在: {full_path}")
            continue
            
        try:
            with open(full_path, 'r', encoding='utf-8') as f:
                content = f.read()
            
            original_content = content
            changes_made = 0
            
            for pattern, replacement in replacements:
                new_content, count = re.subn(pattern, replacement, content)
                if count > 0:
                    content = new_content
                    changes_made += count
                    print(f"  {file_path}: 替换 {count} 个 {pattern}")
            
            if content != original_content:
                with open(full_path, 'w', encoding='utf-8') as f:
                    f.write(content)
                print(f"✅ 已更新: {file_path} (修改 {changes_made} 处)")
                processed_count += 1
            
        except Exception as e:
            print(f"❌ 处理文件出错 {file_path}: {e}")
    
    print(f"\n📊 L_SERVICE层总计处理了 {processed_count} 个文件")
    
if __name__ == "__main__":
    fix_l_service_imports()