#!/usr/bin/env python3
"""
快速启动脚本 - 便利入口
将常用的设置脚本聚合到项目根目录，方便用户使用

File Version: v1.0
Created Date: 2025-08-29
Author: 系统架构优化专家
Purpose: 提供便利的快速启动入口，减少路径复杂性
"""

import sys
import subprocess
from pathlib import Path

def main():
    """主入口 - 调用实际的环境配置脚本"""
    project_root = Path(__file__).parent
    setup_script = project_root / "scripts" / "setup" / "setup_dev_environment.py"
    
    if not setup_script.exists():
        print(f"❌ 环境配置脚本不存在: {setup_script}")
        print("请确认项目完整性")
        sys.exit(1)
    
    print("🚀 启动环境配置...")
    print(f"📂 调用脚本: {setup_script}")
    
    # 将所有命令行参数传递给实际的配置脚本
    try:
        result = subprocess.run([
            sys.executable, str(setup_script)
        ] + sys.argv[1:], check=False)
        
        sys.exit(result.returncode)
        
    except KeyboardInterrupt:
        print("\n用户中断操作")
        sys.exit(1)
    except Exception as e:
        print(f"❌ 执行失败: {e}")
        sys.exit(1)

if __name__ == "__main__":
    main()