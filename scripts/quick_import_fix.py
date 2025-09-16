#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
快速相对导入修复脚本
专门针对五层架构的相对导入模式进行替换
"""

import os
import re
from pathlib import Path

def fix_relative_imports():
    """修复相对导入"""
    base_path = Path("E:/AI/code_2/lianghua/lianghuakaifa_v2")
    
    # 需要处理的文件路径列表 - 基于之前的grep结果
    files_to_fix = [
        # L_ADAPTER层文件
        "L_ADAPTER/trading_adapters/qteasy_adapter/services/qteasy_client.py",
        "L_ADAPTER/trading_adapters/easytrader_adapter/services/easytrader_client.py", 
        "L_ADAPTER/tests/integration/test_data_conversion_integration.py",
        "L_ADAPTER/strategy_adapters/vnpy_adapter/vnpy_adapter.py",
        "L_ADAPTER/strategy_adapters/vnpy_adapter/strategies/cta_strategies/turtle_strategy.py",
        "L_ADAPTER/backtest_adapters/quantaxis_adapter/services/quantaxis_engine.py",
        "L_ADAPTER/strategy_adapters/vnpy_adapter/services/vnpy_engine.py",
        "L_ADAPTER/backtest_adapters/backtrader_adapter/services/backtrader_engine.py",
        "L_ADAPTER/strategy_adapters/finrl_adapter/services/finrl_engine.py",
        "L_ADAPTER/backtest_adapters/backtrader_adapter/backtrader_adapter.py",
        "L_ADAPTER/strategy_adapters/finrl_adapter/finrl_adapter.py",
        "L_ADAPTER/strategy_adapters/finrl_adapter/environments/single_asset_env.py",
        "L_ADAPTER/strategy_adapters/czsc_adapter/services/czsc_engine.py",
        "L_ADAPTER/strategy_adapters/finrl_adapter/environments/base_env.py",
        "L_ADAPTER/broker_adapters/qmt_adapter/services/risk_controller.py",
        "L_ADAPTER/broker_adapters/qmt_adapter/qmt_adapter.py",
        "L_ADAPTER/data_adapters/akshare_adapter/services/akshare_client.py",
        "L_ADAPTER/data_adapters/akshare_adapter/services/market_sentiment_client.py",
        "L_ADAPTER/strategy_adapters/finrl_adapter/agents/ppo_agent.py",
        "L_ADAPTER/data_adapters/qmt_adapter/services/qmt_client.py",
        "L_ADAPTER/data_adapters/qmt_adapter/services/realtime_kline_client.py",
        "L_ADAPTER/data_adapters/enhanced_tushare_adapter.py",
        "L_ADAPTER/data_adapters/tushare_adapter/services/financial_data_client.py",
        "L_ADAPTER/strategy_adapters/finrl_adapter/agents/dqn_agent.py",
        "L_ADAPTER/data_adapters/tushare_adapter/services/tushare_client.py"
    ]
    
    # 替换模式
    replacements = [
        # 三级相对导入
        (r"from \.\.\.base\.services\.base_adapter import", "from L_ADAPTER.base.services.base_adapter import"),
        (r"from \.\.\.base\.interfaces\.trading_interface import", "from L_ADAPTER.base.interfaces.trading_interface import"),
        (r"from \.\.\.base\.interfaces\.strategy_interface import", "from L_ADAPTER.base.interfaces.strategy_interface import"),
        (r"from \.\.\.base\.interfaces\.data_source_interface import", "from L_ADAPTER.base.interfaces.data_source_interface import"),
        (r"from \.\.\.base\.interfaces\.backtest_interface import", "from L_ADAPTER.base.interfaces.backtest_interface import"),
        (r"from \.\.\.base\.models\.response_models import", "from L_ADAPTER.base.models.response_models import"),
        (r"from \.\.\.base\.models\.adapter_models import", "from L_ADAPTER.base.models.adapter_models import"),
        (r"from \.\.\.base\.models\.data_schemas import", "from L_ADAPTER.base.models.data_schemas import"),
        (r"from \.\.\.base\.exceptions\.adapter_exceptions import", "from L_ADAPTER.base.exceptions.adapter_exceptions import"),
        (r"from \.\.\.base\.utils\.data_converter import", "from L_ADAPTER.base.utils.data_converter import"),
        
        # 四级相对导入
        (r"from \.\.\.\.base\.services\.base_adapter import", "from L_ADAPTER.base.services.base_adapter import"),
        (r"from \.\.\.\.base\.exceptions\.adapter_exceptions import", "from L_ADAPTER.base.exceptions.adapter_exceptions import"),
        (r"from \.\.\.\.base\.models\.adapter_models import", "from L_ADAPTER.base.models.adapter_models import"),
        
        # 跨层引用修复
        (r"from \.\.\.base\.interfaces\.service_interface import", "from L_ADAPTER.base.interfaces.service_interface import"),
        (r"from \.\.\.base\.services\.base_service import", "from L_ADAPTER.base.services.base_service import"),
        (r"from \.\.\.base\.decorators\.service_decorators import", "from L_ADAPTER.base.decorators.service_decorators import"),
        
        # 修复跨层引用为绝对路径
        (r"from \.\.\.L_SERVICE\.", "from L_SERVICE."),
        (r"from \.\.\.L_STORAGE\.", "from L_STORAGE."),
        (r"from \.\.\.config import", "from config.configuration_manager import"),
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
    
    print(f"\n📊 总计处理了 {processed_count} 个文件")
    
if __name__ == "__main__":
    fix_relative_imports()