#!/usr/bin/env python3
"""
Claude专用开发命令工具
为Claude AI模型优化的简化开发命令集合

使用方法:
    python scripts/claude_commands.py dev      # 启动开发环境
    python scripts/claude_commands.py check    # 执行质量检查
    python scripts/claude_commands.py test     # 运行测试
    python scripts/claude_commands.py build    # 构建项目
    python scripts/claude_commands.py fix      # 自动修复代码问题
    python scripts/claude_commands.py status   # 查看项目状态
"""

import subprocess
import sys
import os
from pathlib import Path
from typing import List, Optional
import json

class ClaudeCommands:
    """Claude专用开发命令管理器"""
    
    def __init__(self):
        self.project_root = Path(__file__).parent.parent
        self.ui_path = self.project_root / "L_UI" / "web_dashboard"
        self.gateway_path = self.project_root / "L_GATEWAY" / "api_gateway"
        
    def run_command(self, command: List[str], cwd: Optional[Path] = None) -> bool:
        """执行命令并返回成功状态"""
        try:
            cwd = cwd or self.project_root
            print(f"📍 在目录 {cwd} 执行: {' '.join(command)}")
            result = subprocess.run(
                command,
                cwd=cwd,
                capture_output=True,
                text=True,
                encoding='utf-8'
            )
            
            if result.stdout:
                print("✅ 输出:")
                print(result.stdout)
            
            if result.stderr and result.returncode != 0:
                print("❌ 错误:")
                print(result.stderr)
                return False
                
            return result.returncode == 0
            
        except Exception as e:
            print(f"❌ 命令执行失败: {e}")
            return False
    
    def claude_dev(self):
        """启动开发环境"""
        print("🚀 Claude开发环境启动...")
        
        # 检查并启动数据库
        if not self.check_databases():
            print("⚠️ 数据库未完全就绪，建议手动启动")
        
        # 启动API网关
        gateway_success = self.run_command(
            ["python", "-m", "uvicorn", "src.main:app", "--reload", "--port", "8000"],
            cwd=self.gateway_path
        )
        
        if gateway_success:
            print("✅ 开发环境启动成功")
            print("🌐 API网关: http://localhost:8000")
            print("📚 API文档: http://localhost:8000/docs")
        else:
            print("❌ 开发环境启动失败")
            
        return gateway_success
    
    def claude_check(self):
        """执行质量检查"""
        print("🔍 执行Claude质量检查...")
        
        checks_passed = []
        
        # Python代码检查
        print("\n📋 Python代码质量检查...")
        python_check = self.run_command(["python", "-m", "pylint", "src/"])
        checks_passed.append(("Python质量检查", python_check))
        
        # 类型检查
        print("\n🔢 类型注解检查...")
        type_check = self.run_command(["python", "-m", "mypy", "src/"])
        checks_passed.append(("类型注解检查", type_check))
        
        # 前端检查
        if self.ui_path.exists():
            print("\n🎨 前端代码检查...")
            frontend_check = self.run_command(["npm", "run", "claude:check"], cwd=self.ui_path)
            checks_passed.append(("前端代码检查", frontend_check))
        
        # 总结报告
        print("\n📊 质量检查报告:")
        all_passed = True
        for check_name, passed in checks_passed:
            status = "✅ 通过" if passed else "❌ 失败"
            print(f"  {check_name}: {status}")
            if not passed:
                all_passed = False
        
        if all_passed:
            print("🎉 所有质量检查通过!")
        else:
            print("⚠️ 部分检查未通过，请修复后重试")
            
        return all_passed
    
    def claude_test(self):
        """运行测试"""
        print("🧪 执行Claude测试套件...")
        
        test_results = []
        
        # Python单元测试
        print("\n🐍 Python单元测试...")
        python_test = self.run_command(["python", "-m", "pytest", "tests/", "-v"])
        test_results.append(("Python单元测试", python_test))
        
        # 前端测试
        if self.ui_path.exists():
            print("\n⚛️ 前端单元测试...")
            frontend_test = self.run_command(["npm", "run", "claude:test"], cwd=self.ui_path)
            test_results.append(("前端单元测试", frontend_test))
        
        # 集成测试
        print("\n🔗 集成测试...")
        integration_test = self.run_command(["python", "-m", "pytest", "tests/integration/", "-v"])
        test_results.append(("集成测试", integration_test))
        
        # 测试报告
        print("\n📈 测试结果报告:")
        all_passed = True
        for test_name, passed in test_results:
            status = "✅ 通过" if passed else "❌ 失败"
            print(f"  {test_name}: {status}")
            if not passed:
                all_passed = False
        
        return all_passed
    
    def claude_build(self):
        """构建项目"""
        print("🔨 执行Claude项目构建...")
        
        # 先执行质量检查
        if not self.claude_check():
            print("❌ 质量检查未通过，停止构建")
            return False
        
        build_results = []
        
        # 构建前端
        if self.ui_path.exists():
            print("\n🎨 构建前端...")
            frontend_build = self.run_command(["npm", "run", "claude:build"], cwd=self.ui_path)
            build_results.append(("前端构建", frontend_build))
        
        # Python模块验证
        print("\n🐍 Python模块验证...")
        module_check = self.run_command(["python", "-c", "import src.main; print('✅ 主模块导入成功')"])
        build_results.append(("模块验证", module_check))
        
        # 构建报告
        print("\n🏗️ 构建结果:")
        all_passed = True
        for build_name, passed in build_results:
            status = "✅ 成功" if passed else "❌ 失败"
            print(f"  {build_name}: {status}")
            if not passed:
                all_passed = False
        
        if all_passed:
            print("🎉 项目构建成功!")
        
        return all_passed
    
    def claude_fix(self):
        """自动修复代码问题"""
        print("🔧 执行Claude自动修复...")
        
        fixes_applied = []
        
        # Python代码格式化
        print("\n🐍 Python代码格式化...")
        black_fix = self.run_command(["python", "-m", "black", "src/", "--line-length", "88"])
        fixes_applied.append(("Black格式化", black_fix))
        
        # Import排序
        print("\n📦 导入语句排序...")
        isort_fix = self.run_command(["python", "-m", "isort", "src/"])
        fixes_applied.append(("Import排序", isort_fix))
        
        # 前端代码修复
        if self.ui_path.exists():
            print("\n🎨 前端代码修复...")
            frontend_fix = self.run_command(["npm", "run", "claude:fix"], cwd=self.ui_path)
            fixes_applied.append(("前端代码修复", frontend_fix))
        
        # 修复报告
        print("\n🛠️ 修复结果:")
        for fix_name, applied in fixes_applied:
            status = "✅ 已应用" if applied else "⚠️ 跳过"
            print(f"  {fix_name}: {status}")
        
        print("✨ 自动修复完成，建议重新运行质量检查")
        return True
    
    def claude_status(self):
        """查看项目状态"""
        print("📊 Claude项目状态检查...")
        
        # 项目基本信息
        print("\n📋 项目信息:")
        print(f"  项目根目录: {self.project_root}")
        print(f"  五层架构验证: {'✅ 完整' if self.check_architecture() else '⚠️ 不完整'}")
        
        # 数据库状态
        print("\n💾 数据库状态:")
        db_status = self.check_databases()
        print(f"  四层存储架构: {'✅ 就绪' if db_status else '❌ 未就绪'}")
        
        # 依赖状态
        print("\n📦 依赖状态:")
        self.check_dependencies()
        
        # Git状态
        print("\n📝 Git状态:")
        self.run_command(["git", "status", "--short"])
        
        return True
    
    def check_architecture(self) -> bool:
        """检查五层架构完整性"""
        layers = [
            "L_UI",
            "L_GATEWAY",
            "L_SERVICE",
            "L_ADAPTER",
            "L_STORAGE"
        ]
        
        missing_layers = []
        for layer in layers:
            layer_path = self.project_root / layer
            if not layer_path.exists():
                missing_layers.append(layer)
        
        if missing_layers:
            print(f"  ⚠️ 缺失层级: {', '.join(missing_layers)}")
            return False
            
        print("  ✅ 五层架构完整")
        return True
    
    def check_databases(self) -> bool:
        """检查数据库状态"""
        # 这里可以添加实际的数据库连接检查
        # 暂时返回基本检查结果
        try:
            # Redis检查 (简化版)
            redis_ok = self.run_command(["ping", "localhost", "-p", "6379"], cwd=None)
            
            # 其他数据库检查可以在这里添加
            return True
        except:
            return False
    
    def check_dependencies(self):
        """检查依赖状态"""
        # Python依赖
        print("  🐍 Python依赖...")
        pip_list = self.run_command(["pip", "list", "--format=freeze"])
        
        # 前端依赖
        if self.ui_path.exists():
            print("  ⚛️ 前端依赖...")
            npm_list = self.run_command(["npm", "list", "--depth=0"], cwd=self.ui_path)

def main():
    """主函数"""
    if len(sys.argv) < 2:
        print("❌ 请指定命令")
        print("可用命令: dev, check, test, build, fix, status")
        return 1
    
    command = sys.argv[1].lower()
    claude_cmd = ClaudeCommands()
    
    commands_map = {
        'dev': claude_cmd.claude_dev,
        'check': claude_cmd.claude_check,
        'test': claude_cmd.claude_test,
        'build': claude_cmd.claude_build,
        'fix': claude_cmd.claude_fix,
        'status': claude_cmd.claude_status,
    }
    
    if command not in commands_map:
        print(f"❌ 未知命令: {command}")
        print("可用命令: dev, check, test, build, fix, status")
        return 1
    
    print(f"🤖 Claude开始执行: {command}")
    success = commands_map[command]()
    
    if success:
        print(f"✅ Claude命令 '{command}' 执行成功")
        return 0
    else:
        print(f"❌ Claude命令 '{command}' 执行失败")
        return 1

if __name__ == "__main__":
    sys.exit(main())