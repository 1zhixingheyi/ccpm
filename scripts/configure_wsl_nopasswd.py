#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
WSL用户级免密sudo配置脚本
============================

文件用途：
    自动配置WSL Ubuntu环境中的用户级完全免密sudo访问
    优化ClickHouse和QMT服务的启动性能

主要功能：
    1. 检查当前WSL用户和sudo权限
    2. 创建用户级免密sudo配置
    3. 验证配置有效性
    4. 测试systemctl命令性能

使用方法：
    python scripts/configure_wsl_nopasswd.py

版本: v1.0
创建日期: 2025-08-30
作者: 量化交易系统开发团队
"""

import subprocess
import time
import sys
from pathlib import Path

def run_wsl_command(command: str, input_text: str = None):
    """执行WSL命令并返回结果"""
    try:
        # 使用单引号避免嵌套引号问题
        full_command = f"wsl bash -c '{command}'"
        
        process = subprocess.Popen(
            full_command,
            shell=True,
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True
        )
        
        try:
            stdout, stderr = process.communicate(input=input_text, timeout=30)
            success = process.returncode == 0
            return success, stdout.strip(), stderr.strip()
        except subprocess.TimeoutExpired:
            process.kill()
            return False, "", "命令执行超时"
        
    except Exception as e:
        return False, "", str(e)

def check_wsl_user():
    """检查WSL当前用户"""
    print("🔍 检查WSL用户信息...")
    
    success, username, error = run_wsl_command("whoami")
    if success:
        print(f"✅ 当前WSL用户: {username}")
        return username
    else:
        print(f"❌ 获取WSL用户失败: {error}")
        return None

def test_current_sudo():
    """测试当前sudo权限和性能"""
    print("\n⏱️ 测试当前sudo性能...")
    
    # 测试sudo ls性能
    start_time = time.time()
    success, output, error = run_wsl_command("sudo ls /", "860721\n")
    end_time = time.time()
    
    if success:
        print(f"✅ 当前sudo执行时间: {end_time - start_time:.2f}秒")
        return end_time - start_time
    else:
        print(f"❌ sudo测试失败: {error}")
        return None

def configure_nopasswd_sudo(username: str):
    """配置用户级免密sudo"""
    print(f"\n🔧 配置用户 {username} 的免密sudo...")
    
    # 创建sudoers配置
    sudoers_content = f"{username} ALL=(ALL) NOPASSWD: ALL"
    sudoers_file = "/etc/sudoers.d/wsl-nopasswd"
    
    # 方法1: 使用echo和tee (修复引号转义)
    command1 = f"echo '{sudoers_content}' | sudo tee {sudoers_file}"
    success1, output1, error1 = run_wsl_command(command1, "860721\n")
    
    if success1:
        print(f"✅ sudoers配置文件创建成功: {sudoers_file}")
        
        # 验证文件内容
        success2, content, error2 = run_wsl_command(f"sudo cat {sudoers_file}")
        if success2:
            print(f"📋 配置内容: {content}")
            return True
        else:
            print(f"⚠️ 无法验证配置内容: {error2}")
            return False
    else:
        print(f"❌ sudoers配置失败: {error1}")
        
        # 方法2: 使用临时文件
        print("🔄 尝试备选方法...")
        temp_file = "/tmp/wsl-nopasswd-config"
        
        # 创建临时文件
        command2 = f"echo '{sudoers_content}' > {temp_file}"
        success3, output3, error3 = run_wsl_command(command2)
        
        if success3:
            # 移动到sudoers.d
            command3 = f'sudo mv {temp_file} {sudoers_file}'
            success4, output4, error4 = run_wsl_command(command3, "860721\n")
            
            if success4:
                print(f"✅ 备选方法成功: {sudoers_file}")
                return True
            else:
                print(f"❌ 备选方法失败: {error4}")
        
        return False

def test_nopasswd_sudo():
    """测试免密sudo功能"""
    print("\n🧪 测试免密sudo功能...")
    
    # 测试基本sudo命令
    start_time = time.time()
    success, output, error = run_wsl_command("sudo ls /")
    end_time = time.time()
    
    if success:
        exec_time = end_time - start_time
        print(f"✅ 免密sudo执行时间: {exec_time:.2f}秒")
        return exec_time
    else:
        print(f"❌ 免密sudo测试失败: {error}")
        return None

def test_systemctl_performance():
    """测试systemctl命令性能"""
    print("\n⚡ 测试systemctl命令性能...")
    
    commands = [
        ("sudo systemctl status ssh", "SSH服务状态"),
        ("sudo systemctl is-active ssh", "SSH服务活跃状态"),
        ("sudo systemctl list-units --type=service --state=running | head -5", "运行中的服务列表")
    ]
    
    total_time = 0
    for command, description in commands:
        start_time = time.time()
        success, output, error = run_wsl_command(command)
        end_time = time.time()
        
        exec_time = end_time - start_time
        total_time += exec_time
        
        status = "✅" if success else "❌"
        print(f"{status} {description}: {exec_time:.2f}秒")
        
        if not success and error:
            print(f"   错误: {error[:100]}...")
    
    print(f"📊 systemctl命令总耗时: {total_time:.2f}秒")
    return total_time

def validate_clickhouse_commands():
    """验证ClickHouse相关命令"""
    print("\n🟡 验证ClickHouse systemctl命令...")
    
    clickhouse_commands = [
        "sudo systemctl status clickhouse-server",
        "sudo systemctl is-enabled clickhouse-server",
        "sudo systemctl is-active clickhouse-server"
    ]
    
    for command in clickhouse_commands:
        start_time = time.time()
        success, output, error = run_wsl_command(command)
        end_time = time.time()
        
        exec_time = end_time - start_time
        status = "✅" if success else "⚠️"
        
        print(f"{status} {command}: {exec_time:.2f}秒")
        if not success:
            print(f"   输出: {error[:100] if error else output[:100]}...")

def main():
    """主配置流程"""
    print("🚀 WSL用户级完全免密sudo配置工具")
    print("=" * 50)
    
    # Step 1: 检查WSL用户
    username = check_wsl_user()
    if not username:
        print("❌ 无法获取WSL用户信息，配置失败")
        return False
    
    # Step 2: 测试当前sudo性能
    current_time = test_current_sudo()
    
    # Step 3: 配置免密sudo
    if configure_nopasswd_sudo(username):
        print("\n✅ 免密sudo配置完成")
        
        # Step 4: 测试免密性能
        new_time = test_nopasswd_sudo()
        
        if current_time and new_time:
            improvement = current_time - new_time
            print(f"\n📈 性能提升: {improvement:.2f}秒 ({improvement/current_time*100:.1f}%)")
        
        # Step 5: 测试systemctl性能
        systemctl_time = test_systemctl_performance()
        
        # Step 6: 验证ClickHouse命令
        validate_clickhouse_commands()
        
        print("\n🎉 WSL免密sudo配置完成！")
        print("✨ 现在ClickHouse和QMT可以无延迟自动启动")
        
        return True
    else:
        print("\n❌ 免密sudo配置失败")
        return False

if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)