#!/usr/bin/env python3
# -*- coding: utf-8 -*-
r"""
配置管理工具
功能：管理Claude对话管理系统的配置设置
位置：scripts目录下的配置管理工具
"""

import json
import os
import sys
from datetime import datetime
from pathlib import Path
import argparse
from typing import Dict, List, Any, Optional

class ConfigManager:
    def __init__(self):
        self.base_dir = Path(__file__).parent.parent  # Claude对话历史整理目录
        self.config_file = self.base_dir / "conversation_manager_config.json"
        
        # 默认配置
        self.default_config = {
            "version": "1.0",
            "created_at": datetime.now().isoformat(),
            "last_updated": datetime.now().isoformat(),
            "system_location": "C:\\Users\\liuyan\\.claude\\claude_md_支持\\Claude对话历史整理",
            
            # 对话分析配置
            "conversation_analysis": {
                "default_days": 7,
                "max_content_length": 1000,
                "auto_categorize": True,
                "extract_keywords": True,
                "category_patterns": {
                    "量化交易": ["量化", "交易", "策略", "回测", "CZSC", "选股"],
                    "技术开发": ["代码", "函数", "class", "def", "实现", "开发"],
                    "数据库": ["MySQL", "ClickHouse", "Redis", "MinIO", "数据库", "存储"],
                    "系统架构": ["架构", "设计", "模式", "框架", "系统", "集成"],
                    "问题解决": ["错误", "bug", "修复", "解决", "问题", "调试"]
                }
            },
            
            # 项目跟踪配置
            "project_tracking": {
                "auto_update_interval": 24,  # 小时
                "max_milestones_display": 10,
                "project_configs": {
                    "量化交易系统": {
                        "keywords": ["量化", "交易", "策略", "回测", "CZSC", "金融"],
                        "milestones": [
                            "数据获取模块",
                            "策略框架搭建",
                            "回测系统实现",
                            "风险控制模块",
                            "实盘交易接口",
                            "监控报警系统"
                        ]
                    },
                    "数据管理系统": {
                        "keywords": ["数据库", "存储", "MySQL", "ClickHouse", "Redis", "MinIO"],
                        "milestones": [
                            "数据库设计",
                            "数据接口开发",
                            "数据清洗模块",
                            "数据同步机制",
                            "备份恢复系统",
                            "性能优化"
                        ]
                    }
                }
            },
            
            # Neo4j配置
            "neo4j": {
                "enabled": False,
                "uri": "bolt://localhost:7687",
                "username": "neo4j",
                "password": "password",
                "auto_sync": False,
                "sync_interval": 168,  # 小时，默认一周
                "max_conversation_sync": 1000
            },
            
            # 报告生成配置
            "report_generation": {
                "auto_generate": False,
                "generation_interval": 168,  # 小时，默认一周
                "include_charts": True,
                "max_report_history": 20,
                "output_formats": ["markdown", "json"],
                "sections": [
                    "执行摘要",
                    "对话数据分析",
                    "项目进展报告", 
                    "知识图谱洞察",
                    "工作效率分析",
                    "改进建议"
                ]
            },
            
            # 数据清理配置
            "data_cleanup": {
                "auto_cleanup": True,
                "keep_days": 90,
                "cleanup_interval": 720,  # 小时，默认30天
                "preserve_important": True,
                "backup_before_cleanup": True
            },
            
            # 通知配置
            "notifications": {
                "enabled": False,
                "email": "",
                "notify_on_errors": True,
                "notify_on_reports": False,
                "weekly_summary": False
            },
            
            # UI配置
            "ui": {
                "theme": "default",
                "language": "zh-CN",
                "show_tips": True,
                "compact_mode": False
            }
        }
    
    def load_config(self) -> Dict:
        """加载配置文件"""
        if self.config_file.exists():
            try:
                with open(self.config_file, 'r', encoding='utf-8') as f:
                    config = json.load(f)
                
                # 合并默认配置（处理新增配置项）
                merged_config = self._merge_config(self.default_config.copy(), config)
                return merged_config
                
            except Exception as e:
                print(f"❌ 读取配置文件失败: {e}")
                print("使用默认配置...")
                return self.default_config.copy()
        else:
            print("📝 配置文件不存在，创建默认配置...")
            self.save_config(self.default_config)
            return self.default_config.copy()
    
    def save_config(self, config: Dict) -> bool:
        """保存配置文件"""
        try:
            config["last_updated"] = datetime.now().isoformat()
            
            # 备份现有配置
            if self.config_file.exists():
                backup_file = self.base_dir / f"conversation_manager_config_backup_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
                with open(self.config_file, 'r', encoding='utf-8') as src, \
                     open(backup_file, 'w', encoding='utf-8') as dst:
                    dst.write(src.read())
            
            # 保存新配置
            with open(self.config_file, 'w', encoding='utf-8') as f:
                json.dump(config, f, ensure_ascii=False, indent=2)
            
            print(f"✅ 配置已保存: {self.config_file}")
            return True
            
        except Exception as e:
            print(f"❌ 保存配置失败: {e}")
            return False
    
    def _merge_config(self, default: Dict, user: Dict) -> Dict:
        """递归合并配置，保留用户设置并添加新的默认选项"""
        for key, value in default.items():
            if key not in user:
                user[key] = value
            elif isinstance(value, dict) and isinstance(user[key], dict):
                user[key] = self._merge_config(value, user[key])
        return user
    
    def show_config_summary(self):
        """显示配置摘要"""
        config = self.load_config()
        
        print("📋 Claude对话管理系统配置摘要")
        print("=" * 50)
        
        print(f"版本: {config.get('version', 'N/A')}")
        print(f"系统位置: {config.get('system_location', 'N/A')}")
        print(f"最后更新: {config.get('last_updated', 'N/A')}")
        print()
        
        # 对话分析配置
        conv_config = config.get('conversation_analysis', {})
        print("💬 对话分析配置:")
        print(f"  默认分析天数: {conv_config.get('default_days', 7)}")
        print(f"  自动分类: {'启用' if conv_config.get('auto_categorize', True) else '禁用'}")
        print(f"  关键词提取: {'启用' if conv_config.get('extract_keywords', True) else '禁用'}")
        print()
        
        # Neo4j配置
        neo4j_config = config.get('neo4j', {})
        print("🧠 Neo4j配置:")
        print(f"  状态: {'启用' if neo4j_config.get('enabled', False) else '禁用'}")
        print(f"  连接地址: {neo4j_config.get('uri', 'N/A')}")
        print(f"  自动同步: {'启用' if neo4j_config.get('auto_sync', False) else '禁用'}")
        print()
        
        # 报告生成配置
        report_config = config.get('report_generation', {})
        print("📊 报告生成配置:")
        print(f"  自动生成: {'启用' if report_config.get('auto_generate', False) else '禁用'}")
        print(f"  生成间隔: {report_config.get('generation_interval', 168)} 小时")
        print(f"  输出格式: {', '.join(report_config.get('output_formats', []))}")
        print()
        
        # 数据清理配置
        cleanup_config = config.get('data_cleanup', {})
        print("🧹 数据清理配置:")
        print(f"  自动清理: {'启用' if cleanup_config.get('auto_cleanup', True) else '禁用'}")
        print(f"  保留天数: {cleanup_config.get('keep_days', 90)}")
        print(f"  清理前备份: {'启用' if cleanup_config.get('backup_before_cleanup', True) else '禁用'}")
        print()
    
    def interactive_config(self):
        """交互式配置"""
        config = self.load_config()
        
        print("🔧 交互式配置设置")
        print(f"📍 系统位置: {self.base_dir}")
        print("=" * 40)
        
        while True:
            print("\n配置选项:")
            print("1. 对话分析设置")
            print("2. Neo4j设置")
            print("3. 报告生成设置")
            print("4. 数据清理设置")
            print("5. 显示当前配置")
            print("6. 重置为默认配置")
            print("0. 保存并退出")
            
            choice = input("\n请选择 (0-6): ").strip()
            
            if choice == '1':
                self._config_conversation_analysis(config)
            elif choice == '2':
                self._config_neo4j(config)
            elif choice == '3':
                self._config_report_generation(config)
            elif choice == '4':
                self._config_data_cleanup(config)
            elif choice == '5':
                self.show_config_summary()
            elif choice == '6':
                confirm = input("确认重置为默认配置? (y/N): ").strip().lower()
                if confirm == 'y':
                    config = self.default_config.copy()
                    print("✅ 已重置为默认配置")
            elif choice == '0':
                if self.save_config(config):
                    print("✅ 配置已保存")
                break
            else:
                print("❌ 无效选择，请重新输入")
    
    def _config_conversation_analysis(self, config: Dict):
        """配置对话分析选项"""
        conv_config = config.setdefault('conversation_analysis', {})
        
        print("\n💬 对话分析配置:")
        
        # 默认分析天数
        current_days = conv_config.get('default_days', 7)
        new_days = input(f"默认分析天数 (当前: {current_days}): ").strip()
        if new_days.isdigit():
            conv_config['default_days'] = int(new_days)
        
        # 自动分类
        current_auto = conv_config.get('auto_categorize', True)
        auto_choice = input(f"启用自动分类? (当前: {'是' if current_auto else '否'}) [y/N]: ").strip().lower()
        if auto_choice in ['y', 'n']:
            conv_config['auto_categorize'] = auto_choice == 'y'
        
        # 关键词提取
        current_keywords = conv_config.get('extract_keywords', True)
        keywords_choice = input(f"启用关键词提取? (当前: {'是' if current_keywords else '否'}) [y/N]: ").strip().lower()
        if keywords_choice in ['y', 'n']:
            conv_config['extract_keywords'] = keywords_choice == 'y'
        
        print("✅ 对话分析配置更新完成")
    
    def _config_neo4j(self, config: Dict):
        """配置Neo4j选项"""
        neo4j_config = config.setdefault('neo4j', {})
        
        print("\n🧠 Neo4j配置:")
        
        # 启用状态
        current_enabled = neo4j_config.get('enabled', False)
        enabled_choice = input(f"启用Neo4j? (当前: {'是' if current_enabled else '否'}) [y/N]: ").strip().lower()
        if enabled_choice in ['y', 'n']:
            neo4j_config['enabled'] = enabled_choice == 'y'
        
        if neo4j_config.get('enabled', False):
            # 连接地址
            current_uri = neo4j_config.get('uri', 'bolt://localhost:7687')
            new_uri = input(f"Neo4j连接地址 (当前: {current_uri}): ").strip()
            if new_uri:
                neo4j_config['uri'] = new_uri
            
            # 用户名
            current_username = neo4j_config.get('username', 'neo4j')
            new_username = input(f"用户名 (当前: {current_username}): ").strip()
            if new_username:
                neo4j_config['username'] = new_username
            
            # 密码
            new_password = input("密码 (留空保持不变): ").strip()
            if new_password:
                neo4j_config['password'] = new_password
            
            # 自动同步
            current_auto_sync = neo4j_config.get('auto_sync', False)
            auto_sync_choice = input(f"启用自动同步? (当前: {'是' if current_auto_sync else '否'}) [y/N]: ").strip().lower()
            if auto_sync_choice in ['y', 'n']:
                neo4j_config['auto_sync'] = auto_sync_choice == 'y'
        
        print("✅ Neo4j配置更新完成")
    
    def _config_report_generation(self, config: Dict):
        """配置报告生成选项"""
        report_config = config.setdefault('report_generation', {})
        
        print("\n📊 报告生成配置:")
        
        # 自动生成
        current_auto = report_config.get('auto_generate', False)
        auto_choice = input(f"启用自动生成报告? (当前: {'是' if current_auto else '否'}) [y/N]: ").strip().lower()
        if auto_choice in ['y', 'n']:
            report_config['auto_generate'] = auto_choice == 'y'
        
        # 生成间隔
        current_interval = report_config.get('generation_interval', 168)
        new_interval = input(f"报告生成间隔(小时) (当前: {current_interval}): ").strip()
        if new_interval.isdigit():
            report_config['generation_interval'] = int(new_interval)
        
        # 输出格式
        print("输出格式选择 (用逗号分隔, 如: markdown,json):")
        current_formats = report_config.get('output_formats', ['markdown', 'json'])
        print(f"当前格式: {', '.join(current_formats)}")
        new_formats = input("新格式: ").strip()
        if new_formats:
            formats = [f.strip() for f in new_formats.split(',')]
            report_config['output_formats'] = formats
        
        print("✅ 报告生成配置更新完成")
    
    def _config_data_cleanup(self, config: Dict):
        """配置数据清理选项"""
        cleanup_config = config.setdefault('data_cleanup', {})
        
        print("\n🧹 数据清理配置:")
        
        # 自动清理
        current_auto = cleanup_config.get('auto_cleanup', True)
        auto_choice = input(f"启用自动清理? (当前: {'是' if current_auto else '否'}) [y/N]: ").strip().lower()
        if auto_choice in ['y', 'n']:
            cleanup_config['auto_cleanup'] = auto_choice == 'y'
        
        # 保留天数
        current_days = cleanup_config.get('keep_days', 90)
        new_days = input(f"数据保留天数 (当前: {current_days}): ").strip()
        if new_days.isdigit():
            cleanup_config['keep_days'] = int(new_days)
        
        # 清理前备份
        current_backup = cleanup_config.get('backup_before_cleanup', True)
        backup_choice = input(f"清理前自动备份? (当前: {'是' if current_backup else '否'}) [y/N]: ").strip().lower()
        if backup_choice in ['y', 'n']:
            cleanup_config['backup_before_cleanup'] = backup_choice == 'y'
        
        print("✅ 数据清理配置更新完成")

def main():
    parser = argparse.ArgumentParser(description="配置管理工具")
    parser.add_argument('--show', action='store_true',
                       help='显示当前配置')
    parser.add_argument('--interactive', action='store_true',
                       help='交互式配置')
    parser.add_argument('--reset', action='store_true',
                       help='重置为默认配置')
    
    args = parser.parse_args()
    
    manager = ConfigManager()
    
    if args.show:
        manager.show_config_summary()
        
    elif args.interactive:
        manager.interactive_config()
        
    elif args.reset:
        confirm = input("确认重置为默认配置? 这将覆盖所有当前设置 (y/N): ").strip().lower()
        if confirm == 'y':
            if manager.save_config(manager.default_config.copy()):
                print("✅ 配置已重置为默认值")
        else:
            print("操作已取消")
            
    else:
        print("📋 配置管理工具")
        print(f"📍 系统位置: {manager.base_dir}")
        print("=" * 50)
        print("请指定操作参数：")
        print("  --show        显示当前配置")
        print("  --interactive 交互式配置")
        print("  --reset       重置为默认配置")
        print("\n使用 --help 查看完整帮助信息。")
        print("推荐：首次使用运行 --interactive 进行配置")

if __name__ == "__main__":
    main()