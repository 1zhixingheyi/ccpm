#!/usr/bin/env python3
"""
清理全局Claude配置中的MCP服务器设置
保留基本配置，移除所有MCP服务器定义
"""

import json
import shutil
from pathlib import Path
from datetime import datetime
import logging

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')

def cleanup_global_mcp_config():
    """清理全局Claude配置中的MCP服务器"""

    global_config_file = Path.home() / ".claude.json"
    backup_dir = Path("./mcp_configs_backup")

    if not global_config_file.exists():
        logging.error("全局Claude配置文件不存在")
        return False

    # 额外备份（安全措施）
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    safety_backup = backup_dir / f"claude_config_before_cleanup_{timestamp}.json"
    shutil.copy2(global_config_file, safety_backup)
    logging.info(f"安全备份创建: {safety_backup}")

    try:
        # 读取当前配置
        with open(global_config_file, 'r', encoding='utf-8') as f:
            config = json.load(f)

        original_server_count = len(config.get('mcpServers', {}))
        logging.info(f"原配置包含 {original_server_count} 个MCP服务器")

        # 清理MCP服务器配置
        if 'mcpServers' in config:
            config['mcpServers'] = {}
            logging.info("已清理全局MCP服务器配置")

        # 同时清理项目中可能存在的MCP配置
        for project_key, project_config in config.get('projects', {}).items():
            if 'mcpServers' in project_config:
                project_config['mcpServers'] = {}
                logging.info(f"已清理项目 {project_key} 中的MCP配置")

        # 写入清理后的配置
        with open(global_config_file, 'w', encoding='utf-8') as f:
            json.dump(config, f, indent=2, ensure_ascii=False)

        logging.info("全局MCP配置清理完成")
        logging.info("现在MCP服务器将从项目级配置 (.mcp.json) 加载")

        return True

    except Exception as e:
        logging.error(f"清理配置时出错: {e}")
        # 如果出错，恢复备份
        shutil.copy2(safety_backup, global_config_file)
        logging.info("已恢复备份配置")
        return False

def verify_cleanup():
    """验证清理结果"""
    global_config_file = Path.home() / ".claude.json"

    try:
        with open(global_config_file, 'r', encoding='utf-8') as f:
            config = json.load(f)

        mcp_servers = config.get('mcpServers', {})
        project_mcp_count = sum(
            len(proj.get('mcpServers', {}))
            for proj in config.get('projects', {}).values()
        )

        print(f"\n=== 清理结果验证 ===")
        print(f"全局MCP服务器数量: {len(mcp_servers)}")
        print(f"项目级MCP配置数量: {project_mcp_count}")

        if len(mcp_servers) == 0 and project_mcp_count == 0:
            print("✅ 清理成功！全局配置已清空")
            print("📁 项目MCP配置文件: .mcp.json")
            return True
        else:
            print("⚠️ 清理可能不完整")
            return False

    except Exception as e:
        print(f"验证时出错: {e}")
        return False

def show_current_processes():
    """显示当前Node.js进程状态"""
    import subprocess

    try:
        result = subprocess.run(
            ['python', 'process_monitor.py', 'once'],
            capture_output=True, text=True, cwd='.'
        )
        print("\n=== 当前进程状态 ===")
        print(result.stdout)
    except Exception as e:
        print(f"获取进程状态失败: {e}")

def main():
    print("🧹 开始清理全局MCP配置...")

    # 1. 清理全局配置
    success = cleanup_global_mcp_config()

    if success:
        # 2. 验证清理结果
        verify_cleanup()

        # 3. 显示当前进程状态
        show_current_processes()

        print(f"\n🎉 配置清理完成！")
        print(f"📋 下一步操作:")
        print(f"   1. 重启Claude Code使配置生效")
        print(f"   2. MCP服务器将从 .mcp.json 启动")
        print(f"   3. 使用 python process_monitor.py 监控进程")
        print(f"   4. 如需恢复完整配置：python process_monitor.py restore")

    else:
        print("❌ 清理失败，已恢复原配置")

if __name__ == "__main__":
    main()