#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
MCP知识管理系统健康监控脚本
监控和维护多个MCP服务器的运行状态
"""

import json
import psutil
import time
from pathlib import Path
from typing import Dict, List, Tuple
import logging
import subprocess
import requests
from datetime import datetime, timedelta

# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler(
            'E:/AI/code_2/lianghua/lianghuakaifa_v2/knowledge_management/logs/mcp_health.log',
            encoding='utf-8'
        ),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

class MCPHealthMonitor:
    """MCP健康监控器"""
    
    def __init__(self):
        self.claude_config_path = Path("C:/Users/liuyan/.claude.json")
        self.mcp_memory_base = Path("E:/AI/mcp/Memory/unified")
        self.knowledge_base = Path("E:/AI/code_2/lianghua/lianghuakaifa_v2/knowledge_management")
        self.neo4j_uri = "bolt://localhost:7687"
        self.neo4j_auth = ("neo4j", "liuyan860721")
        
    def load_mcp_config(self) -> Dict:
        """加载MCP配置"""
        try:
            with open(self.claude_config_path, 'r', encoding='utf-8') as f:
                config = json.load(f)
                return config.get('mcpServers', {})
        except Exception as e:
            logger.error(f"加载MCP配置失败: {e}")
            return {}
    
    def check_neo4j_connection(self) -> Tuple[bool, str]:
        """检查Neo4j连接状态"""
        try:
            from neo4j import GraphDatabase
            driver = GraphDatabase.driver(self.neo4j_uri, auth=self.neo4j_auth)
            
            with driver.session(database='lianghuakaifa') as session:
                result = session.run("RETURN 1 as test")
                if result.single():
                    # 获取节点和关系数量
                    nodes = session.run("MATCH (n) RETURN count(n) as count").single()['count']
                    rels = session.run("MATCH ()-[r]->() RETURN count(r) as count").single()['count']
                    driver.close()
                    return True, f"连接正常，节点: {nodes}, 关系: {rels}"
            
        except Exception as e:
            return False, f"连接失败: {e}"
    
    def check_mcp_memory_usage(self) -> Dict[str, int]:
        """检查MCP Memory目录使用情况"""
        usage = {}
        
        if not self.mcp_memory_base.exists():
            return usage
            
        for subdir in self.mcp_memory_base.iterdir():
            if subdir.is_dir():
                try:
                    size = sum(f.stat().st_size for f in subdir.rglob('*') if f.is_file())
                    usage[subdir.name] = size
                except Exception as e:
                    logger.warning(f"检查目录 {subdir.name} 失败: {e}")
                    usage[subdir.name] = -1
                    
        return usage
    
    def check_system_resources(self) -> Dict[str, float]:
        """检查系统资源使用情况"""
        return {
            'cpu_percent': psutil.cpu_percent(interval=1),
            'memory_percent': psutil.virtual_memory().percent,
            'disk_percent': psutil.disk_usage('/').percent
        }
    
    def check_knowledge_sync_status(self) -> Dict[str, any]:
        """检查知识同步状态"""
        status = {
            'last_sync': None,
            'sync_logs_count': 0,
            'error_logs_count': 0
        }
        
        # 检查日志文件
        logs_dir = self.knowledge_base / "logs"
        if logs_dir.exists():
            for log_file in logs_dir.glob("*.log"):
                try:
                    with open(log_file, 'r', encoding='utf-8') as f:
                        lines = f.readlines()
                        status['sync_logs_count'] += len(lines)
                        
                        # 计算错误日志
                        error_lines = [line for line in lines if 'ERROR' in line.upper()]
                        status['error_logs_count'] += len(error_lines)
                        
                        # 获取最后同步时间
                        if lines:
                            last_line = lines[-1]
                            try:
                                # 尝试提取时间戳
                                time_part = last_line.split(' - ')[0]
                                status['last_sync'] = time_part
                            except:
                                pass
                                
                except Exception as e:
                    logger.warning(f"读取日志文件 {log_file} 失败: {e}")
        
        return status
    
    def generate_health_report(self) -> str:
        """生成健康报告"""
        logger.info("🔍 生成MCP系统健康报告...")
        
        # 检查各个组件
        mcp_config = self.load_mcp_config()
        neo4j_status, neo4j_msg = self.check_neo4j_connection()
        memory_usage = self.check_mcp_memory_usage()
        system_resources = self.check_system_resources()
        sync_status = self.check_knowledge_sync_status()
        
        # 生成报告
        report = f"""
# MCP知识管理系统健康报告

**生成时间**: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}

## 🎯 总体状态

### MCP服务器配置
- 配置的MCP数量: {len(mcp_config)}
- 知识管理相关MCP: {len([k for k in mcp_config.keys() if 'memory' in k.lower() or 'knowledge' in k.lower()])}

### Neo4j数据库状态
- 状态: {'✅ 正常' if neo4j_status else '❌ 异常'}
- 详情: {neo4j_msg}

## 📊 资源使用情况

### 系统资源
- CPU使用率: {system_resources['cpu_percent']:.1f}%
- 内存使用率: {system_resources['memory_percent']:.1f}%
- 磁盘使用率: {system_resources.get('disk_percent', 'N/A')}%

### MCP Memory使用情况
{chr(10).join([f"- {name}: {size if size >= 0 else '检查失败'} bytes {'(活跃)' if size > 100 else '(空置)' if size == 0 else ''}" for name, size in memory_usage.items()])}

## 🔄 知识同步状态
- 最近同步: {sync_status['last_sync'] or '未找到记录'}  
- 同步日志条数: {sync_status['sync_logs_count']}
- 错误日志条数: {sync_status['error_logs_count']}

## 📈 性能指标

### Memory MCP活跃度
总目录数: {len(memory_usage)}
活跃目录数: {len([k for k, v in memory_usage.items() if v > 100])}
空置目录数: {len([k for k, v in memory_usage.items() if v == 0])}

## 🚨 告警信息

{self._generate_alerts(neo4j_status, system_resources, memory_usage, sync_status)}

## 💡 优化建议

{self._generate_recommendations(memory_usage, system_resources)}

---
*报告由MCP健康监控器自动生成*
        """
        
        return report.strip()
    
    def _generate_alerts(self, neo4j_status: bool, resources: Dict, memory: Dict, sync: Dict) -> str:
        """生成告警信息"""
        alerts = []
        
        if not neo4j_status:
            alerts.append("🔥 **严重**: Neo4j数据库连接异常")
            
        if resources['cpu_percent'] > 80:
            alerts.append(f"⚠️ **警告**: CPU使用率过高 ({resources['cpu_percent']:.1f}%)")
            
        if resources['memory_percent'] > 85:
            alerts.append(f"⚠️ **警告**: 内存使用率过高 ({resources['memory_percent']:.1f}%)")
            
        empty_dirs = len([k for k, v in memory.items() if v == 0])
        if empty_dirs > len(memory) * 0.7:
            alerts.append(f"💡 **提示**: {empty_dirs}/{len(memory)} 个Memory目录空置，可考虑清理")
            
        if sync['error_logs_count'] > sync['sync_logs_count'] * 0.1:
            alerts.append(f"⚠️ **警告**: 同步错误率较高 ({sync['error_logs_count']}/{sync['sync_logs_count']})")
            
        return '\n'.join(alerts) if alerts else "✅ 无严重告警"
    
    def _generate_recommendations(self, memory: Dict, resources: Dict) -> str:
        """生成优化建议"""
        recommendations = []
        
        # Memory相关建议
        empty_dirs = [k for k, v in memory.items() if v == 0]
        if empty_dirs:
            recommendations.append(f"📁 清理空置目录: {', '.join(empty_dirs[:3])}{'...' if len(empty_dirs) > 3 else ''}")
            
        active_dirs = [k for k, v in memory.items() if v > 0]
        if len(active_dirs) < 3:
            recommendations.append("🚀 考虑激活更多MCP Memory功能以提高知识管理效率")
            
        # 资源相关建议
        if resources['memory_percent'] > 70:
            recommendations.append("💾 考虑增加系统内存或优化Memory使用")
            
        return '\n'.join([f"- {rec}" for rec in recommendations]) if recommendations else "✅ 系统运行良好"
    
    def save_health_report(self, report: str) -> Path:
        """保存健康报告"""
        report_path = self.knowledge_base / "reports" / f"mcp_health_report_{datetime.now().strftime('%Y%m%d_%H%M%S')}.md"
        report_path.parent.mkdir(parents=True, exist_ok=True)
        
        with open(report_path, 'w', encoding='utf-8') as f:
            f.write(report)
            
        return report_path
    
    def run_health_check(self) -> Dict[str, any]:
        """运行完整健康检查"""
        logger.info("🏥 开始MCP系统健康检查...")
        
        try:
            report = self.generate_health_report()
            report_path = self.save_health_report(report)
            
            logger.info(f"✅ 健康检查完成，报告已保存: {report_path}")
            
            return {
                'status': 'success',
                'report_path': report_path,
                'summary': self._extract_summary(report)
            }
            
        except Exception as e:
            logger.error(f"❌ 健康检查失败: {e}")
            return {'status': 'error', 'error': str(e)}
    
    def _extract_summary(self, report: str) -> Dict:
        """提取报告摘要"""
        # 简单的摘要提取逻辑
        lines = report.split('\n')
        summary = {}
        
        for line in lines:
            if 'Neo4j数据库状态' in line:
                summary['neo4j'] = '正常' if '✅' in line else '异常'
            elif 'CPU使用率' in line:
                try:
                    summary['cpu'] = float(line.split(': ')[1].replace('%', ''))
                except:
                    pass
                    
        return summary

if __name__ == "__main__":
    monitor = MCPHealthMonitor()
    result = monitor.run_health_check()
    
    if result['status'] == 'success':
        print("✅ MCP系统健康检查完成!")
        print(f"📊 查看报告: {result['report_path']}")
        if result.get('summary'):
            print(f"📈 摘要: {result['summary']}")
    else:
        print(f"❌ 健康检查失败: {result['error']}")