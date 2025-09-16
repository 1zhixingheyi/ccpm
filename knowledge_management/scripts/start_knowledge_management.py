#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
File: start_knowledge_management.py
Author: 量化交易系统 - 知识管理启动器
Created: 2025-09-11
Version: 1.0.0

Description:
    知识管理系统一键启动脚本
    集成Neo4j + 自动化工作流，快速部署知识管理体系
"""

import os
import sys
import logging
import subprocess
import time
from pathlib import Path
from typing import Dict, List

# 添加项目根目录到路径
project_root = Path(__file__).parent.parent.parent
sys.path.append(str(project_root))

logger = logging.getLogger(__name__)

class KnowledgeManagementStarter:
    """知识管理系统启动器"""
    
    def __init__(self):
        self.project_root = project_root
        self.scripts_dir = self.project_root / "scripts"
        
    def check_prerequisites(self) -> Dict[str, bool]:
        """检查前置条件"""
        checks = {}
        
        # 检查Neo4j连接
        try:
            from config.neo4j_config import get_neo4j_config
            from neo4j import GraphDatabase
            
            config = get_neo4j_config()
            driver = GraphDatabase.driver(config.uri, auth=(config.user, config.password))
            
            with driver.session() as session:
                session.run("RETURN 1")
            driver.close()
            
            checks["Neo4j连接"] = True
            logger.info("✅ Neo4j连接正常")
            
        except Exception as e:
            checks["Neo4j连接"] = False
            logger.error(f"❌ Neo4j连接失败: {e}")
        
        # 检查Python依赖
        required_packages = [
            'neo4j', 'markdown', 'pydantic', 'pathlib'
        ]
        
        missing_packages = []
        for package in required_packages:
            try:
                __import__(package.replace('-', '_'))
                checks[f"包:{package}"] = True
            except ImportError:
                checks[f"包:{package}"] = False
                missing_packages.append(package)
        
        if missing_packages:
            logger.warning(f"缺少依赖包: {missing_packages}")
            logger.info(f"安装命令: pip install {' '.join(missing_packages)}")
        
        # 检查目录结构
        required_dirs = [
            "scripts", "config", "docs", "cache"
        ]
        
        for dir_name in required_dirs:
            dir_path = self.project_root / dir_name
            checks[f"目录:{dir_name}"] = dir_path.exists()
            if not dir_path.exists():
                logger.warning(f"目录不存在: {dir_path}")
                dir_path.mkdir(parents=True, exist_ok=True)
                logger.info(f"创建目录: {dir_path}")
        
        return checks
    
    def initialize_neo4j_graph(self):
        """初始化Neo4j知识图谱"""
        try:
            logger.info("开始初始化Neo4j知识图谱...")
            
            init_script = self.scripts_dir / "knowledge_graph_init.py"
            if not init_script.exists():
                logger.error(f"初始化脚本不存在: {init_script}")
                return False
            
            # 执行初始化脚本
            result = subprocess.run([
                sys.executable, str(init_script)
            ], capture_output=True, text=True, cwd=str(self.project_root))
            
            if result.returncode == 0:
                logger.info("✅ Neo4j知识图谱初始化成功")
                logger.info(result.stdout)
                return True
            else:
                logger.error(f"❌ Neo4j知识图谱初始化失败: {result.stderr}")
                return False
                
        except Exception as e:
            logger.error(f"初始化Neo4j知识图谱时发生错误: {e}")
            return False
    
    def run_initial_sync(self):
        """执行初始同步"""
        try:
            logger.info("开始执行初始知识同步...")
            
            sync_script = self.scripts_dir / "knowledge_sync.py"
            if not sync_script.exists():
                logger.error(f"同步脚本不存在: {sync_script}")
                return False
            
            # 强制扫描所有文件进行初始同步
            result = subprocess.run([
                sys.executable, str(sync_script), "--force-scan"
            ], capture_output=True, text=True, cwd=str(self.project_root))
            
            if result.returncode == 0:
                logger.info("✅ 初始知识同步成功")
                logger.info(result.stdout)
                return True
            else:
                logger.error(f"❌ 初始知识同步失败: {result.stderr}")
                return False
                
        except Exception as e:
            logger.error(f"执行初始同步时发生错误: {e}")
            return False
    
    def setup_obsidian_vault(self):
        """设置Obsidian知识库"""
        obsidian_vault = Path("E:/AI/知识库/量化交易")
        
        if not obsidian_vault.exists():
            logger.info(f"创建Obsidian知识库目录: {obsidian_vault}")
            obsidian_vault.mkdir(parents=True, exist_ok=True)
        
        # 创建基础目录结构
        dirs_to_create = [
            "01_策略开发/策略文档",
            "01_策略开发/回测结果", 
            "01_策略开发/优化记录",
            "02_系统架构/L_UI层",
            "02_系统架构/L_GATEWAY层",
            "02_系统架构/L_SERVICE层",
            "02_系统架构/L_ADAPTER层",
            "02_系统架构/L_STORAGE层",
            "03_数据源管理/Tushare接口",
            "03_数据源管理/AKShare接口",
            "03_数据源管理/自定义数据源",
            "04_问题解决/技术问题",
            "04_问题解决/业务问题",
            "04_问题解决/性能优化",
            "05_项目管理/开发日志",
            "05_项目管理/版本记录",
            "05_项目管理/团队协作",
            "reports",
            "templates"
        ]
        
        for dir_path in dirs_to_create:
            full_path = obsidian_vault / dir_path
            full_path.mkdir(parents=True, exist_ok=True)
        
        # 创建README文件
        readme_content = """# 量化交易知识库

本知识库采用Neo4j + Obsidian的现代知识管理架构，为量化交易项目提供智能化的知识管理服务。

## 🏗️ 目录结构

- **01_策略开发/**: 量化策略相关文档和代码
  - 策略文档/: 策略设计文档和说明
  - 回测结果/: 策略回测数据和分析
  - 优化记录/: 策略优化过程记录

- **02_系统架构/**: 五层架构相关文档
  - L_UI层/: 用户界面层设计和实现
  - L_GATEWAY层/: API网关层配置和文档
  - L_SERVICE层/: 业务服务层逻辑和文档
  - L_ADAPTER层/: 适配器层集成和配置
  - L_STORAGE层/: 存储层设计和优化

- **03_数据源管理/**: 数据源集成和管理
  - Tushare接口/: Tushare数据接口使用文档
  - AKShare接口/: AKShare数据接口使用文档
  - 自定义数据源/: 自定义数据源开发文档

- **04_问题解决/**: 问题记录和解决方案
  - 技术问题/: 技术问题和解决方案
  - 业务问题/: 业务逻辑问题和处理
  - 性能优化/: 性能问题和优化记录

- **05_项目管理/**: 项目管理和协作
  - 开发日志/: 日常开发记录
  - 版本记录/: 版本更新和变更记录
  - 团队协作/: 团队协作和沟通记录

## 🔗 Neo4j连接信息

- **URI**: bolt://localhost:7687
- **用户名**: neo4j
- **密码**: liuyan860721
- **数据库**: lianghuakaifa

## 🚀 快速开始

1. 启动Neo4j Desktop，确保`lianghuakaifa`项目正常运行
2. 运行知识管理初始化脚本
3. 使用Obsidian打开本知识库
4. 开始创建和管理你的量化交易知识

## 🔄 自动化工作流

系统支持以下自动化功能：

- **文件变更检测**: 自动检测项目文件变更并同步到Neo4j
- **知识图谱更新**: 自动维护代码、文档、策略之间的关系
- **报告生成**: 定期生成知识图谱统计报告
- **智能分类**: 基于内容自动对文档和代码进行分类

## 📊 使用建议

1. **策略开发**: 使用模板创建标准化的策略文档
2. **问题记录**: 及时记录遇到的问题和解决方案
3. **知识关联**: 利用双向链接建立知识间的关联
4. **定期维护**: 定期运行同步脚本保持知识图谱更新

---
*本知识库由量化交易知识管理系统自动生成和维护*
"""
        
        readme_file = obsidian_vault / "README.md"
        if not readme_file.exists():
            with open(readme_file, 'w', encoding='utf-8') as f:
                f.write(readme_content)
        
        logger.info(f"✅ Obsidian知识库设置完成: {obsidian_vault}")
        return True
    
    def create_scheduled_task(self):
        """创建定时任务脚本"""
        # 创建Windows批处理脚本
        bat_script_content = f'''@echo off
echo 正在运行知识管理同步...
cd /d "{self.project_root}"
python scripts\\knowledge_sync.py
if %errorlevel% equ 0 (
    echo 知识同步完成
) else (
    echo 知识同步失败
)
pause
'''
        
        bat_file = self.project_root / "运行知识同步.bat"
        with open(bat_file, 'w', encoding='gbk') as f:
            f.write(bat_script_content)
        
        logger.info(f"✅ 创建定时任务脚本: {bat_file}")
        
        # 创建Python调度脚本
        scheduler_content = f'''#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
定时知识同步调度器
每天定时运行知识同步任务
"""

import schedule
import time
import subprocess
import sys
from pathlib import Path

project_root = Path("{self.project_root}")

def run_knowledge_sync():
    """运行知识同步"""
    try:
        result = subprocess.run([
            sys.executable, 
            str(project_root / "scripts" / "knowledge_sync.py")
        ], cwd=str(project_root))
        
        if result.returncode == 0:
            print("知识同步成功")
        else:
            print("知识同步失败")
    except Exception as e:
        print(f"运行知识同步时出错: {{e}}")

# 设置定时任务
schedule.every().day.at("20:00").do(run_knowledge_sync)  # 每天晚上8点
schedule.every().monday.at("09:00").do(run_knowledge_sync)  # 每周一上午9点

print("知识管理定时任务已启动...")
print("每天20:00和每周一09:00自动运行知识同步")
print("按Ctrl+C退出")

try:
    while True:
        schedule.run_pending()
        time.sleep(60)  # 每分钟检查一次
except KeyboardInterrupt:
    print("\\n定时任务已停止")
'''
        
        scheduler_file = self.project_root / "scripts" / "knowledge_scheduler.py"
        with open(scheduler_file, 'w', encoding='utf-8') as f:
            f.write(scheduler_content)
        
        logger.info(f"✅ 创建定时调度脚本: {scheduler_file}")
    
    def show_success_summary(self):
        """显示成功摘要"""
        print("\\n" + "="*60)
        print("🎉 知识管理系统启动成功！")
        print("="*60)
        
        print(f"""
📍 项目信息:
   项目路径: {self.project_root}
   知识库路径: E:/AI/知识库/量化交易

🔗 Neo4j连接信息:
   URL: http://localhost:7474
   用户名: neo4j
   密码: liuyan860721
   项目: lianghuakaifa

🚀 下一步操作:
   1. 打开Neo4j Browser查看知识图谱
   2. 用Obsidian打开知识库开始记录
   3. 运行 "运行知识同步.bat" 手动同步
   4. 运行 "python scripts/knowledge_scheduler.py" 启动定时同步

📊 常用命令:
   手动同步: python scripts/knowledge_sync.py
   仅生成报告: python scripts/knowledge_sync.py --report-only
   强制全量同步: python scripts/knowledge_sync.py --force-scan

💡 使用提示:
   - 在Obsidian中使用[[]]创建双向链接
   - 策略文档请使用提供的模板
   - 问题记录请及时更新到知识库
   - 定期查看生成的知识图谱报告
        """)
        
        print("="*60)
    
    def start_system(self):
        """启动知识管理系统"""
        try:
            logger.info("🚀 开始启动知识管理系统...")
            
            # 1. 检查前置条件
            logger.info("1. 检查前置条件...")
            checks = self.check_prerequisites()
            failed_checks = [name for name, status in checks.items() if not status]
            
            if failed_checks:
                logger.error(f"❌ 前置条件检查失败: {failed_checks}")
                logger.error("请解决上述问题后重试")
                return False
            
            logger.info("✅ 前置条件检查通过")
            
            # 2. 初始化Neo4j知识图谱
            logger.info("2. 初始化Neo4j知识图谱...")
            if not self.initialize_neo4j_graph():
                return False
            
            # 3. 设置Obsidian知识库
            logger.info("3. 设置Obsidian知识库...")
            self.setup_obsidian_vault()
            
            # 4. 执行初始同步
            logger.info("4. 执行初始同步...")
            if not self.run_initial_sync():
                logger.warning("⚠️ 初始同步失败，但系统仍可使用")
            
            # 5. 创建定时任务
            logger.info("5. 创建定时任务...")
            self.create_scheduled_task()
            
            # 6. 显示成功摘要
            self.show_success_summary()
            
            return True
            
        except Exception as e:
            logger.error(f"❌ 启动知识管理系统失败: {e}")
            return False

def main():
    """主函数"""
    import argparse
    
    parser = argparse.ArgumentParser(description="知识管理系统启动器")
    parser.add_argument("--skip-init", action="store_true", help="跳过Neo4j初始化")
    parser.add_argument("--skip-sync", action="store_true", help="跳过初始同步")
    
    args = parser.parse_args()
    
    # 配置日志
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(levelname)s - %(message)s'
    )
    
    try:
        starter = KnowledgeManagementStarter()
        success = starter.start_system()
        
        if success:
            logger.info("🎉 知识管理系统启动完成！")
        else:
            logger.error("❌ 知识管理系统启动失败")
            sys.exit(1)
            
    except Exception as e:
        logger.error(f"启动过程中发生错误: {e}")
        sys.exit(1)

if __name__ == "__main__":
    main()