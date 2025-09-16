#!/usr/bin/env python3

"""最终清理脚本 - 处理剩余的相对导入"""

import re
from pathlib import Path

def final_cleanup():
    """最终清理剩余的相对导入"""
    base_path = Path("E:/AI/code_2/lianghua/lianghuakaifa_v2")
    
    # 剩余需要处理的文件
    files_to_fix = [
        "tests/test_phase45_comprehensive.py",
        "L_ADAPTER/tests/integration/test_data_conversion_integration.py",
        "L_ADAPTER/strategy_adapters/finrl_adapter/agents/ddpg_agent.py",
        "L_ADAPTER/strategy_adapters/finrl_adapter/agents/a3c_agent.py",
        "L_SERVICE/tests/test_fusion_validation_suite.py",
        "L_SERVICE/portfolio_service/interfaces/portfolio_interfaces.py",
        "L_SERVICE/portfolio_service/optimizers/performance_analyzer.py",
        "L_SERVICE/portfolio_service/optimizers/rebalancer.py"
    ]
    
    # 通用替换规则
    replacements = [
        # 跨层引用修复
        (r"from \.\.L_ADAPTER\.", "from L_ADAPTER."),
        (r"from \.\.L_SERVICE\.", "from L_SERVICE."),
        (r"from \.\.L_STORAGE\.", "from L_STORAGE."),
        (r"from \.\.L_GATEWAY\.", "from L_GATEWAY."),
        (r"from \.\.shared\.", "from shared."),
        (r"from \.\.config\.", "from config."),
        
        # 四级相对导入
        (r"from \.\.\.\.base\.services\.base_adapter import", "from L_ADAPTER.base.services.base_adapter import"),
        (r"from \.\.\.\.base\.models\.adapter_models import", "from L_ADAPTER.base.models.adapter_models import"),
        (r"from \.\.\.\.base\.exceptions\.adapter_exceptions import", "from L_ADAPTER.base.exceptions.adapter_exceptions import"),
        
        # 三级相对导入
        (r"from \.\.\.base\.exceptions\.conversion_exceptions import", "from L_ADAPTER.base.exceptions.conversion_exceptions import"),
        (r"from \.\.\.base\.interfaces\.service_interface import", "from L_SERVICE.base.interfaces.service_interface import"),
        (r"from \.\.\.base\.decorators\.service_decorators import", "from L_SERVICE.base.decorators.service_decorators import"),
        (r"from \.\.\.config\.service_config import", "from L_SERVICE.config.service_config import"),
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
    
    print(f"\n📊 最终清理总计处理了 {processed_count} 个文件")

if __name__ == "__main__":
    final_cleanup()