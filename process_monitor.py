#!/usr/bin/env python3
"""
Node.js 进程监控和泄漏预防系统
用于监控Claude Code MCP服务器进程，防止进程泄漏
"""

import os
import time
import json
import psutil
import subprocess
from datetime import datetime
from typing import Dict, List, Tuple
import logging
from pathlib import Path

# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('process_monitor.log'),
        logging.StreamHandler()
    ]
)

class NodeProcessMonitor:
    def __init__(self):
        self.config_file = Path.home() / ".claude.json"
        self.backup_dir = Path("./mcp_configs_backup")
        self.max_processes = 15  # 最大允许的Node.js进程数
        self.monitor_interval = 300  # 监控间隔（秒）
        self.critical_servers = {
            "filesystem", "GitHub", "context7", "Memory",
            "sequential-thinking", "mcp-memory-keeper"
        }

        # 创建备份目录
        self.backup_dir.mkdir(exist_ok=True)

    def get_node_processes(self) -> List[Dict]:
        """获取所有Node.js进程信息"""
        node_processes = []

        for proc in psutil.process_iter(['pid', 'name', 'cmdline', 'create_time', 'memory_info']):
            try:
                if proc.info['name'] and 'node' in proc.info['name'].lower():
                    cmdline = ' '.join(proc.info['cmdline']) if proc.info['cmdline'] else ''

                    # 识别MCP服务器类型
                    server_type = self._identify_server_type(cmdline)

                    node_processes.append({
                        'pid': proc.info['pid'],
                        'name': proc.info['name'],
                        'cmdline': cmdline,
                        'server_type': server_type,
                        'create_time': datetime.fromtimestamp(proc.info['create_time']),
                        'memory_mb': proc.info['memory_info'].rss / 1024 / 1024,
                        'is_critical': server_type in self.critical_servers
                    })

            except (psutil.NoSuchProcess, psutil.AccessDenied):
                continue

        return sorted(node_processes, key=lambda x: x['create_time'])

    def _identify_server_type(self, cmdline: str) -> str:
        """从命令行识别MCP服务器类型"""
        server_mapping = {
            'server-github': 'GitHub',
            'server-puppeteer': 'Puppeteer',
            'figma-developer-mcp': 'Figma',
            'server-memory': 'Memory',
            'context7-mcp': 'context7',
            'neo4j-mcpserver': 'neo4j-mcp',
            'server-filesystem': 'filesystem',
            'server-sequential-thinking': 'sequential-thinking',
            'server-everything': 'everything',
            'playwright-mcp-server': 'playwright',
            'mcp-obsidian': 'obsidian',
            'mcp-memory-keeper': 'mcp-memory-keeper',
            'advanced-memory-markdown-mcp': 'advanced-memory-markdown',
            'npm-docs-server': 'npm-docs-server',
            'codex-keeper': 'aindreyway-codex-keeper',
            'file-organizer': 'file-organizer',
            'claude-code': 'Claude-Code-CLI'
        }

        for key, value in server_mapping.items():
            if key in cmdline:
                return value

        return 'unknown'

    def analyze_process_health(self, processes: List[Dict]) -> Dict:
        """分析进程健康状况"""
        analysis = {
            'total_processes': len(processes),
            'critical_processes': sum(1 for p in processes if p['is_critical']),
            'memory_usage_mb': sum(p['memory_mb'] for p in processes),
            'oldest_process': None,
            'largest_memory_process': None,
            'server_counts': {},
            'recommendations': []
        }

        if processes:
            analysis['oldest_process'] = min(processes, key=lambda x: x['create_time'])
            analysis['largest_memory_process'] = max(processes, key=lambda x: x['memory_mb'])

            # 统计各服务器类型数量
            for proc in processes:
                server_type = proc['server_type']
                analysis['server_counts'][server_type] = analysis['server_counts'].get(server_type, 0) + 1

        # 生成建议
        if analysis['total_processes'] > self.max_processes:
            analysis['recommendations'].append(f"进程数量过多({analysis['total_processes']})，建议清理")

        if analysis['memory_usage_mb'] > 2000:
            analysis['recommendations'].append(f"内存使用过高({analysis['memory_usage_mb']:.1f}MB)")

        # 检查重复的服务器实例
        for server, count in analysis['server_counts'].items():
            if count > 2 and server != 'unknown':
                analysis['recommendations'].append(f"{server}服务器有{count}个实例，可能存在泄漏")

        return analysis

    def backup_mcp_config(self) -> str:
        """备份当前MCP配置"""
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        backup_file = self.backup_dir / f"claude_config_backup_{timestamp}.json"

        try:
            if self.config_file.exists():
                import shutil
                shutil.copy2(self.config_file, backup_file)
                logging.info(f"配置备份到: {backup_file}")
                return str(backup_file)
            else:
                logging.warning("Claude配置文件不存在")
                return ""
        except Exception as e:
            logging.error(f"备份配置文件失败: {e}")
            return ""

    def create_minimal_config(self) -> str:
        """创建精简版MCP配置"""
        try:
            with open(self.config_file, 'r', encoding='utf-8') as f:
                config = json.load(f)

            # 保留关键服务器
            minimal_servers = {}
            for server_name in self.critical_servers:
                if server_name in config.get('mcpServers', {}):
                    minimal_servers[server_name] = config['mcpServers'][server_name]

            # 创建精简配置
            minimal_config = config.copy()
            minimal_config['mcpServers'] = minimal_servers

            # 保存精简配置
            minimal_file = self.backup_dir / "claude_config_minimal.json"
            with open(minimal_file, 'w', encoding='utf-8') as f:
                json.dump(minimal_config, f, indent=2, ensure_ascii=False)

            logging.info(f"精简配置保存到: {minimal_file}")
            logging.info(f"保留的关键服务器: {list(minimal_servers.keys())}")

            return str(minimal_file)

        except Exception as e:
            logging.error(f"创建精简配置失败: {e}")
            return ""

    def cleanup_processes(self, processes: List[Dict], force: bool = False) -> List[int]:
        """清理多余或僵尸进程"""
        cleaned_pids = []

        # 按服务器类型分组
        server_groups = {}
        for proc in processes:
            server_type = proc['server_type']
            if server_type not in server_groups:
                server_groups[server_type] = []
            server_groups[server_type].append(proc)

        for server_type, proc_list in server_groups.items():
            if len(proc_list) > 1:
                # 保留最新的进程，清理旧的
                proc_list.sort(key=lambda x: x['create_time'], reverse=True)

                for proc in proc_list[1:]:  # 跳过最新的进程
                    if not proc['is_critical'] or force:
                        try:
                            psutil.Process(proc['pid']).terminate()
                            cleaned_pids.append(proc['pid'])
                            logging.info(f"清理进程 {proc['pid']} ({server_type})")
                        except (psutil.NoSuchProcess, psutil.AccessDenied) as e:
                            logging.warning(f"无法清理进程 {proc['pid']}: {e}")

        return cleaned_pids

    def generate_report(self, processes: List[Dict], analysis: Dict) -> str:
        """生成监控报告"""
        report = f"""
=== Node.js 进程监控报告 ===
时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}

【总体情况】
- 总进程数: {analysis['total_processes']}
- 关键进程数: {analysis['critical_processes']}
- 总内存使用: {analysis['memory_usage_mb']:.1f} MB
- 状态: {'⚠️ 需要关注' if analysis['recommendations'] else '✅ 正常'}

【服务器分布】"""

        for server_type, count in sorted(analysis['server_counts'].items()):
            icon = "🔴" if count > 2 else "🟢" if count == 1 else "🟡"
            report += f"\n  {icon} {server_type}: {count} 个进程"

        if analysis['recommendations']:
            report += "\n\n【建议】"
            for rec in analysis['recommendations']:
                report += f"\n  ⚠️ {rec}"

        if analysis['largest_memory_process']:
            proc = analysis['largest_memory_process']
            report += f"\n\n【最大内存进程】\n  PID: {proc['pid']} | {proc['server_type']} | {proc['memory_mb']:.1f}MB"

        return report

    def monitor_once(self) -> Dict:
        """执行一次完整监控"""
        logging.info("开始进程监控...")

        processes = self.get_node_processes()
        analysis = self.analyze_process_health(processes)
        report = self.generate_report(processes, analysis)

        print(report)
        logging.info("监控完成")

        return {
            'processes': processes,
            'analysis': analysis,
            'report': report,
            'timestamp': datetime.now()
        }

    def start_monitoring(self):
        """启动持续监控"""
        logging.info(f"开始持续监控，间隔 {self.monitor_interval} 秒")

        while True:
            try:
                result = self.monitor_once()

                # 如果进程数过多，自动清理
                if result['analysis']['total_processes'] > self.max_processes:
                    logging.warning("进程数超过限制，执行自动清理")
                    cleaned = self.cleanup_processes(result['processes'])
                    if cleaned:
                        logging.info(f"清理了 {len(cleaned)} 个进程")

                time.sleep(self.monitor_interval)

            except KeyboardInterrupt:
                logging.info("监控停止")
                break
            except Exception as e:
                logging.error(f"监控出错: {e}")
                time.sleep(60)  # 出错后等待1分钟再继续


def main():
    monitor = NodeProcessMonitor()

    import sys
    if len(sys.argv) > 1:
        command = sys.argv[1]

        if command == "once":
            monitor.monitor_once()
        elif command == "backup":
            backup_file = monitor.backup_mcp_config()
            minimal_file = monitor.create_minimal_config()
            print(f"配置已备份到: {backup_file}")
            print(f"精简配置: {minimal_file}")
        elif command == "cleanup":
            processes = monitor.get_node_processes()
            cleaned = monitor.cleanup_processes(processes, force=True)
            print(f"清理了 {len(cleaned)} 个进程")
        elif command == "start":
            monitor.start_monitoring()
        else:
            print("使用方法:")
            print("  python process_monitor.py once     # 执行一次监控")
            print("  python process_monitor.py backup   # 备份配置")
            print("  python process_monitor.py cleanup  # 清理进程")
            print("  python process_monitor.py start    # 启动持续监控")
    else:
        monitor.monitor_once()


if __name__ == "__main__":
    main()