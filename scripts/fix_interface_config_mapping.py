#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
接口配置修复脚本 - 统一API方法名映射
解决统一下载器"未找到方法配置"问题

Author: 量化数据工程师
Date: 2025-09-02
Purpose: 修复hybrid_interface_config表中的API方法名映射不一致问题
"""

import pymysql
import json
import logging

# 配置日志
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

def fix_tushare_interfaces():
    """修复Tushare接口方法名映射"""
    
    # Tushare接口方法名映射表
    tushare_method_mapping = {
        'fut_basic': 'fut_basic',           # pro.fut_basic() -> fut_basic
        'cb_basic': 'cb_basic',             # pro.cb_basic() -> cb_basic
        'hk_basic': 'hk_basic',             # pro.hk_basic() -> hk_basic
        'us_basic': 'us_basic',             # pro.us_basic() -> us_basic
        'cn_gdp': 'cn_gdp',                 # pro.cn_gdp() -> cn_gdp
        'cn_cpi': 'cn_cpi',                 # pro.cn_cpi() -> cn_cpi
        'cn_pmi': 'cn_pmi',                 # pro.cn_pmi() -> cn_pmi
        'fund_nav': 'fund_nav',             # pro.fund_nav() -> fund_nav
        'fx_odr': 'fx_odr',                 # fx_odr -> fx_odr
        'money_supply': 'money_supply',     # money_supply -> money_supply
        'anns': 'anns',                     # 保持现有配置
        'balancesheet': 'balancesheet',     # 保持现有配置
        'cashflow': 'cashflow',             # 保持现有配置
        'daily': 'daily',                   # 保持现有配置
        'daily_basic': 'daily_basic',       # 保持现有配置
        'fina_indicator': 'fina_indicator', # 保持现有配置
        'income': 'income',                 # 保持现有配置
        'news': 'news',                     # 保持现有配置
        'stock_basic': 'stock_basic',       # 保持现有配置
        'top_list': 'top_list',             # 保持现有配置
        'trade_cal': 'trade_cal',           # 保持现有配置
    }
    
    connection = pymysql.connect(**MYSQL_CONFIG)
    cursor = connection.cursor()
    
    try:
        for interface_name, method_name in tushare_method_mapping.items():
            # 获取现有配置
            cursor.execute("""
                SELECT config_json FROM hybrid_interface_config 
                WHERE interface_name = %s AND data_source = 'Tushare'
            """, (interface_name,))
            
            result = cursor.fetchone()
            if not result:
                logger.warning(f"未找到接口配置: {interface_name}")
                continue
                
            config_json = result[0]
            config = json.loads(config_json) if config_json else {}
            
            # 添加标准化的ts_api_method字段
            config['ts_api_method'] = method_name
            
            # 保留原有字段以兼容性
            if 'api_function' in config:
                logger.info(f"保留api_function字段: {interface_name}")
            if 'tushare_function' in config:
                logger.info(f"保留tushare_function字段: {interface_name}")
                
            # 更新数据库
            cursor.execute("""
                UPDATE hybrid_interface_config 
                SET config_json = %s 
                WHERE interface_name = %s AND data_source = 'Tushare'
            """, (json.dumps(config, ensure_ascii=False), interface_name))
            
            logger.info(f"✅ 修复Tushare接口: {interface_name} -> {method_name}")
        
        connection.commit()
        logger.info("✅ Tushare接口方法名映射修复完成")
        
    except Exception as e:
        connection.rollback()
        logger.error(f"❌ Tushare接口修复失败: {e}")
        raise
    finally:
        cursor.close()
        connection.close()

def fix_akshare_interfaces():
    """修复AKShare接口方法名映射"""
    
    # AKShare接口方法名映射表
    akshare_method_mapping = {
        'futures_spot_price': 'futures_spot_price',
        'option_50etf_spot_sina': 'option_50etf_spot_sina',
        'stock_individual_fund_flow': 'stock_individual_fund_flow',
        'stock_board_concept_name_em': 'stock_board_concept_name_em',
        'stock_board_industry_cons_em': 'stock_board_industry_cons_em',
        'stock_board_industry_name_em': 'stock_board_industry_name_em',
        'stock_individual_fund_flow_rank': 'stock_individual_fund_flow_rank',
        'stock_zh_a_hist_min_em': 'stock_zh_a_hist_min_em',
        'stock_zh_a_hist_min_em_5': 'stock_zh_a_hist_min_em',  # 5分钟也用同一方法
        'stock_zh_index_spot': 'stock_zh_index_spot',
        'stock_zt_pool_em': 'stock_zt_pool_em',
        'stock_zh_a_spot_em': 'stock_zh_a_spot_em',
    }
    
    connection = pymysql.connect(**MYSQL_CONFIG)
    cursor = connection.cursor()
    
    try:
        for interface_name, method_name in akshare_method_mapping.items():
            # 获取现有配置
            cursor.execute("""
                SELECT config_json FROM hybrid_interface_config 
                WHERE interface_name = %s AND data_source = 'AKShare'
            """, (interface_name,))
            
            result = cursor.fetchone()
            if not result:
                logger.warning(f"未找到接口配置: {interface_name}")
                continue
                
            config_json = result[0]
            config = json.loads(config_json) if config_json else {}
            
            # 添加标准化的ak_method字段
            config['ak_method'] = method_name
            
            # 保留原有字段以兼容性
            if 'akshare_function' in config:
                logger.info(f"保留akshare_function字段: {interface_name}")
                
            # 更新数据库
            cursor.execute("""
                UPDATE hybrid_interface_config 
                SET config_json = %s 
                WHERE interface_name = %s AND data_source = 'AKShare'
            """, (json.dumps(config, ensure_ascii=False), interface_name))
            
            logger.info(f"✅ 修复AKShare接口: {interface_name} -> {method_name}")
        
        connection.commit()
        logger.info("✅ AKShare接口方法名映射修复完成")
        
    except Exception as e:
        connection.rollback()
        logger.error(f"❌ AKShare接口修复失败: {e}")
        raise
    finally:
        cursor.close()
        connection.close()

def verify_interface_configs():
    """验证接口配置修复结果"""
    
    connection = pymysql.connect(**MYSQL_CONFIG)
    cursor = connection.cursor()
    
    try:
        # 检查Tushare接口
        cursor.execute("""
            SELECT interface_name, 
                   JSON_EXTRACT(config_json, '$.ts_api_method') as ts_method,
                   JSON_EXTRACT(config_json, '$.api_function') as api_func,
                   JSON_EXTRACT(config_json, '$.tushare_function') as tushare_func
            FROM hybrid_interface_config 
            WHERE data_source = 'Tushare' AND is_active = TRUE
            ORDER BY interface_name
        """)
        
        print("\n📊 Tushare接口配置验证:")
        print("接口名称 | ts_api_method | api_function | tushare_function")
        print("-" * 80)
        
        tushare_missing = []
        for row in cursor.fetchall():
            interface, ts_method, api_func, tushare_func = row
            ts_method = ts_method.strip('"') if ts_method else None
            api_func = api_func.strip('"') if api_func else None
            tushare_func = tushare_func.strip('"') if tushare_func else None
            
            ts_method_str = ts_method if ts_method else "None"
            api_func_str = api_func if api_func else "None"
            tushare_func_str = tushare_func if tushare_func else "None"
            
            print(f"{interface:<20} | {ts_method_str:<13} | {api_func_str:<12} | {tushare_func_str}")
            
            if not ts_method:
                tushare_missing.append(interface)
        
        # 检查AKShare接口
        cursor.execute("""
            SELECT interface_name, 
                   JSON_EXTRACT(config_json, '$.ak_method') as ak_method,
                   JSON_EXTRACT(config_json, '$.akshare_function') as akshare_func
            FROM hybrid_interface_config 
            WHERE data_source = 'AKShare' AND is_active = TRUE
            ORDER BY interface_name
        """)
        
        print("\n📊 AKShare接口配置验证:")
        print("接口名称 | ak_method | akshare_function")
        print("-" * 60)
        
        akshare_missing = []
        for row in cursor.fetchall():
            interface, ak_method, akshare_func = row
            ak_method = ak_method.strip('"') if ak_method else None
            akshare_func = akshare_func.strip('"') if akshare_func else None
            
            ak_method_str = ak_method if ak_method else "None"
            akshare_func_str = akshare_func if akshare_func else "None"
            
            print(f"{interface:<30} | {ak_method_str:<25} | {akshare_func_str}")
            
            if not ak_method:
                akshare_missing.append(interface)
        
        print(f"\n📋 配置验证结果:")
        print(f"   Tushare缺失ts_api_method: {len(tushare_missing)} 个")
        if tushare_missing:
            print(f"     - {', '.join(tushare_missing)}")
        print(f"   AKShare缺失ak_method: {len(akshare_missing)} 个")
        if akshare_missing:
            print(f"     - {', '.join(akshare_missing)}")
        
        return len(tushare_missing) == 0 and len(akshare_missing) == 0
        
    finally:
        cursor.close()
        connection.close()

def main():
    """主函数"""
    print("🔧 接口配置修复脚本启动")
    print("=" * 50)
    
    try:
        # 修复Tushare接口
        print("\n1️⃣ 修复Tushare接口方法名映射...")
        fix_tushare_interfaces()
        
        # 修复AKShare接口
        print("\n2️⃣ 修复AKShare接口方法名映射...")
        fix_akshare_interfaces()
        
        # 验证修复结果
        print("\n3️⃣ 验证修复结果...")
        success = verify_interface_configs()
        
        if success:
            print("\n🎉 接口配置修复完成！所有接口都已具备正确的方法名映射")
        else:
            print("\n⚠️ 仍有部分接口缺少方法名配置，需要人工检查")
            
    except Exception as e:
        logger.error(f"❌ 修复过程出错: {e}")
        return False
    
    return True

if __name__ == "__main__":
    main()