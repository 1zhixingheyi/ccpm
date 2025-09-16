#!/usr/bin/env python3

"""处理剩余的L_SERVICE风险服务模块相对导入"""

import re
from pathlib import Path

def fix_risk_service_imports():
    """修复风险服务模块的相对导入"""
    base_path = Path("E:/AI/code_2/lianghua/lianghuakaifa_v2")
    
    files_to_fix = [
        "L_SERVICE/risk_service/risk_attribution_engine.py",
        "L_SERVICE/risk_service/services/var_calculator.py",
        "L_SERVICE/risk_service/services/realtime_risk.py", 
        "L_SERVICE/risk_service/services/pre_trade_risk.py",
        "L_SERVICE/risk_service/interfaces/risk_interface.py",
        "L_SERVICE/risk_service/services/personal_stop_loss_service.py",
        "L_SERVICE/risk_service/services/personal_risk_manager.py"
    ]
    
    replacements = [
        (r"from \.\.\.shared\.models\.base import", "from shared.models.base import"),
        (r"from \.\.\.shared\.models\.risk_models import", "from shared.models.risk_models import"),
        (r"from \.\.\.shared\.utils\.async_cache import", "from shared.utils.async_cache import"),
        (r"from \.\.\.shared\.utils\.performance import", "from shared.utils.performance import"),
        (r"from \.\.\.base\.services\.base_service import", "from L_SERVICE.base.services.base_service import"),
        (r"from \.\.\.base\.interfaces\.service_interface import", "from L_SERVICE.base.interfaces.service_interface import"),
    ]
    
    processed_count = 0
    for file_path in files_to_fix:
        full_path = base_path / file_path
        if not full_path.exists():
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
            
            if content != original_content:
                with open(full_path, 'w', encoding='utf-8') as f:
                    f.write(content)
                print(f"✅ 已更新: {file_path} (修改 {changes_made} 处)")
                processed_count += 1
            
        except Exception as e:
            print(f"❌ 处理文件出错 {file_path}: {e}")
    
    print(f"\n📊 风险服务模块总计处理了 {processed_count} 个文件")

if __name__ == "__main__":
    fix_risk_service_imports()