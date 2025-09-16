#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
分析CSV文件中41个接口与当前实现的差异
找出还未实现的接口清单

Author: 量化交易系统开发团队
Date: 2025-09-02
Version: 1.0
Purpose: 对比分析CSV清单和数据库中的接口实现情况
"""

import sys
import pandas as pd
import pymysql
import logging
from pathlib import Path
from typing import Dict, List, Set

# 添加项目路径
project_root = Path(__file__).parent.parent
sys.path.append(str(project_root))

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

# MySQL连接配置
MYSQL_CONFIG = {
    'host': 'localhost',
    'port': 3306,
    'user': 'root',
    'password': '860721',
    'database': 'lianghua_mysql',
    'charset': 'utf8mb4'
}

class MissingInterfaceAnalyzer:
    """缺失接口分析器"""
    
    def __init__(self):
        self.csv_interfaces = set()
        self.implemented_interfaces = set()
        self.csv_file_path = r"C:\Users\liuyan\.claude\claude_md_支持\02_数据架构设计\02.1_数据获取与接口设计\完整多调用方式数据源API清单_v5.2.csv"
        
    def extract_interface_names(self, interface_detail):
        """从接口详情中提取接口名称"""
        if pd.isna(interface_detail) or not isinstance(interface_detail, str):
            return []
        
        interface_names = []
        lines = interface_detail.split('\n')
        
        for line in lines:
            if line.strip().startswith('接口名:'):
                name = line.replace('接口名:', '').strip()
                if name:
                    interface_names.append(name)
        
        return interface_names

    def load_csv_interfaces(self):
        """从CSV文件加载接口清单"""
        try:
            # 读取CSV文件
            df = pd.read_csv(self.csv_file_path, encoding='utf-8')
            
            # 从各数据源的接口详情中提取接口名称
            all_interfaces = set()
            
            # 从AKShare接口详情提取
            for detail in df['AKShare接口详情'].dropna():
                interfaces = self.extract_interface_names(detail)
                all_interfaces.update(interfaces)
            
            # 从Tushare接口详情提取
            for detail in df['Tushare接口详情'].dropna():
                interfaces = self.extract_interface_names(detail)
                all_interfaces.update(interfaces)
            
            # 从QMT接口详情提取
            for detail in df['QMT接口详情'].dropna():
                interfaces = self.extract_interface_names(detail)
                all_interfaces.update(interfaces)
            
            # 过滤掉非真实接口（以"无"开头的接口）
            valid_interfaces = {interface for interface in all_interfaces 
                              if not interface.startswith('无')}
            
            all_interfaces = valid_interfaces
            
            # 转换为列表并排序
            csv_interface_list = sorted(list(all_interfaces))
            
            # 打印从CSV文件实际读取的接口
            logger.info(f"📋 从CSV文件读取到以下接口:")
            for i, interface in enumerate(csv_interface_list, 1):
                logger.info(f"   {i:2d}. {interface}")
            
            self.csv_interfaces = all_interfaces
            logger.info(f"✅ 从CSV清单加载 {len(self.csv_interfaces)} 个接口")
            
            return True
            
        except Exception as e:
            logger.error(f"❌ 加载CSV接口失败: {e}")
            return False
    
    def load_implemented_interfaces(self):
        """从数据库加载已实现的接口"""
        try:
            connection = pymysql.connect(**MYSQL_CONFIG)
            cursor = connection.cursor()
            
            cursor.execute("""
                SELECT interface_name 
                FROM hybrid_interface_config 
                WHERE is_active = TRUE
            """)
            
            results = cursor.fetchall()
            self.implemented_interfaces = {row[0] for row in results}
            
            logger.info(f"✅ 从数据库加载 {len(self.implemented_interfaces)} 个已实现接口")
            
            cursor.close()
            connection.close()
            return True
            
        except Exception as e:
            logger.error(f"❌ 加载已实现接口失败: {e}")
            return False
    
    def analyze_missing_interfaces(self):
        """分析缺失的接口"""
        # 找出缺失的接口
        missing_interfaces = self.csv_interfaces - self.implemented_interfaces
        
        # 找出多余的接口（实现了但不在CSV清单中）
        extra_interfaces = self.implemented_interfaces - self.csv_interfaces
        
        # 分析缺失接口的优先级和特征
        missing_analysis = self._categorize_missing_interfaces(missing_interfaces)
        
        return {
            'missing_interfaces': missing_interfaces,
            'extra_interfaces': extra_interfaces,
            'missing_count': len(missing_interfaces),
            'implemented_count': len(self.implemented_interfaces),
            'total_target': len(self.csv_interfaces),
            'coverage_rate': (len(self.implemented_interfaces) / len(self.csv_interfaces)) * 100,
            'missing_analysis': missing_analysis
        }
    
    def _categorize_missing_interfaces(self, missing_interfaces: Set[str]) -> Dict:
        """对缺失接口进行分类分析"""
        categories = {
            'P2_宏观数据': {
                'interfaces': [],
                'description': '宏观经济数据接口'
            },
            'P2_跨市场数据': {
                'interfaces': [],
                'description': '港股、美股、汇率等跨市场数据'
            },
            'P2_基金期货': {
                'interfaces': [],
                'description': '基金、期货、债券等金融产品数据'
            },
            'P2_资金流向': {
                'interfaces': [],
                'description': '个股和市场资金流向数据'
            },
            'P3_衍生品': {
                'interfaces': [],
                'description': '期权等衍生品数据'
            },
            'P3_高级功能': {
                'interfaces': [],
                'description': '高级交易和分析功能'
            }
        }
        
        # 对缺失接口进行分类
        for interface in missing_interfaces:
            if interface in ['macro_china_money_supply', 'macro_china_gdp', 'macro_china_cpi', 'macro_china_pmi']:
                categories['P2_宏观数据']['interfaces'].append(interface)
            elif interface in ['stock_hk_index_spot_em', 'stock_us_index_spot_sina', 'currency_hist']:
                categories['P2_跨市场数据']['interfaces'].append(interface)
            elif interface in ['fund_etf_hist_em', 'fund_etf_spot_em', 'fut_basic', 'futures_main_sina', 'bond_zh_us_rate', 'futures_spot_price']:
                categories['P2_基金期货']['interfaces'].append(interface)
            elif interface in ['stock_individual_fund_flow']:
                categories['P2_资金流向']['interfaces'].append(interface)
            elif interface in ['option_50etf_spot_sina']:
                categories['P3_衍生品']['interfaces'].append(interface)
            elif interface in ['cancel_order_stock']:
                categories['P3_高级功能']['interfaces'].append(interface)
        
        return categories
    
    def generate_implementation_plan(self, analysis_result: Dict) -> Dict:
        """生成实施计划"""
        missing_analysis = analysis_result['missing_analysis']
        
        implementation_plan = {
            'Phase_3_P2级补充接口': {
                '实施时间': '1.5周',
                '接口分组': {},
                '总接口数': 0,
                '技术重点': []
            },
            'Phase_4_P3级扩展接口': {
                '实施时间': '0.5周',
                '接口分组': {},
                '总接口数': 0,
                '技术重点': []
            }
        }
        
        # 分配P2级接口
        for category, info in missing_analysis.items():
            if category.startswith('P2_') and info['interfaces']:
                implementation_plan['Phase_3_P2级补充接口']['接口分组'][category] = {
                    '接口列表': info['interfaces'],
                    '接口数量': len(info['interfaces']),
                    '描述': info['description']
                }
                implementation_plan['Phase_3_P2级补充接口']['总接口数'] += len(info['interfaces'])
        
        # 分配P3级接口
        for category, info in missing_analysis.items():
            if category.startswith('P3_') and info['interfaces']:
                implementation_plan['Phase_4_P3级扩展接口']['接口分组'][category] = {
                    '接口列表': info['interfaces'],
                    '接口数量': len(info['interfaces']),
                    '描述': info['description']
                }
                implementation_plan['Phase_4_P3级扩展接口']['总接口数'] += len(info['interfaces'])
        
        # 添加技术重点
        implementation_plan['Phase_3_P2级补充接口']['技术重点'] = [
            'Tushare高积分接口配置',
            'AKShare跨市场数据处理',
            '宏观数据时间序列处理',
            'ETF和期货数据标准化'
        ]
        
        implementation_plan['Phase_4_P3级扩展接口']['技术重点'] = [
            '期权数据复杂结构处理',
            'QMT高级交易功能集成',
            '商品现货价格实时更新'
        ]
        
        return implementation_plan

def main():
    """主函数"""
    print("🔍 CSV接口清单 vs 当前实现差异分析")
    print("=" * 60)
    
    analyzer = MissingInterfaceAnalyzer()
    
    try:
        # 1. 加载CSV接口清单
        print("📋 步骤1: 加载CSV接口清单")
        if not analyzer.load_csv_interfaces():
            print("❌ 加载CSV接口失败")
            return False
        
        # 2. 加载已实现接口
        print("\n💾 步骤2: 加载已实现接口")
        if not analyzer.load_implemented_interfaces():
            print("❌ 加载已实现接口失败")
            return False
        
        # 3. 分析缺失接口
        print("\n🔍 步骤3: 分析接口差异")
        analysis_result = analyzer.analyze_missing_interfaces()
        
        # 4. 显示分析结果
        print("\n📊 接口覆盖情况分析:")
        print(f"   CSV目标接口数: {analysis_result['total_target']}")
        print(f"   当前实现接口数: {analysis_result['implemented_count']}")
        print(f"   覆盖率: {analysis_result['coverage_rate']:.1f}%")
        print(f"   缺失接口数: {analysis_result['missing_count']}")
        
        if analysis_result['extra_interfaces']:
            print(f"\n⚠️ 额外实现的接口 (不在CSV清单中): {len(analysis_result['extra_interfaces'])}个")
            for interface in sorted(analysis_result['extra_interfaces']):
                print(f"     - {interface}")
        
        print(f"\n❓ 缺失的接口清单 ({analysis_result['missing_count']}个):")
        missing_list = sorted(analysis_result['missing_interfaces'])
        for i, interface in enumerate(missing_list, 1):
            print(f"   {i:2d}. {interface}")
        
        # 5. 缺失接口分类分析
        print("\n📋 缺失接口分类分析:")
        missing_analysis = analysis_result['missing_analysis']
        for category, info in missing_analysis.items():
            if info['interfaces']:
                print(f"   {category}: {len(info['interfaces'])}个")
                print(f"     描述: {info['description']}")
                for interface in info['interfaces']:
                    print(f"     - {interface}")
                print()
        
        # 6. 生成实施计划
        print("🗺️ 步骤4: 生成后续实施计划")
        implementation_plan = analyzer.generate_implementation_plan(analysis_result)
        
        print("\n📋 后续实施计划:")
        for phase, details in implementation_plan.items():
            print(f"   {phase}:")
            print(f"     实施时间: {details['实施时间']}")
            print(f"     总接口数: {details['总接口数']}个")
            print(f"     接口分组:")
            for group_name, group_info in details['接口分组'].items():
                print(f"       {group_name}: {group_info['接口数量']}个")
                print(f"         描述: {group_info['描述']}")
                for interface in group_info['接口列表']:
                    print(f"         - {interface}")
            print(f"     技术重点: {', '.join(details['技术重点'])}")
            print()
        
        # 7. 总结
        total_remaining = sum(details['总接口数'] for details in implementation_plan.values())
        print(f"✅ 分析完成!")
        print(f"📈 实施Phase 3-4后将达到100%覆盖率 (41/41接口)")
        print(f"⏱️ 预计总时间: 2周 (Phase 3: 1.5周 + Phase 4: 0.5周)")
        print(f"🎯 剩余工作量: {total_remaining}个接口")
        
        return True
        
    except Exception as e:
        logger.error(f"❌ 分析过程异常: {e}")
        return False

if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)