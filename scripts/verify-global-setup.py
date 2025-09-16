#!/usr/bin/env python3
"""
全局工具安装验证脚本
验证 awesome-claude-code、UI组件库、fastapi-MCP、MCP-use 的安装状态
"""

import subprocess
import sys
import json
import os
from pathlib import Path
from typing import Dict, List, Tuple

def run_command(cmd: List[str]) -> Tuple[bool, str]:
    """运行命令并返回状态和输出"""
    try:
        result = subprocess.run(
            cmd, 
            capture_output=True, 
            text=True, 
            timeout=30
        )
        return result.returncode == 0, result.stdout + result.stderr
    except Exception as e:
        return False, str(e)

def check_global_tools() -> Dict[str, Dict[str, str]]:
    """检查全局工具安装状态"""
    tools = {
        "node_tools": {
            "fastmcp": ["npx", "fastmcp", "--version"],
            "mcp-use": ["npx", "mcp-use", "--version"],
            "create-react-app": ["npx", "create-react-app", "--version"],
            "storybook": ["npx", "storybook", "--version"],
            "shadcn-ui": ["npx", "shadcn-ui@latest", "--version"]
        },
        "python_tools": {
            "fastapi-mcp": ["python", "-m", "fastapi_mcp", "--version"],
            "mcp": ["python", "-c", "import mcp; print(mcp.__version__)"]
        },
        "claude_tools": {
            "claude": ["claude", "--version"],
            "claude-mcp": ["claude", "mcp", "list"]
        }
    }
    
    results = {}
    
    for category, tool_list in tools.items():
        results[category] = {}
        print(f"\n🔍 检查 {category}...")
        
        for tool_name, cmd in tool_list.items():
            success, output = run_command(cmd)
            status = "✅ 可用" if success else "❌ 不可用"
            results[category][tool_name] = {
                "status": status,
                "output": output.strip()[:100] if output else "无输出"
            }
            print(f"  {tool_name}: {status}")
    
    return results

def check_mcp_servers() -> List[Dict[str, str]]:
    """检查 MCP 服务器状态"""
    print("\n🔍 检查 MCP 服务器...")
    
    success, output = run_command(["claude", "mcp", "list"])
    
    if not success:
        print("❌ 无法获取 MCP 服务器列表")
        return []
    
    # 解析输出中的服务器状态
    servers = []
    lines = output.split('\n')
    
    for line in lines:
        if '✓ Connected' in line or '✗ Failed' in line:
            parts = line.split(':')
            if len(parts) >= 2:
                name = parts[0].strip()
                status = "✅ 连接" if '✓ Connected' in line else "❌ 失败"
                servers.append({"name": name, "status": status})
    
    return servers

def check_project_integration() -> Dict[str, str]:
    """检查项目集成状态"""
    print("\n🔍 检查项目集成...")
    
    project_root = Path(__file__).parent.parent
    checks = {
        ".claudecode/config.json": "Claude Code 项目配置",
        "global-awesome-config.json": "全局工具配置",
        "L_UI/components/ui-components-config.json": "UI组件配置",
        "knowledge_management/config/mcp_integration.yaml": "MCP集成配置"
    }
    
    results = {}
    for file_path, description in checks.items():
        full_path = project_root / file_path
        exists = full_path.exists()
        status = "✅ 存在" if exists else "❌ 缺失"
        results[description] = status
    
    return results

def generate_report(tool_results: Dict, mcp_servers: List, project_status: Dict):
    """生成详细报告"""
    print("\n" + "="*60)
    print("🎯 全局工具安装验证报告")
    print("="*60)
    
    # 工具状态摘要
    total_tools = sum(len(tools) for tools in tool_results.values())
    working_tools = sum(
        1 for tools in tool_results.values() 
        for tool in tools.values() 
        if "✅" in tool["status"]
    )
    
    print(f"\n📊 工具状态摘要: {working_tools}/{total_tools} 可用")
    
    # 详细状态
    for category, tools in tool_results.items():
        print(f"\n📂 {category}:")
        for tool_name, info in tools.items():
            print(f"  {tool_name}: {info['status']}")
            if "❌" in info['status'] and info['output']:
                print(f"    错误: {info['output']}")
    
    # MCP 服务器状态
    print(f"\n🔗 MCP 服务器状态: {len(mcp_servers)} 个服务器")
    for server in mcp_servers:
        print(f"  {server['name']}: {server['status']}")
    
    # 项目集成状态
    print(f"\n⚙️  项目集成状态:")
    for description, status in project_status.items():
        print(f"  {description}: {status}")
    
    # 推荐操作
    print(f"\n💡 推荐操作:")
    
    if working_tools < total_tools:
        print("  1. 运行 scripts/setup-global-tools.bat 安装缺失工具")
    
    failed_mcps = [s for s in mcp_servers if "❌" in s['status']]
    if failed_mcps:
        print("  2. 检查失败的 MCP 服务器配置")
    
    missing_configs = [k for k, v in project_status.items() if "❌" in v]
    if missing_configs:
        print("  3. 创建缺失的配置文件")
    
    if working_tools == total_tools and not failed_mcps and not missing_configs:
        print("  🎉 所有工具已正确安装和配置！")
    
    print("\n" + "="*60)

def main():
    """主函数"""
    print("🚀 开始全局工具验证...")
    
    # 检查工具
    tool_results = check_global_tools()
    
    # 检查 MCP 服务器
    mcp_servers = check_mcp_servers()
    
    # 检查项目集成
    project_status = check_project_integration()
    
    # 生成报告
    generate_report(tool_results, mcp_servers, project_status)
    
    # 保存结果到文件
    report_data = {
        "timestamp": "2025-09-13",
        "tools": tool_results,
        "mcp_servers": mcp_servers,
        "project_integration": project_status
    }
    
    report_file = Path(__file__).parent.parent / "global-tools-status.json"
    with open(report_file, 'w', encoding='utf-8') as f:
        json.dump(report_data, f, indent=2, ensure_ascii=False)
    
    print(f"\n📄 详细报告已保存至: {report_file}")

if __name__ == "__main__":
    main()