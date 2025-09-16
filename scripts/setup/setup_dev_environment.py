#!/usr/bin/env python3
"""
开发环境自动化配置脚本
快速配置完整的开发和测试环境

File Version: v1.0
Created Date: 2025-08-29
Author: 环境配置自动化专家
Purpose: 自动化配置开发环境，确保环境一致性
"""

import os
import sys
import subprocess
import shutil
from pathlib import Path
from typing import List, Optional
import argparse
import logging
from dataclasses import dataclass

# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

@dataclass
class EnvironmentConfig:
    """环境配置参数"""
    python_version: str = "3.9"
    project_root: Path = Path(__file__).parent
    venv_path: Path = Path(__file__).parent / ".venv"
    requirements_file: str = "requirements-dev.txt"
    install_quantlibs: bool = False
    setup_pre_commit: bool = True
    setup_jupyter: bool = True
    verify_databases: bool = True

class EnvironmentSetup:
    """开发环境配置管理器"""
    
    def __init__(self, config: EnvironmentConfig):
        self.config = config
        self.project_root = config.project_root
        
    def check_python_version(self) -> bool:
        """检查Python版本"""
        version = sys.version_info
        logger.info(f"当前Python版本: {version.major}.{version.minor}.{version.micro}")
        
        if version < (3, 9):
            logger.error("Python版本过低，需要3.9+")
            return False
        return True
    
    def create_virtual_environment(self) -> bool:
        """创建虚拟环境"""
        try:
            if self.config.venv_path.exists():
                logger.info("虚拟环境已存在，跳过创建")
                return True
                
            logger.info("创建虚拟环境...")
            subprocess.run([
                sys.executable, "-m", "venv", str(self.config.venv_path)
            ], check=True, cwd=self.project_root)
            
            logger.info("✅ 虚拟环境创建成功")
            return True
            
        except subprocess.CalledProcessError as e:
            logger.error(f"创建虚拟环境失败: {e}")
            return False
    
    def get_pip_executable(self) -> Path:
        """获取pip可执行文件路径"""
        if os.name == 'nt':  # Windows
            return self.config.venv_path / "Scripts" / "pip.exe"
        else:  # Linux/Mac
            return self.config.venv_path / "bin" / "pip"
    
    def install_dependencies(self) -> bool:
        """安装项目依赖"""
        try:
            pip_exe = self.get_pip_executable()
            
            # 升级pip
            logger.info("升级pip...")
            subprocess.run([
                str(pip_exe), "install", "--upgrade", "pip"
            ], check=True)
            
            # 安装开发依赖
            requirements_path = self.project_root / self.config.requirements_file
            if not requirements_path.exists():
                logger.warning(f"依赖文件不存在: {requirements_path}")
                return False
                
            logger.info(f"安装依赖: {self.config.requirements_file}")
            subprocess.run([
                str(pip_exe), "install", "-r", str(requirements_path)
            ], check=True)
            
            # 安装项目本身（开发模式）
            logger.info("安装项目（开发模式）...")
            subprocess.run([
                str(pip_exe), "install", "-e", "."
            ], check=True, cwd=self.project_root)
            
            logger.info("✅ 依赖安装完成")
            return True
            
        except subprocess.CalledProcessError as e:
            logger.error(f"安装依赖失败: {e}")
            return False
    
    def install_quantitative_libraries(self) -> bool:
        """安装量化交易库（可选）"""
        if not self.config.install_quantlibs:
            return True
            
        try:
            pip_exe = self.get_pip_executable()
            
            # 量化库列表（按稳定性排序）
            quant_libs = [
                "akshare>=1.12.0",
                "tushare>=1.2.89", 
                "backtrader>=1.9.78.123",
                "czsc>=0.9.25",
                # "vnpy>=3.8.0",  # 可能需要额外配置
                # "finrl>=0.3.6", # 依赖较重
            ]
            
            logger.info("安装量化交易库...")
            for lib in quant_libs:
                try:
                    logger.info(f"安装 {lib}")
                    subprocess.run([
                        str(pip_exe), "install", lib
                    ], check=True, timeout=300)
                except subprocess.CalledProcessError as e:
                    logger.warning(f"安装 {lib} 失败: {e}")
                    continue
                    
            logger.info("✅ 量化库安装完成")
            return True
            
        except Exception as e:
            logger.error(f"安装量化库失败: {e}")
            return False
    
    def setup_pre_commit_hooks(self) -> bool:
        """配置Git pre-commit钩子"""
        if not self.config.setup_pre_commit:
            return True
            
        try:
            # 创建.pre-commit-config.yaml
            pre_commit_config = """
repos:
  - repo: https://github.com/pre-commit/pre-commit-hooks
    rev: v4.5.0
    hooks:
      - id: trailing-whitespace
      - id: end-of-file-fixer
      - id: check-yaml
      - id: check-added-large-files
        
  - repo: https://github.com/psf/black
    rev: 23.11.0
    hooks:
      - id: black
        language_version: python3
        
  - repo: https://github.com/pycqa/isort
    rev: 5.12.0
    hooks:
      - id: isort
        name: isort (python)
        
  - repo: https://github.com/pycqa/flake8
    rev: 6.1.0
    hooks:
      - id: flake8
        additional_dependencies: [flake8-docstrings]
"""
            
            config_path = self.project_root / ".pre-commit-config.yaml"
            with open(config_path, 'w', encoding='utf-8') as f:
                f.write(pre_commit_config.strip())
                
            logger.info("✅ Pre-commit配置完成")
            return True
            
        except Exception as e:
            logger.error(f"配置pre-commit失败: {e}")
            return False
    
    def setup_jupyter_environment(self) -> bool:
        """配置Jupyter环境"""
        if not self.config.setup_jupyter:
            return True
            
        try:
            pip_exe = self.get_pip_executable()
            
            # 安装Jupyter内核
            python_exe = self.get_pip_executable().parent / "python.exe" if os.name == 'nt' else self.get_pip_executable().parent / "python"
            
            subprocess.run([
                str(python_exe), "-m", "ipykernel", "install", 
                "--user", "--name", "lianghuakaifa_v2", 
                "--display-name", "Python (lianghuakaifa_v2)"
            ], check=True)
            
            logger.info("✅ Jupyter环境配置完成")
            return True
            
        except subprocess.CalledProcessError as e:
            logger.error(f"配置Jupyter失败: {e}")
            return False
    
    def verify_database_connections(self) -> bool:
        """验证数据库连接"""
        if not self.config.verify_databases:
            return True
            
        logger.info("验证数据库连接...")
        
        # 这里应该调用数据库检查脚本
        database_check_script = self.project_root / "scripts" / "check_databases.py"
        if database_check_script.exists():
            try:
                python_exe = self.get_pip_executable().parent / "python.exe" if os.name == 'nt' else self.get_pip_executable().parent / "python"
                result = subprocess.run([
                    str(python_exe), str(database_check_script)
                ], capture_output=True, text=True, cwd=self.project_root)
                
                if result.returncode == 0:
                    logger.info("✅ 数据库连接验证通过")
                    return True
                else:
                    logger.warning(f"数据库连接验证失败: {result.stderr}")
                    return False
                    
            except Exception as e:
                logger.warning(f"数据库验证脚本执行失败: {e}")
                return False
        else:
            logger.warning("数据库检查脚本不存在，跳过验证")
            return True
    
    def create_environment_info(self) -> None:
        """创建环境信息文件"""
        try:
            pip_exe = self.get_pip_executable()
            
            # 获取已安装包列表
            result = subprocess.run([
                str(pip_exe), "list", "--format=freeze"
            ], capture_output=True, text=True, check=True)
            
            env_info = f"""# 开发环境信息
# 生成时间: {__import__('datetime').datetime.now().isoformat()}
# Python版本: {sys.version}
# 项目路径: {self.project_root}
# 虚拟环境: {self.config.venv_path}

# 已安装包列表:
{result.stdout}
"""
            
            info_path = self.project_root / "environment_info.txt"
            with open(info_path, 'w', encoding='utf-8') as f:
                f.write(env_info)
                
            logger.info(f"✅ 环境信息已保存到: {info_path}")
            
        except Exception as e:
            logger.error(f"创建环境信息失败: {e}")
    
    def run_setup(self) -> bool:
        """执行完整的环境配置"""
        logger.info("🚀 开始配置开发环境...")
        
        steps = [
            ("检查Python版本", self.check_python_version),
            ("创建虚拟环境", self.create_virtual_environment),
            ("安装项目依赖", self.install_dependencies),
            ("安装量化库", self.install_quantitative_libraries),
            ("配置Pre-commit", self.setup_pre_commit_hooks),
            ("配置Jupyter", self.setup_jupyter_environment),
            ("验证数据库连接", self.verify_database_connections),
        ]
        
        success = True
        for step_name, step_func in steps:
            logger.info(f"执行步骤: {step_name}")
            if not step_func():
                logger.error(f"步骤失败: {step_name}")
                success = False
                # 继续执行其他步骤，不中断
        
        if success:
            self.create_environment_info()
            logger.info("🎉 开发环境配置完成！")
            self.print_usage_instructions()
        else:
            logger.warning("⚠️ 环境配置完成，但有部分步骤失败")
            
        return success
    
    def print_usage_instructions(self) -> None:
        """打印使用说明"""
        activation_cmd = (
            f".venv\\Scripts\\activate" if os.name == 'nt' 
            else f"source .venv/bin/activate"
        )
        
        print("\n" + "="*60)
        print("🎯 环境配置完成！使用说明:")
        print("="*60)
        print(f"1. 激活虚拟环境: {activation_cmd}")
        print("2. 运行测试: pytest tests/")
        print("3. 启动开发服务器: uvicorn main:app --reload")
        print("4. 代码格式化: black .")
        print("5. 类型检查: mypy lianghuakaifa_v2/")
        print("6. 查看环境信息: cat environment_info.txt")
        print("="*60)

def main():
    """主入口函数"""
    parser = argparse.ArgumentParser(
        description="lianghuakaifa_v2 开发环境配置脚本"
    )
    
    parser.add_argument(
        "--install-quantlibs", 
        action="store_true",
        help="安装量化交易库（可选，安装时间较长）"
    )
    
    parser.add_argument(
        "--skip-pre-commit",
        action="store_true", 
        help="跳过pre-commit钩子配置"
    )
    
    parser.add_argument(
        "--skip-jupyter",
        action="store_true",
        help="跳过Jupyter环境配置"
    )
    
    parser.add_argument(
        "--skip-db-check",
        action="store_true",
        help="跳过数据库连接验证"
    )
    
    args = parser.parse_args()
    
    # 创建配置
    config = EnvironmentConfig(
        install_quantlibs=args.install_quantlibs,
        setup_pre_commit=not args.skip_pre_commit,
        setup_jupyter=not args.skip_jupyter,
        verify_databases=not args.skip_db_check
    )
    
    # 执行配置
    setup = EnvironmentSetup(config)
    success = setup.run_setup()
    
    sys.exit(0 if success else 1)

if __name__ == "__main__":
    main()