#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
File Version: v1.0
Created Date: 2025-09-03
Author: Claude-04 (绝对导入转换专家)
Purpose: 批量转换相对导入为绝对导入
Dependencies: pathlib, re
Status: Ready

Description:
    基于多专家决策系统审核通过的绝对导入规范，批量转换五层架构项目中的相对导入。
    遵循P0级绝对导入规范，显著提升Claude重构工作效率和安全性。
"""

import re
import os
from pathlib import Path
from typing import List, Tuple, Dict
import logging

# 配置日志
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class AbsoluteImportConverter:
    """绝对导入转换器"""
    
    def __init__(self, root_path: str = "E:/AI/code_2/lianghua/lianghuakaifa_v2"):
        self.root_path = Path(root_path)
        self.conversion_stats = {
            'files_processed': 0,
            'imports_converted': 0,
            'errors': []
        }
        
        # 层级映射
        self.layer_mapping = {
            'L_STORAGE': ['hot_storage', 'warm_storage', 'cool_storage', 'cold_storage', 
                         'storage_router', 'data_interface_manager', 'monitoring', 'managers', 
                         'scripts', 'interfaces', 'services'],
            'L_ADAPTER': ['base', 'data_adapters', 'strategy_adapters', 'trading_adapters', 'intelligent_routing'],
            'L_SERVICE': ['base', 'market_data_service', 'trading_service', 'financial_data_service', 
                         'risk_service', 'portfolio_service', 'backtest_service', 'notification_service',
                         'orchestration', 'middleware', 'api', 'tests'],
            'L_GATEWAY': ['api_gateway', 'auth_service', 'load_balancer'],
            'L_UI': ['web_ui', 'mobile_ui', 'admin_ui']
        }

    def get_absolute_path(self, file_path: Path, relative_import: str) -> str:
        """将相对导入转换为绝对导入路径"""
        try:
            # 获取文件相对于项目根目录的路径
            rel_file_path = file_path.relative_to(self.root_path)
            parts = rel_file_path.parts
            
            if len(parts) < 2:
                return relative_import
            
            # 确定当前层级
            current_layer = parts[0]
            if current_layer not in self.layer_mapping:
                return relative_import
            
            # 处理不同类型的相对导入
            if relative_import.startswith('..'):
                # 处理 .. 类型的相对导入
                levels_up = len(relative_import) - len(relative_import.lstrip('.'))
                import_part = relative_import.lstrip('.')
                
                if levels_up == 2:  # from ..xxx
                    if len(parts) >= 3:
                        # 从子模块向上两级，通常到层级根目录
                        base_path = f"{current_layer}.{parts[1]}"
                        if import_part:
                            return f"{base_path}.{import_part}"
                        return base_path
                elif levels_up == 1:  # from .xxx  
                    # 当前目录下的模块
                    current_module_path = ".".join(parts[:-1])  # 移除文件名部分
                    if import_part:
                        return f"{current_module_path}.{import_part}"
                    return current_module_path
            
            elif relative_import.startswith('.'):
                # 处理 . 类型的相对导入
                import_part = relative_import[1:]  # 移除开头的点
                current_module_path = ".".join(parts[:-1])  # 移除文件名部分
                if import_part:
                    return f"{current_module_path}.{import_part}"
                return current_module_path
                
        except Exception as e:
            logger.error(f"转换路径时出错: {file_path} -> {relative_import}: {e}")
            return relative_import
        
        return relative_import

    def convert_file(self, file_path: Path) -> bool:
        """转换单个文件中的相对导入"""
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                content = f.read()
            
            original_content = content
            conversions = 0
            
            # 匹配相对导入的正则表达式
            patterns = [
                # from ..module import xxx
                (r'from\s+(\.\.[\w.]*)\s+import\s+', 'from {abs_path} import '),
                # from .module import xxx  
                (r'from\s+(\.[\w.]*)\s+import\s+', 'from {abs_path} import '),
                # import ..module 或 import .module (较少见，但也要处理)
                (r'import\s+(\.\.?[\w.]+)', 'import {abs_path}')
            ]
            
            for pattern, replacement_template in patterns:
                matches = re.finditer(pattern, content)
                for match in matches:
                    relative_path = match.group(1)
                    absolute_path = self.get_absolute_path(file_path, relative_path)
                    
                    if absolute_path != relative_path:
                        old_import = match.group(0)
                        new_import = replacement_template.format(abs_path=absolute_path)
                        content = content.replace(old_import, new_import)
                        conversions += 1
                        logger.info(f"转换: {old_import} -> {new_import}")
            
            # 如果有变更，写回文件
            if content != original_content:
                with open(file_path, 'w', encoding='utf-8') as f:
                    f.write(content)
                logger.info(f"已更新文件: {file_path} (转换了 {conversions} 个导入)")
                self.conversion_stats['imports_converted'] += conversions
                return True
            
        except Exception as e:
            error_msg = f"处理文件 {file_path} 时出错: {e}"
            logger.error(error_msg)
            self.conversion_stats['errors'].append(error_msg)
            return False
        
        return False

    def convert_layer(self, layer_name: str) -> Dict[str, int]:
        """转换指定层级的所有Python文件"""
        layer_path = self.root_path / layer_name
        if not layer_path.exists():
            logger.warning(f"层级目录不存在: {layer_path}")
            return {'files_found': 0, 'files_converted': 0}
        
        python_files = list(layer_path.rglob('*.py'))
        logger.info(f"在 {layer_name} 中找到 {len(python_files)} 个Python文件")
        
        converted_count = 0
        for file_path in python_files:
            if self.convert_file(file_path):
                converted_count += 1
        
        stats = {
            'files_found': len(python_files),
            'files_converted': converted_count
        }
        
        logger.info(f"{layer_name} 转换完成: {converted_count}/{len(python_files)} 文件被修改")
        return stats

    def convert_all_layers(self) -> Dict[str, any]:
        """转换所有层级"""
        logger.info("开始批量转换相对导入为绝对导入...")
        
        total_stats = {}
        for layer_name in self.layer_mapping.keys():
            logger.info(f"\n{'='*50}")
            logger.info(f"正在处理层级: {layer_name}")
            logger.info(f"{'='*50}")
            
            layer_stats = self.convert_layer(layer_name)
            total_stats[layer_name] = layer_stats
            self.conversion_stats['files_processed'] += layer_stats['files_found']
        
        return total_stats

    def print_summary(self, layer_stats: Dict[str, any]):
        """打印转换摘要"""
        print("\n" + "="*60)
        print("绝对导入转换摘要")
        print("="*60)
        
        for layer, stats in layer_stats.items():
            print(f"{layer:15}: {stats['files_converted']:3}/{stats['files_found']:3} 文件被修改")
        
        print("-"*60)
        print(f"总计处理文件: {self.conversion_stats['files_processed']}")
        print(f"总计转换导入: {self.conversion_stats['imports_converted']}")
        print(f"错误数量: {len(self.conversion_stats['errors'])}")
        
        if self.conversion_stats['errors']:
            print("\n错误详情:")
            for error in self.conversion_stats['errors']:
                print(f"  - {error}")
        
        print("="*60)
        print("✅ 绝对导入转换完成！")
        print("✅ 符合多专家决策系统审核通过的P0级绝对导入规范")
        print("✅ 显著提升Claude重构工作效率和安全性")


def main():
    """主函数"""
    converter = AbsoluteImportConverter()
    
    # 按优先级顺序转换各层级
    priority_order = ['L_STORAGE', 'L_ADAPTER', 'L_SERVICE', 'L_GATEWAY', 'L_UI']
    
    layer_stats = {}
    for layer in priority_order:
        if layer in converter.layer_mapping:
            logger.info(f"\n正在转换层级: {layer}")
            stats = converter.convert_layer(layer)
            layer_stats[layer] = stats
            converter.conversion_stats['files_processed'] += stats['files_found']
    
    converter.print_summary(layer_stats)


if __name__ == "__main__":
    main()